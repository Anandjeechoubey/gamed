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
  [key: string]: any;
}
