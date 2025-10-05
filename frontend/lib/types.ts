export enum PlayerStatus {
  WAITING = "waiting",
  CHARACTER_SELECTION = "character_selection",
  READY = "ready",
  ACTIVE = "active",
  SUBMITTED = "submitted",
}

export interface Player {
  id: string;
  name: string;
  status: PlayerStatus;
  joined_at: string;
}

export enum PromptType {
  MCQ = "mcq",
  TEXT = "text",
}

export interface Prompt {
  type: PromptType;
  question: string;
  options?: string[];
  max_length?: number;
}

export interface GameTurn {
  turn_number: number;
  narration: string;
  prompt: Prompt;
  player_responses?: Record<string, string>;
  timestamp: string;
}

export interface GameSession {
  id: string;
  host_id: string;
  players: Player[];
  current_turn: number;
  game_history: GameTurn[];
  status: "waiting" | "active" | "completed";
  created_at: string;
  max_players: number;
}

export interface WSMessage {
  type: string;
  [key: string]: unknown;
}

export interface User {
  handle: string;
  display_name: string;
  created_at: string;
}

export interface GameParticipant {
  user_handle: string;
  character_name: string | null;
  joined_at: string;
}

export interface GameHistory {
  id: number;
  session_id: string;
  host_handle: string;
  status: string;
  created_at: string;
  completed_at: string | null;
  participant_count: number;
  participants: GameParticipant[];
}

export interface GameEvent {
  event_id: string;
  timestamp: string;
  event_type: string;
  actor_id: string | null;
  data: Record<string, unknown>;
  llm_request: string | null;
  llm_response: string | null;
  llm_metadata: Record<string, unknown>;
}
