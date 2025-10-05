from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from services.redis_session_manager import session_manager
from services.ai_dm import ai_dm
from websocket.connection_manager import manager
from models import (
    CreateSessionRequest,
    JoinSessionRequest,
    PlayerResponse,
    SessionResponse,
    GenerateWorldRequest,
    SelectCharacterRequest,
    PlayerStatus,
    NarrativeGraph,
    NarrativeEvent,
    NarrativeEdge,
)
import json
import os
from dotenv import load_dotenv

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
            current_turn=session.current_turn,
            world=session.world,
            available_characters=session.available_characters,
            character_narrative_web=session.character_narrative_web,
            campaign=session.campaign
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
    broadcast_message = {
        "type": "player_joined",
        "player": {
            "id": player.id,
            "name": player.name,
            "status": player.status
        },
        "total_players": len(session.players)
    }
    print(f"Broadcasting player_joined: {broadcast_message} to session {session.id}")
    print(f"Connected players in session: {manager.get_session_player_count(session.id)}")
    await manager.broadcast_to_session(broadcast_message, session.id)
    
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
        current_turn=session.current_turn,
        world=session.world,
        available_characters=session.available_characters,
        character_narrative_web=session.character_narrative_web,
        campaign=session.campaign
    )


@app.post("/api/sessions/{session_id}/world")
async def generate_world(session_id: str, request: GenerateWorldRequest):
    """Generate world for the game (host only)"""
    session = session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status != "waiting":
        raise HTTPException(status_code=400, detail="World already generated")
    
    # Generate world with tracking
    world, prompt_used, world_response = ai_dm.generate_world(request.host_input)
    session.world = world
    session.status = "world_generated"
    
    # Track world generation event
    session.add_event(
        event_type="world_generation_started",
        actor_id=session.host_id,
        data={"host_input": request.host_input},
        llm_request=prompt_used,
        llm_response=world_response,
        llm_metadata={"model": "gemini-2.0-flash-exp", "operation": "world_generation"}
    )
    
    # Generate 2x characters based on number of players
    num_players = len(session.players)
    characters = ai_dm.generate_characters(num_players * 2, world)
    session.available_characters = characters
    session.status = "character_selection"
    
    # Track character generation
    session.add_event(
        event_type="characters_generated",
        actor_id="system",
        data={
            "num_characters": len(characters),
            "character_names": [c.name for c in characters]
        }
    )
    
    # Update all players to character selection status
    for player in session.players:
        player.status = PlayerStatus.CHARACTER_SELECTION
    
    session_manager.update_session(session)
    
    # Broadcast to all players
    await manager.broadcast_to_session(
        {
            "type": "world_generated",
            "characters": [{
                "id": c.id,
                "name": c.name,
                "description": c.description,
                "attributes": c.attributes,
                "backstory": c.backstory
            } for c in characters]
        },
        session_id
    )
    
    return {"status": "world_generated", "num_characters": len(characters)}


@app.post("/api/sessions/{session_id}/select_character")
async def select_character(session_id: str, request: SelectCharacterRequest):
    """Player selects/changes their character (before host confirms)"""
    session = session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status != "character_selection":
        raise HTTPException(status_code=400, detail="Not in character selection phase")
    
    # Get the player
    player = session.get_player(request.player_id)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    
    # Check if character exists
    character = session.get_character(request.character_id)
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    
    # Check if character is already selected by another player
    if session.is_character_selected(request.character_id):
        # Check if it's selected by the same player (allowing re-selection)
        if player.character and player.character.id != request.character_id:
            raise HTTPException(status_code=400, detail="Character already selected by another player")
    
    # Assign character to player (or change their selection)
    player.character = character
    player.status = PlayerStatus.CHARACTER_SELECTION  # Keep in selection state until host confirms
    
    # Track character selection event
    session_manager.add_character_selection_event(
        session, request.player_id, request.character_id, character.name
    )
    
    # Notify all players
    await manager.broadcast_to_session(
        {
            "type": "character_selected",
            "player_id": request.player_id,
            "player_name": player.name,
            "character": {
                "id": character.id,
                "name": character.name
            },
            "selected_count": sum(1 for p in session.players if p.character is not None),
            "total_players": len(session.players)
        },
        session_id
    )
    
    return {"status": "character_selected"}


@app.post("/api/sessions/{session_id}/lock_selections")
async def lock_character_selections(session_id: str):
    """Lock character selections and transition to ready state (host only)"""
    session = session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status != "character_selection":
        raise HTTPException(status_code=400, detail="Not in character selection phase")
    
    # Check if all players have selected characters
    if not all(p.character is not None for p in session.players):
        raise HTTPException(status_code=400, detail="Not all players have selected characters")
    
    # Lock selections and transition to ready
    session.status = "ready"
    for player in session.players:
        player.status = PlayerStatus.READY
    
    # Track selections locked event
    session_manager.add_selections_locked_event(session)
    
    # Notify all players
    await manager.broadcast_to_session(
        {
            "type": "selections_locked",
            "message": "Character selections are locked. Host can now start the campaign."
        },
        session_id
    )
    
    return {"status": "selections_locked"}


