import { User, GameHistory } from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Export function to get API URL for use in other components
export const getApiUrl = () => API_URL;

export interface CreateUserRequest {
  handle: string;
  display_name: string;
}

export interface LoginRequest {
  handle: string;
}

export interface CreateSessionRequest {
  host_name: string;
  user_handle: string;
  max_players?: number;
}

export interface JoinSessionRequest {
  session_id: string;
  player_name: string;
  user_handle: string;
}

export interface SessionResponse {
  session_id: string;
  host_id: string;
  players: any[];
  status: string;
  current_turn: number;
  world?: any;
  available_characters?: any[];
  campaign?: string;
  current_scene?: any;
}

export interface JoinResponse {
  session_id: string;
  player_id: string;
  player_name: string;
}

export interface SubmitResponseRequest {
  player_id: string;
  response: string;
}

export const api = {
  // User endpoints
  async registerUser(data: CreateUserRequest): Promise<User> {
    const response = await fetch(`${API_URL}/api/users/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Failed to register user");
    }

    return response.json();
  },

  async loginUser(data: LoginRequest): Promise<User> {
    const response = await fetch(`${API_URL}/api/users/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Failed to login");
    }

    return response.json();
  },

  async getUserGames(handle: string): Promise<GameHistory[]> {
    const response = await fetch(`${API_URL}/api/users/${handle}/games`);

    if (!response.ok) {
      throw new Error("Failed to get user games");
    }

    return response.json();
  },

  async getGameHistory(sessionId: string): Promise<any> {
    const response = await fetch(`${API_URL}/api/games/${sessionId}/history`);

    if (!response.ok) {
      throw new Error("Failed to get game history");
    }

    return response.json();
  },

  async getActiveGames(handle: string): Promise<GameHistory[]> {
    const response = await fetch(`${API_URL}/api/users/${handle}/active-games`);

    if (!response.ok) {
      throw new Error("Failed to get active games");
    }

    return response.json();
  },

  async resumeGame(sessionId: string, data: JoinSessionRequest): Promise<any> {
    const response = await fetch(`${API_URL}/api/sessions/${sessionId}/resume`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Failed to resume game");
    }

    return response.json();
  },

  async completeGame(sessionId: string): Promise<{ status: string }> {
    const response = await fetch(`${API_URL}/api/sessions/${sessionId}/complete`, {
      method: "POST",
    });

    if (!response.ok) {
      throw new Error("Failed to complete game");
    }

    return response.json();
  },

  // Session endpoints
  async createSession(data: CreateSessionRequest): Promise<SessionResponse> {
    const response = await fetch(`${API_URL}/api/sessions/create`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      throw new Error("Failed to create session");
    }

    return response.json();
  },

  async joinSession(data: JoinSessionRequest): Promise<JoinResponse> {
    const response = await fetch(`${API_URL}/api/sessions/join`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      throw new Error("Failed to join session");
    }

    return response.json();
  },

  async getSession(sessionId: string): Promise<SessionResponse> {
    const response = await fetch(`${API_URL}/api/sessions/${sessionId}`);

    if (!response.ok) {
      throw new Error("Failed to get session");
    }

    return response.json();
  },

  async startGame(sessionId: string): Promise<{ status: string }> {
    const response = await fetch(`${API_URL}/api/sessions/${sessionId}/start`, {
      method: "POST",
    });

    if (!response.ok) {
      throw new Error("Failed to start game");
    }

    return response.json();
  },

  async submitResponse(
    sessionId: string,
    data: SubmitResponseRequest
  ): Promise<{ status: string }> {
    const response = await fetch(`${API_URL}/api/sessions/${sessionId}/submit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      throw new Error("Failed to submit response");
    }

    return response.json();
  },
};
