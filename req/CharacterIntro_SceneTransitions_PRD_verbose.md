# Overview

## Current State

* Player Characters do not have any proper introduction scene (showing an event that shaped their character or a day in their life), making it very hard for players to understand their motivations and embody them.
* All Player Characters have to play their turn regardless of whether they are in the scene or not.
* Between two events, there are no transitions, making it hard for players to understand the flow of the story.

## Future State

* Each Player Character will have a proper introduction scene. They won’t be able to take actions in this scene, though.
* If a player is not in a scene, they will not be able to take actions or see the scene. They will continue progressing through their character’s story asynchronously. If the next event requires other Player Characters to be present but they haven’t reached it yet, the player will be asked to wait for the others to catch up.
* Between two events, there will be a transition scene (which is also an event). This scene will connect the narratives of the two events and create breathing space for players to interact, bond, and roleplay their characters.


# Technical Guidelines

## Core Principles

* **Universal Transition Rule:** EVERY edge traversal in the narrative graph generates a transition scene
  * This includes: Intro Event → Main Event, Main Event → Main Event
  * Obviously, this does not include: Intro Event → Transition Event, Transition Event → Main Event
  * Ensures consistent narrative flow throughout the entire game
  
* **Character Introduction events** are added as event nodes to the narrative graph AFTER generation
  
* **WAITING ROOM state** when all required players have not yet reached a sync point event (check participating_players in NarrativeEvent)

* **Data model changes** needed:
  * `Scene.event_id` links to narrative event
  * `NarrativeEvent.participating_players` determines which players required (sync detection)
  * `GameEvent.participating_players` logs which players participated
  * `GameEvent.event_type` distinguishes intro/transition/main_event

## Graph Structure

* All initial graph events are `main_event`s
* Introduction events created **after** graph generation (one per character)
* Intro events connect to starting event via edges
* Transition scenes and transition events are generated **dynamically** when traversing any edge

## Scene Generation Prompts

* **Character Introduction** events (one per character):
  * **Inputs:** Character Narrative Web, World Description, Character attributes
  * **Output:** Cinematic flashback showing defining moment
  
* **Transition** events (one per edge):
  * **Inputs:** Previous Scene, Event Before, Event After, Edge Description, Character Narrative Web, World Description
  * **Output:** Roleplay moment connecting two events


# Technical Implementation Guide

## 1. Data Model Summary

### Scene Model Changes
```python
class Scene(BaseModel):
    event_id: str  # NEW: Links to NarrativeEvent.id
    # participating_players REMOVED - now in GameEvent
```

### Player Model Changes
```python
class Player(BaseModel):
    # ... existing fields ...
    current_event_id: Optional[str] = None  # NEW: Current event in narrative graph
    event_progression: List[str] = []  # NEW: list of event IDs completed (intro, transition, main_event)
```

### NarrativeEvent Model Changes (Narrative Graph)
```python
class NarrativeEvent(BaseModel):
    # ... existing fields ...
    participating_players: List[str]  # NEW: Player IDs required for this event (REQUIRED, never empty)
    # Single player = async OK (that player can do solo)
    # Multiple players = sync required (all must be present)
```

### GameEvent Model Changes (Event Log)
```python
class GameEvent(BaseModel):
    participating_players: List[str] = []  # NEW: Moved from Scene
    event_type: Literal["intro_scene", "transition_scene", "main_event"] = "main_event"  # NEW
```

**⚠️ Fix Required:** GameEvent has duplicate `event_type` field (line 113 string, line 117 Literal). Remove line 113, keep the Literal. (change prompt as well)

---

## 2. Narrative Graph Generation

### Modify Campaign Narrative Web Generation

**After** generating the main narrative graph:

**STEP 1: Add Character Intro Events**
- Create one intro event per character
- Event type: `"character_intro"`
- Event ID format: `INTRO_{character_id}`
- Purpose: Show defining moment from character's past
- Set `participating_players: [player_id]` (only that player)
- These events have no failure outcomes (purely observational)

**STEP 2: Connect Intros to Starting Event**
- Create edges from each intro event → starting event
- Edge description should describe "character joins the adventure"
- This enables transition generation from intro to first main event

**STEP 3: Add to Graph**
- Prepend intro events to narrative_graph.events
- Prepend intro edges to narrative_graph.edges

**Note on Main Events:**
- When generating campaign narrative graph, AI MUST populate `participating_players` for each main event
- Single player ID = that player can experience solo (async OK)
- Multiple player IDs = all must be present (sync required)
- Milestone/climax events should list all players
- Field is REQUIRED, never empty

---

## 3. Scene Generation Methods

### A. Character Intro Scene Generation

**Method:** `generate_character_intro_scene()`

**Inputs:**
- Narrative event (the intro event from graph)
- Character data (name, backstory, attributes)
- World context
- Character narrative web

**Output:**
- Scene object with event_id linked to intro event
- Scene number: 0 (intros are always first)
- No turns (observation only)

**Prompt Requirements:**
- Focus on ONE defining moment from character's past
- 2-3 vivid paragraphs, past tense
- Show character through their actions
- End with reflection on significance
- Output: title, description, character_insight

### B. Transition Scene Generation

**Method:** `generate_transition_scene()`

**Inputs:**
- Narrative edge (connecting two events)
- From event (previous event)
- To event (next event)
- World context
- Players involved
- Previous scene (for outcome reference)

**Output:**
- Scene object with synthetic event_id: `TRANS_{from_id}_TO_{to_id}`
- Scene linked to transition event in GameEvent
- Objective: roleplay prompt

