import os
import json
import uuid
import asyncio
from typing import Optional, Dict
from datetime import datetime
from redis import asyncio as aioredis
from models import GameSession, Player, PlayerStatus

class RedisSessionManager:
    """Async Redis-backed session manager with per-session locking and full event tracking"""
    
    def __init__(self):
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
        self.redis_client = aioredis.from_url(redis_url, decode_responses=True)
        self._initialized = False
        self._session_locks: Dict[str, asyncio.Lock] = {}
        self._locks_lock = asyncio.Lock()  # Lock for managing locks dict
    
    async def initialize(self):
        """Initialize and test Redis connection"""
        if self._initialized:
            return
        try:
            await self.redis_client.ping()
            redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
            print(f"Successfully connected to Redis at {redis_url}")
            self._initialized = True
        except Exception as e:
            redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
            print(f"Failed to connect to Redis at {redis_url}: {e}")
            raise RuntimeError(f"Cannot connect to Redis at {redis_url}. Please ensure Redis is running.")
    
    async def _get_session_lock(self, session_id: str) -> asyncio.Lock:
        """Get or create a lock for a specific session"""
        async with self._locks_lock:
            if session_id not in self._session_locks:
                self._session_locks[session_id] = asyncio.Lock()
            return self._session_locks[session_id]
    
    def _get_session_key(self, session_id: str) -> str:
        """Get Redis key for a session"""
        return f"game:session:{session_id}"
    
    def _serialize_session(self, session: GameSession) -> str:
        """Serialize session to JSON string"""
        return session.model_dump_json()
    
    def _deserialize_session(self, data: str) -> GameSession:
        """Deserialize session from JSON string"""
        return GameSession.model_validate_json(data)
    
    async def create_session(self, host_name: str, max_players: int = 6) -> GameSession:
        """Create a new game session atomically"""
        session_id = str(uuid.uuid4())[:8]  # Short session code
        host_id = str(uuid.uuid4())
        
        host = Player(
            id=host_id,
            name=host_name,
            status=PlayerStatus.WAITING
        )
        
        session = GameSession(
            id=session_id,
            host_id=host_id,
            players=[host],
            max_players=max_players
        )
        
        # Add creation event
        session.add_event(
            event_type="session_created",
            actor_id=host_id,
            data={
                "host_name": host_name,
                "max_players": max_players,
                "session_id": session_id
            }
        )
        
        # Store in Redis atomically using pipeline
        key = self._get_session_key(session_id)
        async with self.redis_client.pipeline(transaction=True) as pipe:
            await pipe.set(key, self._serialize_session(session))
            await pipe.expire(key, 86400)  # 24 hours
            await pipe.execute()
        
        print(f"Session created and stored in Redis: {session_id}")
        return session
    
    async def get_session(self, session_id: str) -> Optional[GameSession]:
        """Get a session by ID from Redis"""
        key = self._get_session_key(session_id)
        data = await self.redis_client.get(key)
        
        if not data:
            return None
        
        return self._deserialize_session(data)
    
    async def join_session(self, session_id: str, player_name: str) -> tuple[Optional[GameSession], Optional[Player]]:
        """Add a player to an existing session with per-session locking"""
        lock = await self._get_session_lock(session_id)
        
        async with lock:
            # Read session
            session = await self.get_session(session_id)
            
            if not session:
                return None, None
            
            if session.status != "waiting":
                return None, None
            
            # Create player
            player_id = str(uuid.uuid4())
            player = Player(
                id=player_id,
                name=player_name,
                status=PlayerStatus.WAITING
            )
            
            # Try to add player (checks max_players internally)
            if not session.add_player(player):
                return None, None
            
            # Add join event
            session.add_event(
                event_type="player_joined",
                actor_id=player_id,
                data={
                    "player_name": player_name,
                    "player_id": player_id,
                    "total_players": len(session.players)
                }
            )
            
            # Update in Redis
            await self.update_session(session)
            
            return session, player
    
    async def update_session(self, session: GameSession):
        """Update a session in Redis atomically"""
        session.last_updated = datetime.now()
        key = self._get_session_key(session.id)
        
        # Use pipeline for atomic update
        async with self.redis_client.pipeline(transaction=True) as pipe:
            await pipe.set(key, self._serialize_session(session))
            await pipe.expire(key, 86400)  # Refresh expiration to 24 hours
            await pipe.execute()
    
    async def remove_player(self, session_id: str, player_id: str) -> bool:
        """Remove a player from a session with per-session locking"""
        lock = await self._get_session_lock(session_id)
        
        async with lock:
            session = await self.get_session(session_id)
            if not session:
                return False
            
            # Find player name before removing
            player = session.get_player(player_id)
            player_name = player.name if player else "Unknown"
            
            session.players = [p for p in session.players if p.id != player_id]
            
            # Add disconnect event
            session.add_event(
                event_type="player_disconnected",
                actor_id=player_id,
                data={
                    "player_name": player_name,
                    "player_id": player_id,
                    "remaining_players": len(session.players)
                }
            )
            
            # If host leaves, end the session or assign new host
            if player_id == session.host_id:
                if session.players:
                    session.host_id = session.players[0].id
                    session.add_event(
                        event_type="host_transferred",
                        actor_id=session.players[0].id,
                        data={
                            "old_host_id": player_id,
                            "new_host_id": session.players[0].id,
                            "new_host_name": session.players[0].name
                        }
                    )
                else:
                    # Delete session from Redis
                    session.add_event(
                        event_type="session_ended",
                        actor_id=player_id,
                        data={"reason": "host_left_no_players"}
                    )

            await self.update_session(session)
            return True
    
    async def add_world_generation_event(self, session: GameSession, host_input: str, 
                                   world_content: str, num_characters: int):
        """Track world generation with LLM interaction"""
        session.add_event(
            event_type="world_generated",
            actor_id=session.host_id,
            data={
                "num_characters": num_characters,
                "world_length": len(world_content)
            },
            llm_request=host_input,
            llm_response=world_content,
            llm_metadata={
                "model": "gemini-2.5-flash",
                "operation": "world_generation"
            }
        )
        await self.update_session(session)
    
    async def add_character_selection_event(self, session: GameSession, player_id: str, 
                                     character_id: str, character_name: str):
        """Track character selection"""
        session.add_event(
            event_type="character_selected",
            actor_id=player_id,
            data={
                "character_id": character_id,
                "character_name": character_name,
                "player_name": session.get_player(player_id).name if session.get_player(player_id) else "Unknown"
            }
        )
        await self.update_session(session)
    
    async def add_selections_locked_event(self, session: GameSession):
        """Track when host locks character selections"""
        session.add_event(
            event_type="selections_locked",
            actor_id=session.host_id,
            data={
                "num_players": len(session.players),
                "selected_characters": [
                    {"player_id": p.id, "player_name": p.name, "character_name": p.character.name}
                    for p in session.players if p.character
                ]
            }
        )
        await self.update_session(session)
    
    async def add_campaign_generation_event(self, session: GameSession, campaign: str):
        """Track campaign generation with LLM interaction"""
        # Build character summary for context
        characters_summary = [
            {"name": p.character.name, "player": p.name}
            for p in session.players if p.character
        ]
        
        session.add_event(
            event_type="campaign_generated",
            actor_id=session.host_id,
            data={
                "campaign_length": len(campaign),
                "num_players": len(session.players),
                "characters": characters_summary
            },
            llm_request=f"World: {session.world.content} | Characters: {json.dumps(characters_summary)}",
            llm_response=campaign,
            llm_metadata={
                "model": "gemini-2.5-flash",
                "operation": "campaign_generation",
                "world_length": len(session.world.content) if session.world else 0
            }
        )
        await self.update_session(session)


# Global session manager instance
session_manager = RedisSessionManager()