@app.post("/api/sessions/{session_id}/start")
async def start_campaign(session_id: str):
    """Generate and display campaign story (host only)"""
    session = session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status != "ready":
        raise HTTPException(status_code=400, detail="Not all players are ready")
    
    # Get selected characters
    selected_characters = [p.character for p in session.players if p.character]
    print(f"Generating campaign with world content length: {len(session.world.content) if session.world else 0}")
    print(f"Number of characters: {len(selected_characters)}")
    
    # Step 1: Generate character narrative web
    print("Step 1: Generating character narrative web...")
    character_narrative_web, char_web_prompt, char_web_response = ai_dm.generate_character_narrative_web(
        session.world, selected_characters
    )
    session.character_narrative_web = character_narrative_web
    
    # Track character narrative web generation event
    session.add_event(
        event_type="character_narrative_web_generated",
        actor_id=session.host_id,
        data={
            "narrative_web_length": len(character_narrative_web),
            "num_characters": len(selected_characters)
        },
        llm_request=char_web_prompt[:1000],  # Truncate for storage
        llm_response=char_web_response,
        llm_metadata={"model": "gemini-2.0-flash-exp", "operation": "character_narrative_web_generation"}
    )
    
    # Step 2: Generate campaign narrative web using thinking model
    print("Step 2: Generating campaign narrative web with thinking model...")
    narrative_graph, campaign_prompt, campaign_response = ai_dm.generate_campaign_narrative_web(
        session.world, selected_characters, character_narrative_web
    )
    
    # Store the narrative graph as JSON string
    session.campaign = narrative_graph.model_dump_json(indent=2)
    session.status = "active"
    
    # Track campaign generation event
    session.add_event(
        event_type="campaign_started",
        actor_id=session.host_id,
        data={
            "campaign_title": narrative_graph.title,
            "num_events": len(narrative_graph.events),
            "num_edges": len(narrative_graph.edges),
            "num_players": len(session.players),
            "characters": [{"name": c.name, "player": p.name} for p in session.players if p.character for c in [p.character]]
        },
        llm_request=campaign_prompt[:1000],  # Truncate for storage
        llm_response=campaign_response[:2000],  # Truncate for storage
        llm_metadata={"model": "gemini-2.0-flash-thinking-exp", "operation": "campaign_narrative_web_generation"}
    )
    
    # Update all players to active
    for player in session.players:
        player.status = PlayerStatus.ACTIVE
    
    session_manager.update_session(session)
    
    # Broadcast campaign narrative to all players (send structured data)
    await manager.broadcast_to_session(
        {
            "type": "campaign_started",
            "campaign": narrative_graph.model_dump(),  # Send as dict for frontend
            "character_narrative_web": character_narrative_web
        },
        session_id
    )
    
    return {"status": "campaign_started"}


# Remove turn-based gameplay for now
# @app.post("/api/sessions/{session_id}/submit")
# async def submit_response(session_id: str, response: PlayerResponse):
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
    # Accept the connection first
    await websocket.accept()
    
    # Validate session and player after accepting
    session = session_manager.get_session(session_id)
    
    if not session:
        await websocket.close(code=4004, reason="Session not found")
        return
    
    player = session.get_player(player_id)
    if not player:
        await websocket.close(code=4004, reason="Player not found")
        return
    
    # Register the connection (don't accept again since we already did)
    if session_id not in manager.active_connections:
        manager.active_connections[session_id] = {}
    manager.active_connections[session_id][player_id] = websocket
    
    try:
        # Send initial connection confirmation
        await websocket.send_text(json.dumps({
            "type": "connected",
            "session_id": session_id,
            "player_id": player_id,
            "message": "Connected to game session"
        }))
        
        print(f"WebSocket connected: session={session_id}, player={player_id}")
        
        # Keep connection alive and handle messages
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle ping messages
            if message.get("type") == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
            
    except WebSocketDisconnect:
        print(f"WebSocket disconnected: session={session_id}, player={player_id}")
        manager.disconnect(session_id, player_id)
        
        # Remove player from session if still in waiting phase
        session = session_manager.get_session(session_id)
        if session and session.status == "waiting":
            session.players = [p for p in session.players if p.id != player_id]
            session_manager.update_session(session)
        
        # Notify other players
        if session:
            await manager.broadcast_to_session(
                {
                    "type": "player_disconnected",
                    "player_id": player_id,
                    "player_name": player.name
                },
                session_id
            )
    except Exception as e:
        print(f"WebSocket error: session={session_id}, player={player_id}, error={e}")
        import traceback
        traceback.print_exc()
        manager.disconnect(session_id, player_id)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