**Prompt Requirements:**
- Acknowledge what just happened (previous event outcome)
- Reference edge.description for narrative context
- Create calm, roleplay-friendly moment
- 1-2 paragraphs, present tense
- Open-ended prompt for interaction
- Output: title, description, prompt

**Special Handling:**
- If from_event.type == "character_intro": Show character transitioning from past to present
- Otherwise: Show party moving between story beats

---

## 4. Game Flow Logic

### A. Start Game with Intros

**Endpoint:** `POST /api/sessions/{session_id}/start-game`

**Logic:**
1. Get all intro events from narrative graph (filter by type == "character_intro")
2. For each player:
   - Find their intro event (match character name)
   - Generate intro scene using `generate_character_intro_scene()`
   - Set player.current_event_id = intro_event.id
   - Create GameEvent with event_type="intro_scene", participating_players=[player_id]
3. Set session.status = "character_intros"
4. Send each player their intro scene via WebSocket (personal message)

**Note:** When player completes intro, they'll progress through edge to first main event with transition generated.

### B. Player Progression (Async + Transitions)

**Endpoint:** `POST /api/sessions/{session_id}/player/{player_id}/progress`

**Core Logic:**

**Step 1: Get Current State**
- Use player.current_event_id to find current event in graph
- Get current scene for outcome reference

**Step 2: Find Next Event**
- Find edges from current event
- Select appropriate edge (based on outcome or choice)
- Get next event from edge

**Step 3: ALWAYS Generate Transition First (Universal Rule)**
- Generate transition scene using edge description
- Create GameEvent with event_type="transition_scene"
- Add participating_players based on who's involved

**Step 4: Check Sync Point**
- Determine if next_event requires sync by checking `next_event.participating_players`
- If `len(participating_players) == 1`: async OK (single player event)
- If `len(participating_players) > 1`: sync required (all must be present)
- Check if current player is in the participating_players list

**Step 5A: If Sync Required**
- Check which players have reached this point (compare event_progression)
- If not all ready:
  - Send waiting room message to this player
  - Return status "waiting"
- If all ready:
  - Generate main event scene for all players
  - Update all players' current_event_id and current_scene_id
  - Broadcast sync scene start

**Step 5B: If Async OK**
- Generate scene for this player only
- Update player.current_event_id and player.current_scene_id
- Add event_id to player.event_progression list
- Send personal scene update message

---

## 5. Implementation Checklist

**Data Models:**
- [x] Add event_id to Scene
- [x] Move participating_players to GameEvent  
- [x] Fix duplicate event_type in GameEvent (remove string type, keep Literal)
- [x] Add current_event_id to Player
- [x] Add event_progression to Player (renamed from scene_progression)
- [x] Add participating_players to NarrativeEvent (in narrative graph)

**Narrative Graph:**
- [ ] Modify generate_campaign_narrative_web to add intro events after generation
- [ ] Add edges connecting intro events to starting event
- [ ] Update campaign narrative web prompt to populate participating_players for events

**Scene Generation:**
- [ ] Create generate_character_intro_scene method in ai_dm.py
- [ ] Create generate_transition_scene method in ai_dm.py

**Endpoints:**
- [ ] Modify start-game endpoint to generate intro scenes
- [ ] Create/modify progress_player endpoint for async progression with transitions

**Frontend:**
- [ ] IntroSceneView component (full-screen flashback)
- [ ] TransitionSceneView component (roleplay moment)
- [ ] WaitingRoomView component (show who we're waiting for)

---

## 6. Key Architecture Points

1. **Intro events:** Added to narrative graph AFTER generation, one per character with single participating_player
2. **Transition scenes:** Generated DYNAMICALLY for EVERY edge traversal (universal rule)
3. **Universal transitions:** Every movement from one event to another creates a transition scene
4. **Event IDs:** Scene.event_id links to NarrativeEvent.id (or synthetic for transitions)
5. **Participation tracking:** 
   - NarrativeEvent.participating_players = which players REQUIRED for event (determines sync, REQUIRED field, never empty)
   - GameEvent.participating_players = which players ACTUALLY participated (logging)
6. **Sync detection:** Based on NarrativeEvent.participating_players (single player = async OK, multiple = sync required)
7. **Async flow:** Each player progresses independently until sync point (event with len(participating_players) > 1)

---

## 7. Universal Transition Rule

**Core Principle:** Every edge traversal in the narrative graph generates a transition scene.

**Applies to:**
- ✅ Intro Event → First Main Event (character joining adventure)
- ✅ Main Event → Main Event (standard progression)

**Does NOT apply to:**
- ❌ Intro Event → Transition Event (transition IS the traversal)
- ❌ Transition Event → Main Event (already in transition)

**Benefits:**
- Consistent narrative flow throughout
- Natural pacing between all events
- Always provides roleplay opportunities
- Edge descriptions drive all transitions

**Example Flow:**
```
Player completes Intro Event ("Aria: The Broken Oath")
    ↓
Find edge: INTRO_abc123 → EVT_001 (starting event)
    ↓
Generate Transition Event & Scene
    Edge description: "Character joins the adventure"
    Transition: "Aria arrives at the tavern..."
    ↓
Generate Main Event Scene
    Event: "The Mysterious Summons" (first main event)
    ↓
Player enters main event
```

**Key Points:**
- Transition events are generated dynamically, not stored in graph
- Edge.description provides context for transition content
- Player sees: Event → Transition → Next Event pattern throughout game