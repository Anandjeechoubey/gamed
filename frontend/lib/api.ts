const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface CreateSessionRequest {
  host_name: string;
  max_players?: number;
}

export interface JoinSessionRequest {
  session_id: string;
  player_name: string;
}

export interface SessionResponse {
  session_id: string;
  host_id: string;
  players: any[];
  status: string;
  current_turn: number;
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
