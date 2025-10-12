import os
from typing import Optional, List
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorCollection
from pymongo.errors import DuplicateKeyError
from pymongo import ASCENDING
from models.database import DBUser, DBGame, DBGameParticipant, DBGameWithParticipants

class DatabaseManager:
    """Async MongoDB database manager for users and game history"""
    
    users: AsyncIOMotorCollection
    games: AsyncIOMotorCollection
    game_participants: AsyncIOMotorCollection
    
    def __init__(self, mongo_uri: Optional[str] = None):
        if mongo_uri is None:
            mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/gamed")
        
        self.client = AsyncIOMotorClient(mongo_uri)
        # Extract database name from URI or use default
        if "/" in mongo_uri.split("://")[1]:
            db_name = mongo_uri.split("/")[-1].split("?")[0] or "gamed"
        else:
            db_name = "gamed"
        
        self.db = self.client[db_name]
        self.users = self.db.users
        self.games = self.db.games
        self.game_participants = self.db.game_participants
        self._initialized = False
    
    async def init_database(self):
        """Initialize database with required collections and indexes"""
        if self._initialized:
            return
            
        # Create unique index on handle for users
        await self.users.create_index("handle", unique=True)
        
        # Create unique index on session_id for games
        await self.games.create_index("session_id", unique=True)
        
        # Create indexes for games
        await self.games.create_index("host_handle")
        
        # Create indexes for game_participants
        await self.game_participants.create_index("user_handle")
        await self.game_participants.create_index([("session_id", ASCENDING), ("user_handle", ASCENDING)])
        
        self._initialized = True
        print(f"MongoDB initialized: {self.db.name}")
    
    # User management
    async def create_user(self, handle: str, display_name: str) -> Optional[DBUser]:
        """Create a new user"""
        try:
            user = DBUser.create(handle=handle, display_name=display_name)
            await self.users.insert_one(user.to_dict())
            return user
        except DuplicateKeyError:
            return None
    
    async def get_user(self, handle: str) -> Optional[DBUser]:
        """Get user by handle"""
        user_dict = await self.users.find_one({"handle": handle}, {"_id": 0})
        if user_dict:
            return DBUser(**user_dict)
        return None
    
    async def update_last_login(self, handle: str):
        """Update user's last login timestamp"""
        await self.users.update_one(
            {"handle": handle},
            {"$set": {"last_login": datetime.now().isoformat()}}
        )
    
    # Game management
    async def create_game(self, session_id: str, host_handle: str) -> str:
        """Create a new game record"""
        game = DBGame.create(session_id=session_id, host_handle=host_handle)
        result = await self.games.insert_one(game.to_dict())
        return str(result.inserted_id)
    
    async def add_participant(self, session_id: str, user_handle: str):
        """Add a participant to a game"""
        participant = DBGameParticipant.create(session_id=session_id, user_handle=user_handle)
        await self.game_participants.insert_one(participant.to_dict())
    
    async def update_game(self, session_id: str, world_content: Optional[str] = None,
                   campaign_content: Optional[str] = None, events_json: Optional[str] = None,
                   status: Optional[str] = None):
        """Update game information"""
        update_fields = {}
        
        if world_content is not None:
            update_fields["world_content"] = world_content
        
        if campaign_content is not None:
            update_fields["campaign_content"] = campaign_content
        
        if events_json is not None:
            update_fields["events_json"] = events_json
        
        if status is not None:
            update_fields["status"] = status
            if status == "completed":
                update_fields["completed_at"] = datetime.now().isoformat()
        
        if update_fields:
            await self.games.update_one(
                {"session_id": session_id},
                {"$set": update_fields}
            )
    
    async def update_participant_character(self, session_id: str, user_handle: str, character_name: str):
        """Update participant's character name"""
        await self.game_participants.update_one(
            {"session_id": session_id, "user_handle": user_handle},
            {"$set": {"character_name": character_name}}
        )
    
    async def add_character_avatar(self, session_id: str, character_id: str, avatar_url: str):
        """Add or update a character avatar URL in the game"""
        # Initialize character_avatars if it doesn't exist, then add/update the avatar
        self.games.update_one(
            {"session_id": session_id},
            {"$set": {f"character_avatars.{character_id}": avatar_url}}
        )
    
    async def update_scene_background(self, session_id: str, background_url: str):
        """Update the scene background URL for a game"""
        self.games.update_one(
            {"session_id": session_id},
            {"$set": {"scene_background_url": background_url}}
        )
    
    async def get_user_games(self, user_handle: str) -> List[DBGameWithParticipants]:
        """Get all games for a user (as host or participant)"""
        games = []
        
        # Get all session IDs where user is host or participant
        host_games = await self.games.find(
            {"host_handle": user_handle},
            {"_id": 0}
        ).sort("created_at", -1).to_list(length=None)
        
        participant_sessions = await self.game_participants.distinct(
            "session_id",
            {"user_handle": user_handle}
        )
        
        participant_games = await self.games.find(
            {"session_id": {"$in": participant_sessions}, "host_handle": {"$ne": user_handle}},
            {"_id": 0}
        ).sort("created_at", -1).to_list(length=None)
        
        # Combine and deduplicate
        all_games = host_games + participant_games
        seen_sessions = set()
        
        for game_dict in all_games:
            session_id = game_dict["session_id"]
            if session_id in seen_sessions:
                continue
            seen_sessions.add(session_id)
            
            # Get participants for this game
            participants = await self.game_participants.find(
                {"session_id": session_id},
                {"_id": 0, "session_id": 1, "user_handle": 1, "character_name": 1, "joined_at": 1}
            ).to_list(length=None)
            
            game = DBGameWithParticipants.from_game_and_participants(game_dict, participants)
            games.append(game)
        
        return games
    
    async def get_game_by_session(self, session_id: str) -> Optional[DBGameWithParticipants]:
        """Get game details by session ID"""
        game_dict = await self.games.find_one({"session_id": session_id}, {"_id": 0})
        
        if game_dict:
            # Get participants
            participants = await self.game_participants.find(
                {"session_id": session_id},
                {"_id": 0, "session_id": 1, "user_handle": 1, "character_name": 1, "joined_at": 1}
            ).to_list(length=None)
            
            return DBGameWithParticipants.from_game_and_participants(game_dict, participants)
        
        return None


# Global database instance
db = DatabaseManager()
