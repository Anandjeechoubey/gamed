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


class PlayerStats(BaseModel):
    """Player's game stats that evolve during gameplay"""
    health: int = 100
    max_health: int = 100
    experience: int = 0
    level: int = 1
    inventory: List[str] = []  # Items acquired during gameplay
    status_effects: List[str] = []  # Buffs/debuffs
    notes: str = ""  # Player's personal notes
    

class Player(BaseModel):
    id: str
    name: str
    status: PlayerStatus = PlayerStatus.WAITING
    character: Optional[Character] = None  # Selected character
    stats: PlayerStats = Field(default_factory=PlayerStats)  # Player's gameplay stats
    joined_at: datetime = Field(default_factory=datetime.now)
    current_event_id: Optional[str] = None  # Current event in narrative graph
    event_progression: List[str] = []  # List of event IDs completed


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


class SceneObjective(BaseModel):
    """What players need to accomplish in a scene"""
    description: str
    completed: bool = False
    success_conditions: List[str] = []


class PlayerAction(BaseModel):
    """A player's action within a scene"""
    action_id: str
    player_id: str
    player_name: str
    action_text: str  # What the player wants to do
    timestamp: datetime = Field(default_factory=datetime.now)
    dm_response: Optional[str] = None  # DM's narration of the outcome
    stat_changes: Dict[str, Any] = {}  # HP changes, items gained, etc.


class Scene(BaseModel):
    """A dynamic scene within the campaign"""
    scene_id: str
    scene_number: int
    event_id: str
    title: str
    description: str  # Initial scene setting
    objective: SceneObjective
    actions: List[PlayerAction] = []  # All actions taken in this scene
    current_turn_player: Optional[str] = None  # Which player's turn it is
    status: Literal["active", "completed"] = "active"
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    outcome_summary: Optional[str] = None  # Summary when scene completes


# Note: NarrativeEvent, NarrativeEdge, and NarrativeGraph are defined later in the file
# with detailed Field descriptions for better LLM schema generation


class GameEvent(BaseModel):
    """Tracks every action/event in the game for full replay capability"""
    event_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    actor_id: Optional[str] = None  # Player or system that triggered the event
    data: Dict[str, Any] = {}  # Event-specific data
    participating_players: List[str] = Field(min_length=1)  # At least one player required
    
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
    
    # Multi-stage narrative generation
    character_narrative_web: Optional[str] = None  # Step 1: Interweaved PC arcs
    campaign: Optional[str] = None  # Step 2: Campaign narrative (story guide)
    narrative_graph: Optional["NarrativeGraph"] = None  # Step 3: Complete narrative graph (forward reference)
    
    # Scene-based gameplay
    scenes: List[Scene] = []  # All scenes in the game
    current_scene: Optional[Scene] = None  # Active scene
    current_narrative_event_id: Optional[str] = None  # Current node in narrative graph
    campaign_progress: int = 0  # % of campaign completed
    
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
                  data: Dict[str, Any] = None, participating_players: List[str] = None,
                  scene_type: Literal["intro_scene", "transition_scene", "main_event"] = None,
                  llm_request: Optional[str] = None,
                  llm_response: Optional[str] = None, llm_metadata: Dict[str, Any] = None) -> GameEvent:
        """Add an event to the session history
        
        Args:
            event_type: Event type string (legacy, kept for backward compat)
            scene_type: New Literal type for scene types (intro_scene, transition_scene, main_event)
        """
        import uuid
        
        # If scene_type not provided, try to infer from event_type or use default
        if scene_type is None:
            if "intro" in event_type.lower():
                scene_type = "intro_scene"
            elif "transition" in event_type.lower():
                scene_type = "transition_scene"
            else:
                scene_type = "main_event"
        
        event = GameEvent(
            event_id=str(uuid.uuid4()),
            actor_id=actor_id,
            data=data or {},
            participating_players=participating_players or ["system"],  # Default to system if not provided
            event_type=scene_type,
            llm_request=llm_request,
            llm_response=llm_response,
            llm_metadata=llm_metadata or {}
        )
        self.events.append(event)
        self.last_updated = datetime.now()
        return event


class CreateSessionRequest(BaseModel):
    host_name: str
    user_handle: str
    max_players: int = Field(default=6, ge=1, le=6)


class JoinSessionRequest(BaseModel):
    session_id: str
    player_name: str
    user_handle: str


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
    user_handle: str


class CreateUserRequest(BaseModel):
    handle: str = Field(min_length=3, max_length=20, pattern=r"^[a-zA-Z0-9_]+$")
    display_name: str = Field(min_length=1, max_length=50)


class LoginRequest(BaseModel):
    handle: str


class UserResponse(BaseModel):
    handle: str
    display_name: str
    created_at: str


class GameHistoryResponse(BaseModel):
    id: Optional[int] = None
    session_id: str
    host_handle: str
    status: str
    created_at: str
    completed_at: Optional[str] = None
    participant_count: int
    participants: List[Dict[str, Any]]


class PlayerActionRequest(BaseModel):
    player_id: str
    action_text: str  # What the player wants to do


class StartSceneRequest(BaseModel):
    """Request to generate a new scene"""
    pass  # System will use current game state


# Narrative Graph Models (Detailed Version - Used for LLM generation)
class NarrativeEdge(BaseModel):
    """Edge connecting narrative events in the campaign graph"""
    from_event_id: str = Field(..., description="ID of the source event node (e.g., 'EV1').")
    to_event_id: str = Field(..., description="ID of the target event node (e.g., 'EV2').")
    condition: str = Field(..., description="Short condition that causes this edge (player action, outcome, or choice).")
    description: str = Field(..., description="What happens during this transition - narrative consequences, world changes, and new stakes.")


class NarrativeEvent(BaseModel):
    """Event node in the campaign narrative graph"""
    event_type: Literal["character_intro", "main_event", "transition_event"] = "main_event"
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
    participating_players: List[str] = Field(min_length=1, description="List of player IDs required for this event")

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
