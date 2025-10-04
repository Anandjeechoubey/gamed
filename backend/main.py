from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os
import json

from models import (
    CreateSessionRequest,
    JoinSessionRequest,
    PlayerResponse,
    SessionResponse,
    PlayerStatus,
)
from services import session_manager, ai_dm
from websocket import manager

load_dotenv()

app = FastAPI(title="D&D AI Backend", version="1.0.0")

# Configure CORS
origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"message": "D&D AI Backend API", "status": "running"}


@app.post("/api/sessions/create", response_model=SessionResponse)
async def create_session(request: CreateSessionRequest):
    """Create a new game session"""
    try:
        session = session_manager.create_session(
            host_name=request.host_name,
            max_players=request.max_players
        )
        
        return SessionResponse(
            session_id=session.id,
            host_id=session.host_id,
            players=session.players,
            status=session.status,
            current_turn=session.current_turn
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sessions/join")
async def join_session(request: JoinSessionRequest):
    """Join an existing game session"""
    session, player = session_manager.join_session(
        session_id=request.session_id,
        player_name=request.player_name
    )
    
    if not session or not player:
        raise HTTPException(
            status_code=404,
            detail="Session not found or already started"
        )
    
    # Notify all players in the session
    await manager.broadcast_to_session(
        {
            "type": "player_joined",
            "player": {
                "id": player.id,
                "name": player.name,
                "status": player.status
            },
            "total_players": len(session.players)
        },
        session.id
    )
    
    return {
        "session_id": session.id,
        "player_id": player.id,
        "player_name": player.name
    }


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    """Get session details"""
    session = session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SessionResponse(
        session_id=session.id,
        host_id=session.host_id,
        players=session.players,
        status=session.status,
        current_turn=session.current_turn
    )


@app.post("/api/sessions/{session_id}/start")
async def start_game(session_id: str):
    """Start the game (host only)"""
    session = session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status != "waiting":
        raise HTTPException(status_code=400, detail="Game already started")
    
    # Update session status
    session.status = "active"
    
    # Generate first turn with AI DM
    first_turn = ai_dm.start_game()
    session.game_history.append(first_turn)
    session.current_turn = 1
    
    # Update all players to active
    for player in session.players:
        player.status = PlayerStatus.ACTIVE
    
    session_manager.update_session(session)
    
    # Broadcast game start to all players
    await manager.broadcast_to_session(
        {
            "type": "game_started",
            "turn": {
                "turn_number": first_turn.turn_number,
                "narration": first_turn.narration,
                "prompt": {
                    "type": first_turn.prompt.type,
                    "question": first_turn.prompt.question,
                    "options": first_turn.prompt.options
                }
            }
        },
        session_id
    )
    
    return {"status": "started"}


@app.post("/api/sessions/{session_id}/submit")
async def submit_response(session_id: str, response: PlayerResponse):
    """Submit a player's response"""
    session = session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status != "active":
        raise HTTPException(status_code=400, detail="Game not active")
    
    # Get current turn
    current_turn = session.game_history[-1]
    
    # Store player response
    current_turn.player_responses[response.player_id] = response.response
    
    # Update player status
    player = session.get_player(response.player_id)
    if player:
        player.status = PlayerStatus.SUBMITTED
    
    session_manager.update_session(session)
    
    # Notify all players
    await manager.broadcast_to_session(
        {
            "type": "player_submitted",
            "player_id": response.player_id,
            "submitted_count": len(current_turn.player_responses),
            "total_players": len(session.players)
        },
        session_id
    )
    
    # Check if all players have submitted
    if session.all_players_submitted():
        # Generate next turn with AI
        next_turn = ai_dm.process_turn(
            session.game_history,
            current_turn.player_responses
        )
        
        session.game_history.append(next_turn)
        session.current_turn += 1
        
        # Reset player statuses
        for player in session.players:
            player.status = PlayerStatus.ACTIVE
        
        session_manager.update_session(session)
        
        # Broadcast next turn to all players
        await manager.broadcast_to_session(
            {
                "type": "next_turn",
                "turn": {
                    "turn_number": next_turn.turn_number,
                    "narration": next_turn.narration,
                    "prompt": {
                        "type": next_turn.prompt.type,
                        "question": next_turn.prompt.question,
                        "options": next_turn.prompt.options
                    }
                }
            },
            session_id
        )
    
    return {"status": "submitted"}


@app.websocket("/ws/{session_id}/{player_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str, player_id: str):
    """WebSocket endpoint for real-time game updates"""
    session = session_manager.get_session(session_id)
    
    if not session:
        await websocket.close(code=4004, reason="Session not found")
        return
    
    player = session.get_player(player_id)
    if not player:
        await websocket.close(code=4004, reason="Player not found")
        return
    
    await manager.connect(session_id, player_id, websocket)
    
    try:
        # Send initial connection confirmation
        await manager.send_personal_message(
            {
                "type": "connected",
                "session_id": session_id,
                "player_id": player_id,
                "message": "Connected to game session"
            },
            session_id,
            player_id
        )
        
        # Keep connection alive and handle messages
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle ping messages
            if message.get("type") == "ping":
                await manager.send_personal_message(
                    {"type": "pong"},
                    session_id,
                    player_id
                )
            
    except WebSocketDisconnect:
        manager.disconnect(session_id, player_id)
        
        # Notify other players
        await manager.broadcast_to_session(
            {
                "type": "player_disconnected",
                "player_id": player_id,
                "player_name": player.name
            },
            session_id
        )
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(session_id, player_id)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
