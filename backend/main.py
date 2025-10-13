from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from services.redis_session_manager import session_manager
from services.ai_dm import ai_dm
from services.asset_generator import asset_generator
from services.database import db
from services.gcp_storage import storage_service
from websocket.connection_manager import manager
from models import (
    CreateSessionRequest,
    JoinSessionRequest,
    SessionResponse,
    GenerateWorldRequest,
    SelectCharacterRequest,
    PlayerStatus,
    CreateUserRequest,
    LoginRequest,
    UserResponse,
    GameHistoryResponse,
    PlayerActionRequest,
)
import json
import os
import base64
import asyncio
from typing import List
import uuid
from datetime import datetime
from dotenv import load_dotenv
from models.game import Character

load_dotenv()

app = FastAPI(title="D&D AI Backend", version="1.0.0")

# Configure CORS
# Read from environment variable, support multiple origins separated by commas
cors_origins_str = os.getenv("CORS_ORIGINS", "http://localhost:3000")
environment = os.getenv("ENVIRONMENT", "development")

if environment == "development":
    # In development, allow all origins for easy local network multiplayer
    origins = ["*"]
    print(f"🌐 CORS enabled for ALL origins (development mode)")
else:
    # In production, use specific allowed origins
    origins = [origin.strip() for origin in cors_origins_str.split(",")]
    print(f"🌐 CORS enabled for origins: {origins}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize database and Redis on startup"""
    await db.init_database()
    await session_manager.initialize()


@app.get("/")
async def root():
    return {"message": "D&D AI Backend API", "status": "running"}


@app.post("/api/users/register", response_model=UserResponse)
async def register_user(request: CreateUserRequest):
    """Register a new user with a unique handle"""
    user = await db.create_user(request.handle, request.display_name)
    if not user:
        raise HTTPException(status_code=400, detail="Handle already taken")
    return UserResponse(**user.model_dump())


@app.post("/api/users/login", response_model=UserResponse)
async def login_user(request: LoginRequest):
    """Login with existing handle"""
    user = await db.get_user(request.handle)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Update last login
    await db.update_last_login(request.handle)
    
    return UserResponse(
        handle=user.handle,
        display_name=user.display_name,
        created_at=user.created_at
    )


@app.get("/api/users/{handle}/games", response_model=list[GameHistoryResponse])
async def get_user_games(handle: str):
    """Get all games for a user"""
    user = await db.get_user(handle)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    games = await db.get_user_games(handle)
    return [GameHistoryResponse(**game.model_dump()) for game in games]


@app.get("/api/users/{handle}/active-games")
async def get_active_games(handle: str):
    """Get only active games for a user (for resume functionality)"""
    user = await db.get_user(handle)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    games = await db.get_user_games(handle)
    # Filter for active games that still exist in Redis
    active_games = []
    for game in games:
        if game.status == "active":
            # Check if session still exists in Redis
            session = await session_manager.get_session(game.session_id)
            if session:
                active_games.append(game.model_dump())
    
    return active_games


@app.get("/api/games/{session_id}/history")
async def get_game_history(session_id: str):
    """Get full game history including events"""
    game = await db.get_game_by_session(session_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    
    # Convert to dict and parse events if available
    game_dict = game.model_dump()
    if game.events_json:
        game_dict["events"] = json.loads(game.events_json)
    
    return game_dict


@app.post("/api/sessions/{session_id}/complete")
async def complete_game(session_id: str):
    """Mark a game as completed (host only)"""
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Update session status
    session.status = "completed"
    
    # Save final events to database
    events_json = json.dumps([{
        "event_id": e.event_id,
        "timestamp": e.timestamp.isoformat(),
        "event_type": e.event_type,
        "actor_id": e.actor_id,
        "data": e.data,
        "llm_request": e.llm_request,
        "llm_response": e.llm_response,
        "llm_metadata": e.llm_metadata
    } for e in session.events])
    
    await db.update_game(
        session_id,
        events_json=events_json,
        status="completed"
    )
    
    await session_manager.update_session(session)
    
    # Notify all players
    await manager.broadcast_to_session(
        {
            "type": "game_completed",
            "message": "Game has been completed by the host"
        },
        session_id
    )
    
    return {"status": "completed"}


@app.post("/api/sessions/{session_id}/resume")
async def resume_game(session_id: str, request: JoinSessionRequest):
    """Resume an active game session"""
    # Check if game exists in database
    game = await db.get_game_by_session(session_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    
    if game.status not in ["active", "waiting", "world_generated", "character_selection", "ready"]:
        raise HTTPException(status_code=400, detail="Game is not active or resumable")
    
    # Check if session exists in Redis
    session = await session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session has expired")
    
    # Verify user is a participant
    user = await db.get_user(request.user_handle)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    is_participant = any(p.user_handle == request.user_handle for p in game.participants)
    if not is_participant:
        raise HTTPException(status_code=403, detail="You are not a participant in this game")
    
    # Find the player in the session
    player = next((p for p in session.players if p.name == request.player_name), None)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found in session")
    
    return {
        "session_id": session.id,
        "player_id": player.id,
        "player_name": player.name,
        "status": session.status,
        "can_resume": True
    }


@app.post("/api/sessions/create", response_model=SessionResponse)
async def create_session(request: CreateSessionRequest):
    """Create a new game session"""
    try:
        # Verify user exists
        user = await db.get_user(request.user_handle)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        session = await session_manager.create_session(
            host_name=request.host_name,
            max_players=request.max_players
        )
        
        # Create game record in database
        await db.create_game(session.id, request.user_handle)
        
        # Add host as participant
        await db.add_participant(session.id, request.user_handle)
        
        return SessionResponse(
            session_id=session.id,
            host_id=session.host_id,
            players=session.players,
            status=session.status,
            current_turn=session.current_turn,
            world=session.world,
            available_characters=session.available_characters,
            campaign=session.campaign
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sessions/join")
async def join_session(request: JoinSessionRequest):
    """Join an existing game session"""
    # Verify user exists
    user = await db.get_user(request.user_handle)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    session, player = await session_manager.join_session(
        session_id=request.session_id,
        player_name=request.player_name
    )
    
    if not session or not player:
        raise HTTPException(
            status_code=404,
            detail="Session not found or already started"
        )
    
    # Add user as participant in database
    await db.add_participant(request.session_id, request.user_handle)
    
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
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Serialize current scene if it exists
    current_scene_data = None
    if session.current_scene:
        current_scene_data = {
            "scene_id": session.current_scene.scene_id,
            "scene_number": session.current_scene.scene_number,
            "title": session.current_scene.title,
            "description": session.current_scene.description,
            "objective": {
                "description": session.current_scene.objective.description,
                "completed": session.current_scene.objective.completed
            },
            "current_turn_player": session.current_scene.current_turn_player,
            "actions": [{
                "action_id": a.action_id,
                "player_id": a.player_id,
                "player_name": a.player_name,
                "action_text": a.action_text,
                "narration": a.dm_response,
                "stat_changes": a.stat_changes
            } for a in session.current_scene.actions]
        }
    
    return {
        "session_id": session.id,
        "host_id": session.host_id,
        "players": session.players,
        "status": session.status,
        "current_turn": session.current_turn,
        "world": session.world,
        "available_characters": session.available_characters,
        "campaign": session.campaign,
        "current_scene": current_scene_data
    }


async def generate_character_avatars(session_id: str, characters: List[Character]):
    """Background task to generate avatars for all characters"""
    for character in characters:
        try:
            # Generate avatar for this character
            avatar_bytes = await asset_generator.generate_avatar(
                description=f"{character.name}: {character.description}",
                style="fantasy art, detailed character portrait, D&D style"
            )
            
            if avatar_bytes:
                # Upload to GCP Storage
                avatar_url = await storage_service.upload_avatar(
                    image_bytes=avatar_bytes,
                    session_id=session_id,
                    character_id=character.id
                )
                
                if avatar_url:
                    # Store URL in MongoDB
                    await db.add_character_avatar(
                        session_id=session_id,
                        character_id=character.id,
                        avatar_url=avatar_url
                    )
                    
                    # Send via WebSocket to all connected players in the session
                    await manager.broadcast_to_session(
                        {
                            "type": "character_avatar_generated",
                            "character_id": character.id,
                            "character_name": character.name,
                            "avatar": avatar_url
                        },
                        session_id
                    )
                    
                    print(f"Generated, uploaded, and sent avatar for {character.name}: {avatar_url}")
                else:
                    print(f"Failed to upload avatar for {character.name}")
            else:
                print(f"Failed to generate avatar for {character.name}")
                
        except Exception as e:
            print(f"Error generating avatar for {character.name}: {e}")
            # Continue with other characters even if one fails
            continue
        
        # Small delay to avoid rate limiting
        await asyncio.sleep(0.5)


async def generate_scene_background_task(session_id: str, world_description: str):
    """Background task to generate scene background for the game"""
    try:
        # Extract first 500 chars of world description for the background
        description = world_description[:500] if len(world_description) > 500 else world_description
        
        print(f"Generating scene background for session {session_id}...")
        
        # Generate scene background
        background_bytes = await asset_generator.generate_scene_background(
            description=description,
            style="epic fantasy landscape, cinematic, atmospheric, immersive D&D environment"
        )
        
        if background_bytes:
            # Upload to GCP Storage
            background_url = await storage_service.upload_scene_background(
                image_bytes=background_bytes,
                session_id=session_id
            )
            
            if background_url:
                # Store URL in MongoDB
                await db.update_scene_background(
                    session_id=session_id,
                    background_url=background_url
                )
                
                # Send via WebSocket to all connected players in the session
                await manager.broadcast_to_session(
                    {
                        "type": "scene_background_generated",
                        "background": background_url
                    },
                    session_id
                )
                
                print(f"Generated, uploaded, and sent scene background for session {session_id}: {background_url}")
            else:
                print(f"Failed to upload scene background for session {session_id}")
        else:
            print(f"Failed to generate scene background for session {session_id}")
            
    except Exception as e:
        print(f"Error generating scene background: {e}")
        import traceback
        traceback.print_exc()


@app.post("/api/sessions/{session_id}/world")
async def generate_world(session_id: str, request: GenerateWorldRequest, background_tasks: BackgroundTasks):
    """Generate world for the game (host only)"""
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status != "waiting":
        raise HTTPException(status_code=400, detail="World already generated")
    
    # Generate world with tracking
    world, prompt_used, world_response = await ai_dm.generate_world(request.host_input)
    session.world = world
    session.status = "world_generated"
    
    # Track world generation event
    session.add_event(
        event_type="world_generation_started",
        actor_id=session.host_id,
        data={"host_input": request.host_input},
        llm_request=prompt_used,
        llm_response=world_response,
        llm_metadata={"model": "gemini-2.5-flash", "operation": "world_generation"}
    )
    
    # Generate 2x characters based on number of players
    num_players = len(session.players)
    characters = await ai_dm.generate_characters(num_players * 2, world)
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
    
    await session_manager.update_session(session)
    
    # Update world in database
    await db.update_game(session_id, world_content=world.content)
    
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

    # Start background task to generate avatars for each character
    background_tasks.add_task(generate_character_avatars, session_id, characters)
    
    # Start background task to generate scene background
    background_tasks.add_task(generate_scene_background_task, session_id, world.content)
    
    return {"status": "world_generated", "num_characters": len(characters), "characters": characters}


@app.post("/api/sessions/{session_id}/select_character")
async def select_character(session_id: str, request: SelectCharacterRequest):
    """Player selects/changes their character (before host confirms)"""
    session = await session_manager.get_session(session_id)
    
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
    await session_manager.add_character_selection_event(
        session, request.player_id, request.character_id, character.name
    )
    
    # Update character in database
    await db.update_participant_character(session_id, request.user_handle, character.name)
    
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
    session = await session_manager.get_session(session_id)
    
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
    await session_manager.add_selections_locked_event(session)
    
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
    """Generate campaign using 3-stage narrative process and start first scene (host only)"""
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status != "ready":
        raise HTTPException(status_code=400, detail="Not all players are ready")
    
    selected_characters = [p.character for p in session.players if p.character]
    print(f"\n🎭 Starting 3-stage campaign generation")
    print(f"   World content length: {len(session.world.content) if session.world else 0}")
    print(f"   Number of characters: {len(selected_characters)}")
    
    # ========================================
    # STAGE 1: Generate Character Narrative Web (Interweaved PC Arcs)
    # ========================================
    print("\n📖 STAGE 1: Generating Character Narrative Web...")
    char_web, char_web_prompt, char_web_response = await ai_dm.generate_character_narrative_web(
        session.world, selected_characters
    )
    session.character_narrative_web = char_web
    
    session.add_event(
        event_type="character_narrative_web_generated",
        actor_id=session.host_id,
        data={"char_web_length": len(char_web)},
        llm_request=char_web_prompt[:10000],
        llm_response=char_web_response[:20000],
        llm_metadata={"model": "gemini-2.5-flash", "operation": "character_narrative_web"}
    )
    print(f"✅ Character Narrative Web generated ({len(char_web)} chars)")
    
    # ========================================
    # STAGE 2: Generate Campaign Narrative
    # ========================================
    print("\n📜 STAGE 2: Generating Campaign Narrative...")
    campaign, campaign_prompt, campaign_response = await ai_dm.generate_campaign(
        session.world, selected_characters
    )
    session.campaign = campaign  # Stored but not shown to players
    
    session.add_event(
        event_type="campaign_narrative_generated",
        actor_id=session.host_id,
        data={
            "campaign_length": len(campaign),
            "num_players": len(session.players),
            "characters": [{"name": c.name, "player": p.name} for p in session.players if p.character for c in [p.character]]
        },
        llm_request=campaign_prompt[:10000],
        llm_response=campaign_response[:20000],
        llm_metadata={"model": "gemini-2.5-flash", "operation": "campaign_narrative"}
    )
    print(f"✅ Campaign Narrative generated ({len(campaign)} chars)")
    
    # ========================================
    # STAGE 3: Generate Narrative Graph
    # ========================================
    print("\n🕸️  STAGE 3: Generating Campaign Narrative Graph...")
    narrative_graph, graph_prompt, graph_response = await ai_dm.generate_campaign_narrative_web(
        session.world, selected_characters, char_web, session.players
    )
    session.narrative_graph = narrative_graph
    session.current_narrative_event_id = narrative_graph.starting_event_id
    
    session.add_event(
        event_type="narrative_graph_generated",
        actor_id=session.host_id,
        data={
            "graph_title": narrative_graph.title,
            "num_events": len(narrative_graph.events),
            "num_edges": len(narrative_graph.edges),
            "starting_event": narrative_graph.starting_event_id
        },
        llm_request=graph_prompt[:10000],
        llm_response=graph_response[:20000],
        llm_metadata={"model": "gemini-2.5-flash-thinking-exp", "operation": "narrative_graph"}
    )
    print(f"✅ Narrative Graph generated:")
    print(f"   - Title: {narrative_graph.title}")
    print(f"   - Events: {len(narrative_graph.events)}")
    print(f"   - Edges: {len(narrative_graph.edges)}")
    print(f"   - Starting at: {narrative_graph.starting_event_id}")
    
    # ========================================
    # STAGE 4: Generate Character Intro Scenes
    # ========================================
    print("\n🎭 STAGE 4: Generating Character Introduction Scenes...")
    
    # Get intro events from graph
    intro_events = [e for e in narrative_graph.events if e.event_type == "character_intro"]
    print(f"   Found {len(intro_events)} intro events in graph")
    
    # Generate intro scene for each player
    for player in session.players:
        if not player.character:
            continue
            
        # Find this player's intro event
        intro_event = next(
            (e for e in intro_events if player.character.name in e.name),
            None
        )
        
        if not intro_event:
            print(f"⚠️  No intro event found for {player.character.name}")
            continue
        
        print(f"   Generating intro for {player.character.name}...")
        
        # Generate intro scene
        intro_scene, intro_prompt, intro_response = await ai_dm.generate_character_intro_scene(
            narrative_event=intro_event,
            character=player.character,
            world=session.world,
            character_narrative_web=char_web
        )
        
        session.scenes.append(intro_scene)
        player.current_event_id = intro_event.id
        
        # Track intro scene generation
        session.add_event(
            event_type="intro_scene_generated",
            actor_id=player.id,
            data={
                "character_name": player.character.name,
                "scene_id": intro_scene.scene_id,
                "event_id": intro_event.id
            },
            participating_players=[player.id],
            scene_type="intro_scene",
            llm_request=intro_prompt[:10000],
            llm_response=intro_response[:20000],
            llm_metadata={"model": "gemini-2.5-flash", "operation": "intro_scene"}
        )
        
        print(f"   ✅ Intro scene generated for {player.character.name}")
    
    # Set session to active (players will progress asynchronously from their intro events)
    session.status = "active"
    session.campaign_progress = 0
    
    # Update all players to active
    for player in session.players:
        player.status = PlayerStatus.ACTIVE
    
    # Save session state
    await session_manager.update_session(session)
    
    # Update database
    events_json = json.dumps([{
        "event_id": e.event_id,
        "timestamp": e.timestamp.isoformat(),
        "event_type": e.event_type,
        "actor_id": e.actor_id,
        "data": e.data,
        "participating_players": e.participating_players,
        "llm_request": e.llm_request,
        "llm_response": e.llm_response,
        "llm_metadata": e.llm_metadata
    } for e in session.events])
    
    await db.update_game(
        session_id,
        campaign_content=campaign,
        events_json=events_json,
        status="active"
    )
    
    # Send each player their intro scene (personal messages, not broadcast)
    for player in session.players:
        if not player.character or not player.current_event_id:
            continue
            
        # Find this player's intro scene
        intro_scene = next(
            (s for s in session.scenes if s.event_id == player.current_event_id),
            None
        )
        
        if intro_scene:
            await manager.send_personal_message(
                {
                    "type": "intro_scene",
                    "scene": {
                        "scene_id": intro_scene.scene_id,
                        "scene_number": intro_scene.scene_number,
                        "title": intro_scene.title,
                        "description": intro_scene.description,
                        "objective": {
                            "description": intro_scene.objective.description,
                            "completed": intro_scene.objective.completed
                        }
                    },
                    "character_name": player.character.name
                },
                session_id,
                player.id
            )
            print(f"   📤 Sent intro scene to {player.name}")
    
    print(f"\n✅ All intro scenes sent. Players will experience their character's past.")
    print(f"   Main campaign will begin after all players complete their intros.")
    
    return {"status": "character_intros_started", "num_intros": len(intro_events)}


@app.post("/api/sessions/{session_id}/player/{player_id}/progress")
async def progress_player(session_id: str, player_id: str):
    """Progress individual player through narrative (async gameplay with transitions)"""
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Find the player
    player = next((p for p in session.players if p.id == player_id), None)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    
    if not player.current_event_id:
        raise HTTPException(status_code=400, detail="Player has no current event")
    
    # Get current event
    current_event = next(
        (e for e in session.narrative_graph.events if e.id == player.current_event_id),
        None
    )
    
    if not current_event:
        raise HTTPException(status_code=404, detail="Current event not found in graph")
    
    # Get current scene for outcome reference
    current_scene = next(
        (s for s in session.scenes if s.event_id == player.current_event_id),
        None
    )
    
    if not current_scene:
        raise HTTPException(status_code=404, detail="Current scene not found")
    
    # Find next event via edges
    outgoing_edges = [e for e in session.narrative_graph.edges if e.from_event_id == current_event.id]
    
    if not outgoing_edges:
        # No more events - campaign complete for this player
        return {"status": "campaign_complete", "message": "You've reached the end of your character's journey"}
    
    # Select next edge (for now, take first - could be based on outcome later)
    next_edge = outgoing_edges[0]
    
    # Get next event
    next_event = next(
        (e for e in session.narrative_graph.events if e.id == next_edge.to_event_id),
        None
    )
    
    if not next_event:
        raise HTTPException(status_code=404, detail="Next event not found in graph")
    
    print(f"\n🎬 Player {player.name} progressing: {current_event.name} → {next_event.name}")
    
    # UNIVERSAL RULE: ALWAYS GENERATE TRANSITION FIRST
    print(f"   Generating transition scene...")
    transition_scene, trans_prompt, trans_response = await ai_dm.generate_transition_scene(
        edge=next_edge,
        from_event=current_event,
        to_event=next_event,
        world=session.world,
        players=session.players,
        previous_scene=current_scene
    )
    
    session.scenes.append(transition_scene)
    
    # Track transition
    session.add_event(
        event_type="transition_scene_generated",
        actor_id=player.id,
        data={
            "from_event": current_event.id,
            "to_event": next_event.id,
            "scene_id": transition_scene.scene_id
        },
        participating_players=[p.id for p in session.players],
        scene_type="transition_scene",
        llm_request=trans_prompt[:10000],
        llm_response=trans_response[:20000],
        llm_metadata={"model": "gemini-2.5-flash", "operation": "transition_scene"}
    )
    
    # CHECK SYNC POINT
    sync_required = len(next_event.participating_players) > 1
    
    print(f"   Next event requires {len(next_event.participating_players)} players")
    print(f"   Sync required: {sync_required}")
    
    if sync_required:
        # Check which players have reached this point
        ready_players = [
            p for p in session.players
            if next_event.id in p.event_progression or p.current_event_id == next_event.id
        ]
        
        all_required_ready = all(
            p_id in [p.id for p in ready_players]
            for p_id in next_event.participating_players
        )
        
        print(f"   Ready players: {len(ready_players)}/{len(next_event.participating_players)}")
        
        if not all_required_ready:
            # WAITING ROOM STATE
            waiting_for = [
                p.name for p in session.players
                if p.id in next_event.participating_players and p.id not in [rp.id for rp in ready_players]
            ]
            
            print(f"   ⏳ Waiting for: {', '.join(waiting_for)}")
            
            # Update player's progression
            player.event_progression.append(current_event.id)
            await session_manager.update_session(session)
            
            # Send waiting room message
            await manager.send_personal_message(
                {
                    "type": "waiting_room",
                    "waiting_for": waiting_for,
                    "transition_scene": {
                        "scene_id": transition_scene.scene_id,
                        "title": transition_scene.title,
                        "description": transition_scene.description
                    },
                    "next_event_name": next_event.name
                },
                session_id,
                player_id
            )
            
            return {"status": "waiting", "waiting_for": waiting_for}
        
        # ALL READY - Generate sync scene for all participating players
        print(f"   ✅ All players ready! Generating sync scene...")
        
        sync_players = [p for p in session.players if p.id in next_event.participating_players]
        
        sync_scene, sync_prompt, sync_response = await ai_dm.generate_scene_from_narrative_event(
            narrative_event=next_event,
            world=session.world,
            character_narrative_web=session.character_narrative_web,
            players=sync_players,
            scene_number=len(session.scenes) + 1,
            previous_scenes=session.scenes
        )
        
        session.scenes.append(sync_scene)
        session.current_scene = sync_scene
        
        # Update all participating players
        for p in sync_players:
            p.current_event_id = next_event.id
            p.event_progression.append(current_event.id)
        
        # Track scene generation
        session.add_event(
            event_type="sync_scene_generated",
            actor_id="system",
            data={
                "scene_id": sync_scene.scene_id,
                "event_id": next_event.id,
                "scene_title": sync_scene.title
            },
            participating_players=[p.id for p in sync_players],
            scene_type="main_event",
            llm_request=sync_prompt[:10000],
            llm_response=sync_response[:20000],
            llm_metadata={"model": "gemini-2.5-flash", "operation": "sync_scene"}
        )
        
        await session_manager.update_session(session)
        
        # Broadcast to all participating players
        await manager.broadcast_to_session(
            {
                "type": "sync_scene_start",
                "scene": {
                    "scene_id": sync_scene.scene_id,
                    "scene_number": sync_scene.scene_number,
                    "title": sync_scene.title,
                    "description": sync_scene.description,
                    "objective": {
                        "description": sync_scene.objective.description,
                        "completed": sync_scene.objective.completed
                    }
                },
                "event_name": next_event.name
            },
            session_id
        )
        
        print(f"   ✅ Sync scene started for all players")
        
        return {"status": "sync_scene_started", "scene_id": sync_scene.scene_id}
    
    else:
        # ASYNC OK - Generate scene for this player only
        print(f"   ✅ Async event - generating scene for {player.name} only")
        
        async_scene, async_prompt, async_response = await ai_dm.generate_scene_from_narrative_event(
            narrative_event=next_event,
            world=session.world,
            character_narrative_web=session.character_narrative_web,
            players=[player],
            scene_number=len(session.scenes) + 1,
            previous_scenes=session.scenes
        )
        
        session.scenes.append(async_scene)
        
        # Update this player only
        player.current_event_id = next_event.id
        player.event_progression.append(current_event.id)
        
        # Track scene generation
        session.add_event(
            event_type="async_scene_generated",
            actor_id=player.id,
            data={
                "scene_id": async_scene.scene_id,
                "event_id": next_event.id,
                "scene_title": async_scene.title,
                "player_name": player.name
            },
            participating_players=[player.id],
            scene_type="main_event",
            llm_request=async_prompt[:10000],
            llm_response=async_response[:20000],
            llm_metadata={"model": "gemini-2.5-flash", "operation": "async_scene"}
        )
        
        await session_manager.update_session(session)
        
        # Send to this player only
        await manager.send_personal_message(
            {
                "type": "async_scene",
                "scene": {
                    "scene_id": async_scene.scene_id,
                    "scene_number": async_scene.scene_number,
                    "title": async_scene.title,
                    "description": async_scene.description,
                    "objective": {
                        "description": async_scene.objective.description,
                        "completed": async_scene.objective.completed
                    }
                },
                "event_name": next_event.name
            },
            session_id,
            player_id
        )
        
        print(f"   ✅ Async scene sent to {player.name}")
        
        return {"status": "async_scene_started", "scene_id": async_scene.scene_id}


@app.post("/api/sessions/{session_id}/action")
async def take_action(session_id: str, request: PlayerActionRequest):
    """Player takes an action in the current scene"""
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status != "active":
        raise HTTPException(status_code=400, detail="Game not active")
    
    if not session.current_scene:
        raise HTTPException(status_code=400, detail="No active scene")
    
    # Get player
    player = session.get_player(request.player_id)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    
    # Check if it's player's turn
    if session.current_scene.current_turn_player != request.player_id:
        raise HTTPException(status_code=400, detail="Not your turn")
    
    # Create action object
    from models.game import PlayerAction
    action = PlayerAction(
        action_id=str(uuid.uuid4()),
        player_id=request.player_id,
        player_name=player.name,
        action_text=request.action_text
    )
    
    # Process action with AI DM
    narration, stat_changes, prompt_used, dm_response = await ai_dm.process_player_action(
        action=action,
        scene=session.current_scene,
        player=player,
        world=session.world,
        campaign=session.campaign,
        all_players=session.players
    )
    
    # Update action with response
    action.dm_response = narration
    action.stat_changes = stat_changes
    
    # Add action to scene
    session.current_scene.actions.append(action)
    
    # Track event
    session.add_event(
        event_type="player_action",
        actor_id=request.player_id,
        data={
            "action_text": request.action_text,
            "scene_id": session.current_scene.scene_id,
            "stat_changes": stat_changes
        },
        llm_request=prompt_used[:10000],
        llm_response=dm_response[:20000],
        llm_metadata={"model": "gemini-2.5-flash", "operation": "action_processing"}
    )
    
    # Advance turn to next player
    participating = session.current_scene.participating_players
    current_idx = participating.index(request.player_id)
    next_idx = (current_idx + 1) % len(participating)
    session.current_scene.current_turn_player = participating[next_idx]
    
    # Check if scene is complete
    scene_complete = session.current_scene.objective.completed
    
    await session_manager.update_session(session)
    
    # Broadcast action result to all players
    await manager.broadcast_to_session(
        {
            "type": "action_result",
            "action": {
                "action_id": action.action_id,
                "player_id": action.player_id,
                "player_name": action.player_name,
                "action_text": action.action_text,
                "narration": narration,
                "stat_changes": stat_changes
            },
            "next_turn_player": session.current_scene.current_turn_player,
            "scene_complete": scene_complete,
            "updated_player_stats": {
                "player_id": player.id,
                "health": player.stats.health,
                "max_health": player.stats.max_health,
                "level": player.stats.level,
                "experience": player.stats.experience,
                "inventory": player.stats.inventory,
                "status_effects": player.stats.status_effects
            }
        },
        session_id
    )
    
    return {
        "narration": narration,
        "stat_changes": stat_changes,
        "scene_complete": scene_complete
    }


@app.post("/api/sessions/{session_id}/next_scene")
async def next_scene(session_id: str):
    """Generate the next scene using narrative graph (host only, after current scene completes)"""
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if not session.current_scene:
        raise HTTPException(status_code=400, detail="No current scene")
    
    if not session.current_scene.objective.completed:
        raise HTTPException(status_code=400, detail="Current scene not completed yet")
    
    if not session.narrative_graph:
        raise HTTPException(status_code=400, detail="No narrative graph available")
    
    # Mark current scene as completed
    session.current_scene.status = "completed"
    session.current_scene.completed_at = datetime.now()
    
    # Find next narrative event based on current event and outcome
    current_event_id = session.current_narrative_event_id
    
    # Find outgoing edges from current event
    outgoing_edges = [e for e in session.narrative_graph.edges if e.from_event_id == current_event_id]
    
    if not outgoing_edges:
        # Campaign complete!
        session.status = "completed"
        await session_manager.update_session(session)
        await manager.broadcast_to_session(
            {
                "type": "campaign_completed",
                "message": "The campaign has reached its conclusion!"
            },
            session_id
        )
        return {"status": "campaign_completed"}
    
    # Choose next event (for now, take first success edge, later we can make this smarter)
    # TODO: Add logic to choose edge based on player choices/outcome
    next_edge = outgoing_edges[0]
    next_event_id = next_edge.to_event_id
    next_event = next((e for e in session.narrative_graph.events if e.id == next_event_id), None)
    
    if not next_event:
        raise HTTPException(status_code=500, detail="Next narrative event not found in graph")
    
    print(f"\n🎬 Transitioning to next narrative event:")
    print(f"   From: {current_event_id}")
    print(f"   To: {next_event.id} - {next_event.name}")
    print(f"   Condition: {next_edge.condition}")
    
    # Update current narrative event
    session.current_narrative_event_id = next_event_id
    
    # Calculate progress
    scene_count = len(session.scenes)
    total_events = len(session.narrative_graph.events)
    session.campaign_progress = min(100, int((scene_count / total_events) * 100))
    
    # Generate scene from narrative event
    scene, scene_prompt, scene_response = await ai_dm.generate_scene_from_narrative_event(
        narrative_event=next_event,
        world=session.world,
        character_narrative_web=session.character_narrative_web,
        players=session.players,
        scene_number=scene_count + 1,
        previous_scenes=session.scenes
    )
    
    session.current_scene = scene
    session.scenes.append(scene)
    
    # Track event
    session.add_event(
        event_type="scene_generated",
        actor_id="system",
        data={
            "scene_number": scene.scene_number,
            "scene_title": scene.title,
            "narrative_event_id": next_event.id,
            "narrative_event_name": next_event.name,
            "transition_condition": next_edge.condition,
            "campaign_progress": session.campaign_progress
        },
        llm_request=scene_prompt[:10000],
        llm_response=scene_response[:20000],
        llm_metadata={"model": "gemini-2.5-flash", "operation": "scene_from_narrative_event"}
    )
    print(f"✅ Scene {scene_count + 1} generated: {scene.title}")
    
    await session_manager.update_session(session)
    
    # Broadcast new scene
    await manager.broadcast_to_session(
        {
            "type": "scene_started",
            "scene": {
                "scene_id": scene.scene_id,
                "scene_number": scene.scene_number,
                "title": scene.title,
                "description": scene.description,
                "objective": {
                    "description": scene.objective.description,
                    "completed": scene.objective.completed
                },
                "current_turn_player": scene.current_turn_player,
                "actions": []
            },
            "campaign_progress": session.campaign_progress
        },
        session_id
    )
    
    return {"scene_id": scene.scene_id}


@app.get("/api/sessions/{session_id}/scene")
async def get_current_scene(session_id: str):
    """Get the current active scene"""
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if not session.current_scene:
        return {"scene": None}
    
    scene = session.current_scene
    return {
        "scene": {
            "scene_id": scene.scene_id,
            "scene_number": scene.scene_number,
            "title": scene.title,
            "description": scene.description,
            "objective": {
                "description": scene.objective.description,
                "completed": scene.objective.completed
            },
            "current_turn_player": scene.current_turn_player,
            "actions": [{
                "action_id": a.action_id,
                "player_id": a.player_id,
                "player_name": a.player_name,
                "action_text": a.action_text,
                "narration": a.dm_response,
                "stat_changes": a.stat_changes
            } for a in scene.actions]
        }
    }


@app.get("/api/sessions/{session_id}/debug")
async def get_debug_info(session_id: str):
    """Get complete game state and event log for debugging"""
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Serialize complete game state
    debug_info = {
        "session_id": session.id,
        "host_id": session.host_id,
        "status": session.status,
        "created_at": session.created_at.isoformat(),
        "last_updated": session.last_updated.isoformat(),
        "campaign_progress": session.campaign_progress,
        
        # Players
        "players": [{
            "id": p.id,
            "name": p.name,
            "status": p.status,
            "joined_at": p.joined_at.isoformat(),
            "character": {
                "id": p.character.id,
                "name": p.character.name,
                "description": p.character.description,
                "backstory": p.character.backstory,
                "attributes": p.character.attributes
            } if p.character else None,
            "stats": {
                "health": p.stats.health,
                "max_health": p.stats.max_health,
                "level": p.stats.level,
                "experience": p.stats.experience,
                "inventory": p.stats.inventory,
                "status_effects": p.stats.status_effects
            }
        } for p in session.players],
        
        # World
        "world": {
            "content": session.world.content,
            "content_length": len(session.world.content)
        } if session.world else None,
        
        # Characters
        "available_characters": [{
            "id": c.id,
            "name": c.name,
            "description": c.description,
            "backstory": c.backstory,
            "attributes": c.attributes
        } for c in session.available_characters],
        
        # Narrative System
        "character_narrative_web": session.character_narrative_web,
        "character_narrative_web_length": len(session.character_narrative_web) if session.character_narrative_web else 0,
        
        "campaign": session.campaign,
        "campaign_length": len(session.campaign) if session.campaign else 0,
        
        "narrative_graph": {
            "title": session.narrative_graph.title,
            "description": session.narrative_graph.description,
            "main_themes": session.narrative_graph.main_themes,
            "starting_event_id": session.narrative_graph.starting_event_id,
            "current_event_id": session.current_narrative_event_id,
            "events": [{
                "id": e.id,
                "type": e.type,
                "name": e.name,
                "narrative_purpose": e.narrative_purpose,
                "world_context": e.world_context,
                "pc_relevance": e.pc_relevance,
                "scene_setup": e.scene_setup,
                "key_conflict": e.key_conflict,
                "possible_approaches": e.possible_approaches,
                "success_outcomes": e.success_outcomes,
                "failure_outcomes": e.failure_outcomes
            } for e in session.narrative_graph.events],
            "edges": [{
                "from_event_id": e.from_event_id,
                "to_event_id": e.to_event_id,
                "condition": e.condition,
                "description": e.description
            } for e in session.narrative_graph.edges]
        } if session.narrative_graph else None,
        
        # Scenes
        "scenes": [{
            "scene_id": s.scene_id,
            "scene_number": s.scene_number,
            "title": s.title,
            "description": s.description,
            "objective": {
                "description": s.objective.description,
                "success_conditions": s.objective.success_conditions,
                "completed": s.objective.completed
            },
            "status": s.status,
            "participating_players": s.participating_players,
            "current_turn_player": s.current_turn_player,
            "created_at": s.created_at.isoformat(),
            "completed_at": s.completed_at.isoformat() if s.completed_at else None,
            "outcome_summary": s.outcome_summary,
            "actions": [{
                "action_id": a.action_id,
                "player_id": a.player_id,
                "player_name": a.player_name,
                "action_text": a.action_text,
                "dm_response": a.dm_response,
                "stat_changes": a.stat_changes,
                "timestamp": a.timestamp.isoformat()
            } for a in s.actions]
        } for s in session.scenes],
        
        "current_scene": {
            "scene_id": session.current_scene.scene_id,
            "scene_number": session.current_scene.scene_number,
            "title": session.current_scene.title
        } if session.current_scene else None,
        
        # Complete Event Log
        "events": [{
            "event_id": e.event_id,
            "timestamp": e.timestamp.isoformat(),
            "event_type": e.event_type,
            "actor_id": e.actor_id,
            "data": e.data,
            "llm_request": e.llm_request,
            "llm_response": e.llm_response,
            "llm_metadata": e.llm_metadata
        } for e in session.events]
    }
    
    return debug_info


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
    session = await session_manager.get_session(session_id)
    
    if not session:
        await websocket.close(code=4004, reason="Session not found")
        return
    
    player = session.get_player(player_id)
    if not player:
        await websocket.close(code=4004, reason="Player not found")
        return
    
    # Check if this is a reconnection
    is_reconnection = session_id in manager.active_connections and player_id in manager.active_connections[session_id]
    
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
        
        print(f"WebSocket {'reconnected' if is_reconnection else 'connected'}: session={session_id}, player={player_id}")
        
        # Notify other players about the reconnection
        if is_reconnection:
            await manager.broadcast_to_session(
                {
                    "type": "player_reconnected",
                    "player_id": player_id,
                    "player_name": player.name,
                    "message": f"{player.name} reconnected"
                },
                session_id
            )
        
        # Keep connection alive and handle messages
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle ping messages
            if message.get("type") == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
            
    except WebSocketDisconnect:
        print(f"WebSocket disconnected: session={session_id}, player={player_id}")
        await manager.disconnect(session_id, player_id)
        
        # Remove player from session if still in waiting phase
        session = await session_manager.get_session(session_id)
        if session and session.status == "waiting":
            session.players = [p for p in session.players if p.id != player_id]
            await session_manager.update_session(session)
        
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
        await manager.disconnect(session_id, player_id)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)