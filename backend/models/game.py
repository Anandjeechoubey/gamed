from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import datetime
from enum import Enum


class PlayerStatus(str, Enum):
    WAITING = "waiting"
    ACTIVE = "active"
    SUBMITTED = "submitted"


class Player(BaseModel):
    id: str
    name: str
    status: PlayerStatus = PlayerStatus.WAITING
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


class GameSession(BaseModel):
    id: str
    host_id: str
    players: List[Player] = []
    current_turn: int = 0
    game_history: List[GameTurn] = []
    status: Literal["waiting", "active", "completed"] = "waiting"
    created_at: datetime = Field(default_factory=datetime.now)
    max_players: int = 6
    
    def add_player(self, player: Player) -> bool:
        if len(self.players) >= self.max_players:
            return False
        self.players.append(player)
        return True
    
    def get_player(self, player_id: str) -> Optional[Player]:
        return next((p for p in self.players if p.id == player_id), None)
    
    def all_players_submitted(self) -> bool:
        return all(p.status == PlayerStatus.SUBMITTED for p in self.players)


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
