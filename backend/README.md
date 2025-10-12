# D&D AI Backend

FastAPI backend for AI-powered multiplayer D&D game.

## Setup

1. Create virtual environment with uv:
```bash
uv venv
source .venv/bin/activate
```

2. Install dependencies:
```bash
uv pip install -r requirements.txt
```

3. Configure environment:
```bash
cp .env.example .env
# Edit .env and add your Google Cloud project details
# See VERTEX_AI_SETUP.md for complete setup instructions
```

4. Run the server:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

- `POST /api/sessions/create` - Create a new game session
- `POST /api/sessions/join` - Join an existing session
- `GET /api/sessions/{session_id}` - Get session details
- `WS /ws/{session_id}/{player_id}` - WebSocket connection for real-time gameplay

## Architecture

- **main.py** - FastAPI application entry point
- **models/** - Pydantic models for data validation
- **services/** - Business logic (session management, AI integration)
- **websocket/** - WebSocket connection manager
