"""Database Pydantic models for MongoDB collections"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class DBUser(BaseModel):
    """User document model"""
    handle: str
    display_name: str
    created_at: str
    last_login: str
    
    @classmethod
    def create(cls, handle: str, display_name: str) -> "DBUser":
        """Create a new user with timestamps"""
        now = datetime.now().isoformat()
        return cls(
            handle=handle,
            display_name=display_name,
            created_at=now,
            last_login=now
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary for MongoDB"""
        return self.model_dump()


class DBGame(BaseModel):
    """Game document model"""
    session_id: str
    host_handle: str
    status: str = "active"  # active, completed
    created_at: str
    completed_at: Optional[str] = None
    world_content: Optional[str] = None
    campaign_content: Optional[str] = None
    events_json: Optional[str] = None
    
    @classmethod
    def create(cls, session_id: str, host_handle: str) -> "DBGame":
        """Create a new game"""
        return cls(
            session_id=session_id,
            host_handle=host_handle,
            status="active",
            created_at=datetime.now().isoformat(),
            completed_at=None,
            world_content=None,
            campaign_content=None,
            events_json=None,
            character_avatars={},
            scene_background_url=None
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary for MongoDB"""
        return self.model_dump()


class DBGameParticipant(BaseModel):
    """Game participant document model"""
    session_id: str
    user_handle: str
    character_name: Optional[str] = None
    joined_at: str
    
    @classmethod
    def create(cls, session_id: str, user_handle: str) -> "DBGameParticipant":
        """Create a new participant"""
        return cls(
            session_id=session_id,
            user_handle=user_handle,
            character_name=None,
            joined_at=datetime.now().isoformat()
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary for MongoDB"""
        return self.model_dump()


class DBGameWithParticipants(DBGame):
    """Game with participants (for queries)"""
    participants: List[DBGameParticipant] = Field(default_factory=list)
    participant_count: int = 0
    
    @classmethod
    def from_game_and_participants(
        cls, 
        game_dict: dict, 
        participants: List[dict]
    ) -> "DBGameWithParticipants":
        """Create from game dict and participant list"""
        participant_models = [DBGameParticipant(**p) for p in participants]
        return cls(
            **game_dict,
            participants=participant_models,
            participant_count=len(participant_models)
        )
