from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Dict, Any, Union
from datetime import datetime
from enum import Enum
import json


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


class GameEvent(BaseModel):
    """Tracks every action/event in the game for full replay capability"""
    event_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    event_type: str  # e.g., "session_created", "player_joined", "world_generated", "character_selected", etc.
    actor_id: Optional[str] = None  # Player or system that triggered the event
    data: Dict[str, Any] = {}  # Event-specific data
    
    # For LLM interactions
    llm_request: Optional[str] = None  # User input or prompt sent to LLM
    llm_response: Optional[str] = None  # Response from LLM
    llm_metadata: Dict[str, Any] = {}  # Model, tokens, etc.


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
    character_narrative_web: Optional[str] = None  # Generated character narrative web
    campaign: Optional[str] = None  # Generated campaign
    
    # Event tracking for full game replay
    events: List[GameEvent] = []  # Complete chronological event log
    last_updated: datetime = Field(default_factory=datetime.now)
    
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
    
    def add_event(self, event_type: str, actor_id: Optional[str] = None, 
                  data: Dict[str, Any] = None, llm_request: Optional[str] = None,
                  llm_response: Optional[str] = None, llm_metadata: Dict[str, Any] = None) -> GameEvent:
        """Add an event to the session history"""
        import uuid
        event = GameEvent(
            event_id=str(uuid.uuid4()),
            event_type=event_type,
            actor_id=actor_id,
            data=data or {},
            llm_request=llm_request,
            llm_response=llm_response,
            llm_metadata=llm_metadata or {}
        )
        self.events.append(event)
        self.last_updated = datetime.now()
        return event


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
    character_narrative_web: Optional[str] = None
    campaign: Optional[str] = None


class GenerateWorldRequest(BaseModel):
    host_input: str  # Input from host to customize world generation


class SelectCharacterRequest(BaseModel):
    player_id: str
    character_id: str


# Narrative Graph Models
class NarrativeEdge(BaseModel):
    """Edge connecting narrative events in the campaign graph"""
    type: Literal["edge"] = "edge"
    id: str = Field(..., description="Unique edge ID, e.g. 'ED1'. Must be referenced in events' incoming/outgoing_edge_ids.")
    from_event_id: str = Field(..., description="ID of the source event node (e.g., 'EV1').")
    to_event_id: str = Field(..., description="ID of the target event node (e.g., 'EV2').")
    condition: str = Field(..., description="Short condition that causes this edge (player action, outcome, or choice).")
    consequence: str = Field(..., description="Concise summary of narrative/world change from taking this edge.")
    new_stakes: Optional[str] = Field(None, description="How stakes are raised/changed by this edge.")
    optional: bool = Field(False, description="True if this edge is a side-branch (optional path).")
    meta: Optional[Dict[str, Any]] = Field(None, description="Additional metadata for the edge; Feel free to add any additional fields as needed.")


class NarrativeEvent(BaseModel):
    """Event node in the campaign narrative graph"""
    type: Literal["event"] = "event"
    id: str = Field(..., description="Unique event ID, format 'EV<number>' (e.g., 'EV1').")
    name: str = Field(..., description="Short evocative title for the event (3–6 words).")
    success_outcomes: List[str] = Field(..., description="1–3 distinct success outcomes and their immediate narrative effect.")
    failure_outcomes: List[str] = Field(..., description="1–3 distinct failure outcomes and their immediate narrative effect.")
    narrative_purpose: str = Field(..., description="Why this event exists: reveal, escalate, test, redirect, etc.")
    world_context: str = Field(..., description="One- or two-sentence world/faction context that spawned this event.")
    pc_relevance: str = Field(..., description="Which PC arcs this event affects and how.")
    scene_setup: str = Field(..., description="Sensory setup: where, when, who is present, and immediate stakes (2–4 sentences).")
    key_conflict: str = Field(..., description="Central dilemma or decision the party faces in this scene.")
    possible_approaches: List[str] = Field(..., description="2–5 likely player approaches (combat, stealth, diplomacy, trick, ritual).")
    side_effects: Optional[List[str]] = Field(None, description="Small ripple effects that may influence but not break future events.")
    improv_hooks: Optional[List[str]] = Field(None, description="DM improv hooks if players go off-script (1–3 short items).")
    npc_roles: Optional[List[str]] = Field(None, description="Short list of major NPCs and one-line agendas.")
    thematic_resonance: Optional[str] = Field(None, description="Theme or moral question explored by this event.")
    time_pressure: Optional[str] = Field(None, description="If present, the time constraint in play (e.g., 'urgent: 3 rounds').")
    tactical_layer: Optional[str] = Field(None, description="Primary gameplay mode: 'combat', 'social', 'exploration', 'puzzle', 'resource farming'.")
    meta: Optional[Dict[str, Any]] = Field(None, description="Additional metadata for the event; Feel free to add any additional fields as needed.")

class NarrativeGraph(BaseModel):
    """Complete campaign narrative graph"""
    title: str = Field(..., description="Campaign title.")
    description: str = Field(..., description="Short campaign synopsis (2–4 sentences).")
    main_themes: List[str] = Field(..., description="3–6 keywords for core themes.")
    starting_event_id: str = Field(..., description="ID of the starting event (must be one of the events).")
    events: List[NarrativeEvent] = Field(..., description="List of events.")
    edges: List[NarrativeEdge] = Field(..., description="List of edges. Every edge must be referenced by at least one event.")
    current_world_situation: Optional[str] = Field(None, description="Brief description of the world state at campaign start.")
    core_antagonist: Optional[str] = Field(None, description="The main antagonist or looming threat.")
    final_goal: Optional[str] = Field(None, description="What success or failure means for the campaign climax.")
