import os
import json
from typing import Optional, List, Dict, Any
from datetime import datetime
from pymongo import MongoClient, ASCENDING
from pymongo.errors import DuplicateKeyError

class DatabaseManager:
    """MongoDB database manager for users and game history"""
    
    def __init__(self, mongo_uri: Optional[str] = None):
        if mongo_uri is None:
            mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/gamed")
        
        self.client = MongoClient(mongo_uri)
        # Extract database name from URI or use default
        if "/" in mongo_uri.split("://")[1]:
            db_name = mongo_uri.split("/")[-1].split("?")[0] or "gamed"
        else:
            db_name = "gamed"
        
        self.db = self.client[db_name]
        self.users = self.db.users
        self.games = self.db.games
        self.game_participants = self.db.game_participants
        
        self.init_database()
    
    def init_database(self):
        """Initialize database with required collections and indexes"""
        # Create unique index on handle for users
        self.users.create_index("handle", unique=True)
        
        # Create unique index on session_id for games
        self.games.create_index("session_id", unique=True)
        
        # Create indexes for games
        self.games.create_index("host_handle")
        
        # Create indexes for game_participants
        self.game_participants.create_index("user_handle")
        self.game_participants.create_index([("session_id", ASCENDING), ("user_handle", ASCENDING)])
        
        print(f"MongoDB initialized: {self.db.name}")
    
    # User management
    def create_user(self, handle: str, display_name: str) -> Optional[Dict[str, Any]]:
        """Create a new user"""
        try:
            now = datetime.now().isoformat()
            user_doc = {
                "handle": handle,
                "display_name": display_name,
                "created_at": now,
                "last_login": now
            }
            self.users.insert_one(user_doc)
            return {
                "handle": handle,
                "display_name": display_name,
                "created_at": now
            }
        except DuplicateKeyError:
            return None
    
    def get_user(self, handle: str) -> Optional[Dict[str, Any]]:
        """Get user by handle"""
        user = self.users.find_one({"handle": handle}, {"_id": 0})
        return user
    
    def update_last_login(self, handle: str):
        """Update user's last login timestamp"""
        self.users.update_one(
            {"handle": handle},
            {"$set": {"last_login": datetime.now().isoformat()}}
        )
    
    # Game management
    def create_game(self, session_id: str, host_handle: str) -> str:
        """Create a new game record"""
        game_doc = {
            "session_id": session_id,
            "host_handle": host_handle,
            "status": "active",
            "created_at": datetime.now().isoformat(),
            "completed_at": None,
            "world_content": None,
            "campaign_content": None,
            "events_json": None,
            "character_avatars": {},
            "scene_background_url": None
        }
        result = self.games.insert_one(game_doc)
        return str(result.inserted_id)
    
    def add_participant(self, session_id: str, user_handle: str):
        """Add a participant to a game"""
        participant_doc = {
            "session_id": session_id,
            "user_handle": user_handle,
            "character_name": None,
            "joined_at": datetime.now().isoformat()
        }
        self.game_participants.insert_one(participant_doc)
    
    def update_game(self, session_id: str, world_content: Optional[str] = None,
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
            self.games.update_one(
                {"session_id": session_id},
                {"$set": update_fields}
            )
    
    def update_participant_character(self, session_id: str, user_handle: str, character_name: str):
        """Update participant's character name"""
        self.game_participants.update_one(
            {"session_id": session_id, "user_handle": user_handle},
            {"$set": {"character_name": character_name}}
        )
    
    def add_character_avatar(self, session_id: str, character_id: str, avatar_url: str):
        """Add or update a character avatar URL in the game"""
        # Initialize character_avatars if it doesn't exist, then add/update the avatar
        self.games.update_one(
            {"session_id": session_id},
            {"$set": {f"character_avatars.{character_id}": avatar_url}}
        )
    
    def update_scene_background(self, session_id: str, background_url: str):
        """Update the scene background URL for a game"""
        self.games.update_one(
            {"session_id": session_id},
            {"$set": {"scene_background_url": background_url}}
        )
    
    def get_user_games(self, user_handle: str) -> List[Dict[str, Any]]:
        """Get all games for a user (as host or participant)"""
        games = []
        
        # Get all session IDs where user is host or participant
        host_games = list(self.games.find(
            {"host_handle": user_handle},
            {"_id": 0}
        ).sort("created_at", -1))
        
        participant_sessions = self.game_participants.distinct(
            "session_id",
            {"user_handle": user_handle}
        )
        
        participant_games = list(self.games.find(
            {"session_id": {"$in": participant_sessions}, "host_handle": {"$ne": user_handle}},
            {"_id": 0}
        ).sort("created_at", -1))
        
        # Combine and deduplicate
        all_games = host_games + participant_games
        seen_sessions = set()
        
        for game in all_games:
            session_id = game["session_id"]
            if session_id in seen_sessions:
                continue
            seen_sessions.add(session_id)
            
            # Get participants for this game
            participants = list(self.game_participants.find(
                {"session_id": session_id},
                {"_id": 0, "user_handle": 1, "character_name": 1, "joined_at": 1}
            ))
            
            game["participants"] = participants
            game["participant_count"] = len(participants)
            games.append(game)
        
        return games
    
    def get_game_by_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get game details by session ID"""
        game = self.games.find_one({"session_id": session_id}, {"_id": 0})
        
        if game:
            # Get participants
            participants = list(self.game_participants.find(
                {"session_id": session_id},
                {"_id": 0, "user_handle": 1, "character_name": 1, "joined_at": 1}
            ))
            
            game["participants"] = participants
            return game
        
        return None


# Global database instance
db = DatabaseManager()
