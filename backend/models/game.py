from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Dict, Any
from datetime import datetime
from enum import Enum


class PlayerStatus(str, Enum):
    WAITING = "waiting"
    CHARACTER_SELECTION = "character_selection"
    READY = "ready"
    ACTIVE = "active"
    SUBMITTED = "submitted"


class Character(BaseModel):
    """RPG Character model"""
    id: str
    name: str
    description: str
    attributes: Dict[str, Any] = {}  # Flexible character attributes
    backstory: str = ""
    

class Player(BaseModel):
    id: str
    name: str
    status: PlayerStatus = PlayerStatus.WAITING
    character: Optional[Character] = None  # Selected character
    joined_at: datetime = Field(default_factory=datetime.now)


class PromptType(str, Enum):
    MCQ = "mcq"
    TEXT = "text"


class Prompt(BaseModel):
    type: PromptType
    question: str
    options: Optional[List[str]] = None  # For MCQ
    max_length: int = 200  # For text input


class GameTurn(BaseModel):
    turn_number: int
    narration: str
    prompt: Prompt
    player_responses: dict[str, str] = {}
    timestamp: datetime = Field(default_factory=datetime.now)


class World(BaseModel):
    """Generated world model"""
    content: str  # Full world generation content
    generated_at: datetime = Field(default_factory=datetime.now)


class GameSession(BaseModel):
    id: str
    host_id: str
    players: List[Player] = []
    current_turn: int = 0
    game_history: List[GameTurn] = []
    status: Literal["waiting", "world_generated", "character_selection", "ready", "active", "completed"] = "waiting"
    created_at: datetime = Field(default_factory=datetime.now)
    max_players: int = 6
    world: Optional[World] = None  # Generated world
    available_characters: List[Character] = []  # Characters generated for players
    campaign: Optional[str] = None  # Generated campaign
    
    def add_player(self, player: Player) -> bool:
        if len(self.players) >= self.max_players:
            return False
        self.players.append(player)
        return True
    
    def get_player(self, player_id: str) -> Optional[Player]:
        return next((p for p in self.players if p.id == player_id), None)
    
    def all_players_submitted(self) -> bool:
        return all(p.status == PlayerStatus.SUBMITTED for p in self.players)
    
    def all_players_ready(self) -> bool:
        """Check if all players have selected characters"""
        return all(p.status == PlayerStatus.READY for p in self.players)
    
    def get_character(self, character_id: str) -> Optional[Character]:
        """Get a character by ID from available characters"""
        return next((c for c in self.available_characters if c.id == character_id), None)
    
    def is_character_selected(self, character_id: str) -> bool:
        """Check if a character is already selected by a player"""
        return any(p.character and p.character.id == character_id for p in self.players)


class CreateSessionRequest(BaseModel):
    host_name: str
    max_players: int = Field(default=6, ge=2, le=6)


class JoinSessionRequest(BaseModel):
    session_id: str
    player_name: str


class PlayerResponse(BaseModel):
    player_id: str
    response: str


class SessionResponse(BaseModel):
    session_id: str
    host_id: str
    players: List[Player]
    status: str
    current_turn: int
    world: Optional[World] = None
    available_characters: List[Character] = []
    campaign: Optional[str] = None


class GenerateWorldRequest(BaseModel):
    host_input: str  # Input from host to customize world generation


class SelectCharacterRequest(BaseModel):
    player_id: str
    character_id: str
