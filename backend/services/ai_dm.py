import os
import json
import uuid
from typing import Dict, List, Tuple, Any
from datetime import datetime
from google import genai
from google.genai.types import GenerateContentConfig
from models import GameTurn,Character, World, Prompt, PromptType, Scene, SceneObjective, Player, PlayerAction, NarrativeGraph, NarrativeEvent, NarrativeEdge
from dotenv import load_dotenv

load_dotenv()

class AIDungeonMaster:
    """AI Dungeon Master powered by Gemini on Vertex AI"""
    
    def __init__(self):
        project = os.getenv("GOOGLE_CLOUD_PROJECT")
        location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
        
        if not project:
            raise ValueError("GOOGLE_CLOUD_PROJECT not found in environment variables")
        
        # Initialize Vertex AI client
        self.client = genai.Client(
            vertexai=True,
            project=project,
            location=location
        )
        self.model_name = "gemini-2.5-flash"
        
        # Load instruction prompts
        self.world_instruction = self._load_instruction("generate_world.md")
        self.character_narrative_web_instruction = self._load_instruction("generate_character_narrative_web.md")
        self.campaign_narrative_web_instruction = self._load_instruction("generate_campaign_narrative_web.md")
        self.campaign_instruction = self._load_instruction("campaign.md")
        
        self.system_prompt = """You are a Game Master for a multiplayer RPG. Your role is to:
1. Create engaging narratives based on the world setting
2. Generate immersive story content that respects the world lore
3. Integrate character backstories meaningfully into the narrative

Keep descriptions vivid and concise. Make the world feel alive and mysterious.
"""
    
    def _load_instruction(self, filename: str) -> str:
        """Load instruction file content"""
        instruction_path = os.path.join(os.path.dirname(__file__), "..", "instruction", filename)
        try:
            with open(instruction_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            print(f"Warning: Instruction file {filename} not found")
            return ""
    
    async def start_game(self) -> GameTurn:
        """Generate the initial game introduction"""
        prompt = f"""{self.system_prompt}

Generate the opening scene for a new D&D adventure. Set the scene, introduce the setting, 
and give players their first choice. Return ONLY valid JSON."""
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            return self._parse_response(response.text, turn_number=1)
        except Exception as e:
            print(f"Error starting game: {e}")
            return self._get_fallback_start()
    
    async def process_turn(
        self, 
        game_history: List[GameTurn], 
        player_responses: Dict[str, str]
    ) -> GameTurn:
        """Process player responses and generate next turn"""
        
        # Build context from game history
        context = self._build_context(game_history, player_responses)
        
        prompt = f"""{self.system_prompt}

Game context:
{context}

Based on the players' responses, continue the story. Generate the next scene and prompt.
Return ONLY valid JSON."""
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            turn_number = len(game_history) + 1
            return self._parse_response(response.text, turn_number)
        except Exception as e:
            print(f"Error processing turn: {e}")
            return self._get_fallback_turn(len(game_history) + 1)
    
    def _parse_response(self, response_text: str, turn_number: int) -> GameTurn:
        """Parse AI response into GameTurn object"""
        # Clean response text
        text = response_text.strip()
        
        # Remove markdown code blocks if present
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        
        try:
            data = json.loads(text)
            
            prompt_data = data["prompt"]
            prompt = Prompt(
                type=PromptType(prompt_data["type"]),
                question=prompt_data["question"],
                options=prompt_data.get("options")
            )
            
            return GameTurn(
                turn_number=turn_number,
                narration=data["narration"],
                prompt=prompt
            )
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Error parsing AI response: {e}")
            print(f"Response text: {text}")
            return self._get_fallback_turn(turn_number)
    
    def _build_context(
        self, 
        game_history: List[GameTurn], 
        player_responses: Dict[str, str]
    ) -> str:
        """Build context string from game history"""
        context_parts = []
        
        # Include recent history (last 3 turns)
        recent_history = game_history[-3:] if len(game_history) > 3 else game_history
        
        for turn in recent_history:
            context_parts.append(f"Turn {turn.turn_number}:")
            context_parts.append(f"Narration: {turn.narration}")
            context_parts.append(f"Prompt: {turn.prompt.question}")
            
            if turn.player_responses:
                context_parts.append("Player responses:")
                for player_id, response in turn.player_responses.items():
                    context_parts.append(f"  - {response}")
        
        # Add current responses
        if player_responses:
            context_parts.append("\nCurrent player responses:")
            for player_id, response in player_responses.items():
                context_parts.append(f"  - {response}")
        
        return "\n".join(context_parts)
    
    def _get_fallback_start(self) -> GameTurn:
        """Fallback starting turn if AI fails"""
        return GameTurn(
            turn_number=1,
            narration="You find yourselves in a dimly lit tavern called The Prancing Pony. "
                     "The air is thick with pipe smoke and the sound of laughter. "
                     "A hooded figure in the corner gestures for you to come closer.",
            prompt=Prompt(
                type=PromptType.MCQ,
                question="What do you do?",
                options=[
                    "Approach the hooded figure",
                    "Order a drink at the bar",
                    "Look for another exit",
                    "Sit and observe"
                ]
            )
        )
    
    def _get_fallback_turn(self, turn_number: int) -> GameTurn:
        """Fallback turn if AI fails"""
        return GameTurn(
            turn_number=turn_number,
            narration="The story continues as you venture deeper into the unknown...",
            prompt=Prompt(
                question="What do you do next?",
                max_length=200
            )
        )
    
    async def generate_world(self, user_input: str) -> tuple[World, str, str]:
        """Generate a world based on user input
        
        Returns:
            tuple: (World, prompt_used, response_text)
        """
        
        prompt = f"""{self.world_instruction}

User input for world customization:
{user_input}

Generate a complete world document following the instruction format above.
"""
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            world_content = response.text
            return World(content=world_content), prompt, world_content
        except Exception as e:
            print(f"Error generating world: {e}")
            fallback = "A mysterious world awaits to be explored..."
            return World(content=fallback), prompt, fallback
    
    async def generate_characters(self, num_players: int, world: World) -> List[Character]:
        """Generate characters based on the number of players and the world"""
        prompt = f"""Based on the following world:

{world.content}...

Generate {num_players} unique and diverse characters suitable for this world. Each character should have:
- A unique name
- A compelling description (2-3 sentences)
- Key attributes (skills, abilities, etc.)
- A brief backstory (1-2 sentences)

Return ONLY valid JSON in this exact format:
{{
    "characters": [
        {{
            "name": "Character Name",
            "description": "Character description",
            "attributes": {{
                "class": "Warrior/Mage/Rogue/etc",
                "specialty": "What they excel at",
                "weakness": "Their weakness"
            }},
            "backstory": "Brief backstory"
        }}
    ]
}}
"""
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            data = self._parse_json_response(response.text)
            
            characters = []
            for char_data in data.get("characters", []):
                character = Character(
                    id=str(uuid.uuid4()),
                    name=char_data["name"],
                    description=char_data["description"],
                    attributes=char_data.get("attributes", {}),
                    backstory=char_data.get("backstory", "")
                )
                characters.append(character)
            
            return characters
        except Exception as e:
            print(f"Error generating characters: {e}")
            # Fallback characters
            return self._get_fallback_characters(num_players)
    
    async def generate_character_narrative_web(self, world: World, characters: List[Character]) -> tuple[str, str, str]:
        """Generate character narrative web based on world and selected characters
        
        Returns:
            tuple: (narrative_web_text, prompt_used, response_text)
        """
        
        # Build character information
        char_info = "\n".join([
            f"- {c.name}: {c.description} (Backstory: {c.backstory})"
            for c in characters
        ])
        
        prompt = f"""{self.character_narrative_web_instruction}

=== WORLD DOCUMENT ===
{world.content}

=== CHARACTER INFORMATION ===
{char_info}

Based on the world and characters above, generate a character narrative web following the instruction format.
"""
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            narrative_web_text = response.text
            return narrative_web_text, prompt, narrative_web_text
        except Exception as e:
            print(f"Error generating character narrative web: {e}")
            fallback = "Character narrative web placeholder..."
            return fallback, prompt, fallback
    
    async def generate_campaign_narrative_web(self, world: World, characters: List[Character], character_narrative_web: str, players: List[Player]) -> tuple[NarrativeGraph, str, str]:
        """Generate campaign narrative web using thinking model for consistency
        
        Args:
            world: Generated world
            characters: List of selected characters
            character_narrative_web: Character narrative web
            players: List of players (for creating intro events)
        
        Returns:
            tuple: (NarrativeGraph, prompt_used, response_text)
        """
        
        # Build character information
        char_info = "\n".join([
            f"- {c.name}: {c.description} (Backstory: {c.backstory})"
            for c in characters
        ])
        
        # Generate schema documentation from Pydantic models
        schema_doc = f"""
### 📋 REQUIRED OUTPUT SCHEMA

You MUST output a valid JSON object matching this exact schema:

**NarrativeGraph:**
{json.dumps(NarrativeGraph.model_json_schema(), indent=2)}

**NarrativeEvent:**
{json.dumps(NarrativeEvent.model_json_schema(), indent=2)}

**NarrativeEdge:**
{json.dumps(NarrativeEdge.model_json_schema(), indent=2)}

---
"""
        
        prompt = f"""{schema_doc}

{self.campaign_narrative_web_instruction}

=== WORLD DOCUMENT ===
{world.content}

=== CHARACTER INFORMATION ===
{char_info}

=== CHARACTER NARRATIVE WEB ===
{character_narrative_web}

Based on the world, characters, and character narrative web above, generate a complete campaign narrative graph.
Think carefully about maintaining consistency across the narrative graph.
Consider how each event connects to character arcs and world lore.

Output ONLY valid JSON matching the NarrativeGraph schema above.
"""
        
        try:
            # Use thinking model with strict JSON generation config
            config = GenerateContentConfig(
                temperature=0.7,
                response_mime_type="application/json"
            )
            response = await self.client.aio.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=config
            )
            response_text = response.text
            
            # Parse and validate response
            narrative_graph = self._parse_and_validate_narrative_graph(response_text)
            
            # Add character intro events
            narrative_graph = self._add_intro_events_to_graph(narrative_graph, players)
            
            return narrative_graph, prompt, response_text
            
        except Exception as e:
            print(f"Error generating campaign narrative web: {e}")
            # Fallback to regular model if thinking model fails
            try:
                response = await self.client.aio.models.generate_content(
                    model=self.model_name,
                    contents=prompt
                )
                response_text = response.text
                narrative_graph = self._parse_and_validate_narrative_graph(response_text)
                
                # Add character intro events
                narrative_graph = self._add_intro_events_to_graph(narrative_graph, players)
                
                return narrative_graph, prompt, response_text
            except Exception as e2:
                print(f"Error with fallback model: {e2}")
                # Return minimal valid graph
                fallback_graph = NarrativeGraph(
                    title="Campaign Beginning",
                    description="The adventure begins as the heroes gather...",
                    main_themes=["adventure", "mystery"],
                    starting_event_id="EV1",
                    events=[
                        NarrativeEvent(
                            type="event",
                            id="EV1",
                            name="The Journey Begins",
                            success_outcomes=["Heroes unite and set forth"],
                            failure_outcomes=["Scattered and uncertain"],
                            narrative_purpose="Introduce the party",
                            world_context="The world awaits exploration",
                            pc_relevance="All characters meet",
                            scene_setup="The party gathers in a tavern",
                            key_conflict="Will they accept the call to adventure?",
                            possible_approaches=["Accept quest", "Decline and leave"],
                            participating_players=[p.id for p in players]  # All players
                        )
                    ],
                    edges=[]
                )
                
                # Add character intro events
                fallback_graph = self._add_intro_events_to_graph(fallback_graph, players)
                
                return fallback_graph, prompt, str(fallback_graph.model_dump_json())
    
    def _add_intro_events_to_graph(self, narrative_graph: NarrativeGraph, players: List[Player]) -> NarrativeGraph:
        """Add character intro events to the narrative graph
        
        Args:
            narrative_graph: The generated narrative graph
            players: List of players with selected characters
            
        Returns:
            Modified narrative graph with intro events prepended
        """
        intro_events = []
        intro_edges = []
        
        for player in players:
            if not player.character:
                continue
                
            # Create intro event for this character
            intro_event = NarrativeEvent(
                event_type="character_intro",
                id=f"INTRO_{player.character.id[:8]}",
                name=f"{player.character.name}'s Past",
                success_outcomes=["Player understands character's motivations"],
                failure_outcomes=[],  # Intros can't fail - purely observational
                narrative_purpose=f"Introduce {player.character.name} through a defining moment from their past",
                world_context=f"Flashback to {player.character.name}'s history before the adventure",
                pc_relevance=f"Establishes {player.character.name}'s motivations and personality",
                scene_setup=f"A pivotal moment in {player.character.name}'s life that shaped who they are",
                key_conflict="Who is this character and what drives them?",
                possible_approaches=["Watch and understand"],
                participating_players=[player.id]  # Only this player
            )
            intro_events.append(intro_event)
            
            # Create edge from intro to starting event
            intro_edge = NarrativeEdge(
                from_event_id=intro_event.id,
                to_event_id=narrative_graph.starting_event_id,
                condition=f"{intro_event.name} completed",
                description=f"{player.character.name} joins the adventure"
            )
            intro_edges.append(intro_edge)
        
        # Prepend intro events and edges to the graph
        narrative_graph.events = intro_events + narrative_graph.events
        narrative_graph.edges = intro_edges + narrative_graph.edges
        
        print(f"✅ Added {len(intro_events)} character intro events to narrative graph")
        
        return narrative_graph
    
    async def generate_character_intro_scene(
        self,
        narrative_event: NarrativeEvent,
        character: Character,
        world: World,
        character_narrative_web: str
    ) -> Tuple[Scene, str, str]:
        """Generate character introduction scene - a cinematic flashback
        
        Args:
            narrative_event: The intro event from the graph
            character: The character being introduced
            world: Generated world context
            character_narrative_web: Character narrative web
            
        Returns:
            tuple: (Scene, prompt_used, response_text)
        """
        
        prompt = f"""Generate a CHARACTER INTRODUCTION SCENE - a cinematic flashback.

**Character:**
- Name: {character.name}
- Description: {character.description}
- Backstory: {character.backstory}
- Attributes: {json.dumps(character.attributes)}

**World Context:**
{world.content[:1000]}

**Character Arc Context:**
{character_narrative_web[:800]}

**Requirements:**
- Show ONE defining moment from their past that shaped who they are
- Write 2-3 vivid paragraphs in PAST TENSE (this is a flashback)
- Show the character's personality through their actions, not exposition
- End with a moment of reflection on what this means to them
- Make it dramatic, emotional, and character-defining

**Output JSON:**
{{
  "title": "{character.name}: [Brief evocative title]",
  "description": "[2-3 paragraph cinematic flashback in past tense]",
  "character_insight": "[One sentence about what this moment reveals about the character]"
}}

Output ONLY valid JSON."""
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            data = self._parse_json_response(response.text)
            
            # Create the intro scene
            scene = Scene(
                scene_id=str(uuid.uuid4()),
                event_id=narrative_event.id,
                scene_number=0,  # Intros are always scene 0
                title=data["title"],
                description=data["description"],
                objective=SceneObjective(
                    description="Watch this character's defining moment",
                    completed=False
                ),
                current_turn_player=None  # No turns in intro scenes
            )
            
            print(f"✅ Generated intro scene for {character.name}")
            return scene, prompt, response.text
            
        except Exception as e:
            print(f"Error generating character intro scene: {e}")
            # Fallback scene
            scene = Scene(
                scene_id=str(uuid.uuid4()),
                event_id=narrative_event.id,
                scene_number=0,
                title=f"{character.name}: The Past",
                description=f"A glimpse into {character.name}'s past: {character.backstory}",
                objective=SceneObjective(
                    description="Understand this character",
                    completed=False
                ),
                current_turn_player=None
            )
            return scene, prompt, str(e)
    
    async def generate_transition_scene(
        self,
        edge: NarrativeEdge,
        from_event: NarrativeEvent,
        to_event: NarrativeEvent,
        world: World,
        players: List[Player],
        previous_scene: Scene
    ) -> Tuple[Scene, str, str]:
        """Generate transition scene between narrative events
        
        Works for ALL edge types including intro → main event.
        
        Args:
            edge: The narrative edge being traversed
            from_event: Previous event
            to_event: Next event
            world: World context
            players: Players involved
            previous_scene: The scene just completed
            
        Returns:
            tuple: (Scene, prompt_used, response_text)
        """
        
        # Special handling for intro → main event transitions
        is_intro_transition = from_event.event_type == "character_intro"
        
        # Build player info
        player_names = ", ".join([p.character.name for p in players if p.character])
        
        prompt = f"""Generate a TRANSITION SCENE between narrative events.

**Previous Event:** {from_event.name}
**Next Event:** {to_event.name}
**Transition Context:** {edge.description}
**Outcome of Previous Scene:** {previous_scene.outcome_summary or "The scene concluded"}

**{"Character" if is_intro_transition else "Party"}:** {player_names}

**World Context:**
{world.content[:600]}

{f"**SPECIAL:** This is a character joining the adventure from their backstory. Show how they transition from their past (the flashback) to the present moment where the adventure begins." if is_intro_transition else ""}

**Requirements:**
- Acknowledge what just happened in the previous scene
- Create a calm, roleplay-friendly moment for character interaction
- Write 1-2 paragraphs in PRESENT TENSE
- Reference the transition context: {edge.description}
- End with an open-ended prompt that encourages roleplay

**Output JSON:**
{{
  "title": "[2-4 word transition title]",
  "description": "[1-2 paragraph scene setting in present tense]",
  "prompt": "[Open question or situation that encourages roleplay]"
}}

Output ONLY valid JSON."""
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            data = self._parse_json_response(response.text)
            
            # Create transition scene
            scene = Scene(
                scene_id=str(uuid.uuid4()),
                event_id=f"TRANS_{from_event.id}_TO_{to_event.id}",
                scene_number=previous_scene.scene_number + 1,
                title=data["title"],
                description=data["description"],
                objective=SceneObjective(
                    description=data["prompt"],
                    completed=False
                )
            )
            
            print(f"✅ Generated transition scene: {from_event.name} → {to_event.name}")
            return scene, prompt, response.text
            
        except Exception as e:
            print(f"Error generating transition scene: {e}")
            # Fallback scene
            scene = Scene(
                scene_id=str(uuid.uuid4()),
                event_id=f"TRANS_{from_event.id}_TO_{to_event.id}",
                scene_number=previous_scene.scene_number + 1,
                title="Moving Forward",
                description=f"The party moves from {from_event.name} toward {to_event.name}. {edge.description}",
                objective=SceneObjective(
                    description="What do you do?",
                    completed=False
                )
            )
            return scene, prompt, str(e)
    
    def _parse_and_validate_narrative_graph(self, response_text: str) -> NarrativeGraph:
        """Parse and validate narrative graph from AI response"""
        # Clean response text
        text = response_text.strip()
        
        # Remove markdown code blocks if present
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        
        # Parse JSON
        data = json.loads(text)
        
        # Validate using Pydantic (schema is now correct, no post-processing needed)
        narrative_graph = NarrativeGraph(**data)
        
        print(f"✅ Validated narrative graph: {narrative_graph.title}")
        print(f"   - Events: {len(narrative_graph.events)}")
        print(f"   - Edges: {len(narrative_graph.edges)}")
        
        return narrative_graph
    
    async def generate_campaign(self, world: World, characters: List[Character]) -> tuple[str, str, str]:
        """Generate a campaign based on the world and selected characters
        
        Returns:
            tuple: (campaign_text, prompt_used, response_text)
        """
        
        # Build character information
        char_info = "\n".join([
            f"- {c.name}: {c.description} (Backstory: {c.backstory})"
            for c in characters
        ])
        
        prompt = f"""{self.campaign_instruction}

=== WORLD DOCUMENT ===
{world.content}

=== CHARACTER INFORMATION ===
{char_info}

Based on the world and characters above, generate a complete campaign following the instruction format.
"""
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            campaign_text = response.text
            return campaign_text, prompt, campaign_text
        except Exception as e:
            print(f"Error generating campaign: {e}")
            fallback = "The adventure begins as the heroes gather..."
            return fallback, prompt, fallback
    
    def _parse_json_response(self, response_text: str) -> dict:
        """Parse JSON response, handling markdown code blocks"""
        text = response_text.strip()
        
        # Remove markdown code blocks if present
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        
        return json.loads(text)
    
    def _get_fallback_characters(self, num_players: int) -> List[Character]:
        """Generate fallback characters if AI fails"""
        fallback_chars = [
            {
                "name": "Aria the Brave",
                "description": "A skilled warrior with a heart of gold, wielding a legendary sword.",
                "attributes": {"class": "Warrior", "specialty": "Sword Combat", "weakness": "Magic"},
                "backstory": "Raised in the mountains, trained to protect the innocent."
            },
            {
                "name": "Zephyr the Wise",
                "description": "A mysterious mage who commands the elements with ancient knowledge.",
                "attributes": {"class": "Mage", "specialty": "Elemental Magic", "weakness": "Physical Combat"},
                "backstory": "Keeper of forbidden knowledge from a lost civilization."
            },
            {
                "name": "Shadow the Swift",
                "description": "A cunning rogue who moves unseen through darkness and danger.",
                "attributes": {"class": "Rogue", "specialty": "Stealth & Agility", "weakness": "Direct Combat"},
                "backstory": "Former thief seeking redemption through heroic deeds."
            },
            {
                "name": "Luna the Healer",
                "description": "A compassionate cleric blessed with divine healing powers.",
                "attributes": {"class": "Cleric", "specialty": "Healing & Support", "weakness": "Offensive Power"},
                "backstory": "Devoted to protecting life and bringing hope to the hopeless."
            },
            {
                "name": "Forge the Mighty",
                "description": "A towering barbarian with unmatched strength and fury.",
                "attributes": {"class": "Barbarian", "specialty": "Raw Power", "weakness": "Strategy"},
                "backstory": "Last of a proud warrior clan, seeking glory and honor."
            },
            {
                "name": "Melody the Enchanter",
                "description": "A charismatic bard whose music weaves powerful enchantments.",
                "attributes": {"class": "Bard", "specialty": "Enchantments & Persuasion", "weakness": "Combat Durability"},
                "backstory": "Wandering performer hiding a secret noble heritage."
            }
        ]
        
        characters = []
        for i in range(min(num_players, len(fallback_chars))):
            char_data = fallback_chars[i]
            characters.append(Character(
                id=str(uuid.uuid4()),
                name=char_data["name"],
                description=char_data["description"],
                attributes=char_data["attributes"],
                backstory=char_data["backstory"]
            ))
        
        return characters
    
    async def generate_scene(self, world: World, campaign: str, players: List[Player], 
                      scene_number: int, previous_scenes: List[Scene],
                      campaign_progress: int) -> Tuple[Scene, str, str]:
        """Generate a dynamic scene based on current game state"""
        
        # Build context from game state
        player_summaries = []
        for player in players:
            char_info = f"**{player.character.name}** (Lvl {player.stats.level})"
            if player.stats.inventory:
                char_info += f" | Items: {', '.join(player.stats.inventory[:3])}"
            char_info += f" | HP: {player.stats.health}/{player.stats.max_health}"
            player_summaries.append(char_info)
        
        # Previous scene context
        scene_history = ""
        if previous_scenes:
            last_scenes = previous_scenes[-2:]  # Last 2 scenes for context
            scene_history = "\n\n**Recent Events:**\n"
            for scene in last_scenes:
                scene_history += f"- Scene {scene.scene_number}: {scene.title}\n"
                if scene.outcome_summary:
                    scene_history += f"  Outcome: {scene.outcome_summary}\n"
        
        prompt = f"""You are the Dungeon Master for an epic D&D campaign. Generate the next scene for the party.

**World Setting:**
{world.content}

**Campaign Story Guide (they are {campaign_progress}% through):**
{campaign}

**Party Members:**
{chr(10).join(player_summaries)}

{scene_history}

**Your Task:**
Generate Scene #{scene_number} that:
1. Continues the campaign narrative naturally
2. Presents an engaging challenge or situation
3. Gives players meaningful choices
4. Accounts for their current state (health, items, levels)
5. Moves them closer to the campaign's conclusion

**Output Format (JSON):**
{{
  "title": "Scene Title",
  "description": "Vivid 2-3 paragraph scene setting that immerses players in the moment",
  "objective": {{
    "description": "What players need to accomplish",
    "success_conditions": ["condition 1", "condition 2"]
  }},
  "participating_players": ["all" or specific player IDs if solo scene],
  "dm_note": "Brief note on how this advances the campaign"
}}

Make it dramatic, immersive, and consequential!"""
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            response_text = response.text.strip()
            
            # Parse JSON from response (handle markdown code blocks)
            json_text = response_text
            if "```json" in response_text:
                json_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                json_text = response_text.split("```")[1].split("```")[0].strip()
            
            scene_data = json.loads(json_text)
            
            # Determine participating players
            participating_player_ids = []
            if scene_data.get("participating_players") == ["all"]:
                participating_player_ids = [p.id for p in players]
            else:
                participating_player_ids = [p.id for p in players]  # Default to all
            
            # Create scene object
            scene = Scene(
                scene_id=str(uuid.uuid4()),
                scene_number=scene_number,
                title=scene_data["title"],
                description=scene_data["description"],
                objective=SceneObjective(
                    description=scene_data["objective"]["description"],
                    success_conditions=scene_data["objective"].get("success_conditions", [])
                ),
                participating_players=participating_player_ids,
                current_turn_player=participating_player_ids[0] if participating_player_ids else None
            )
            
            return scene, prompt, response_text
            
        except Exception as e:
            print(f"Error generating scene: {e}")
            # Fallback scene
            scene = Scene(
                scene_id=str(uuid.uuid4()),
                scene_number=scene_number,
                title=f"Chapter {scene_number}: The Journey Continues",
                description="The party finds themselves at a crossroads. The path ahead is unclear, but adventure awaits. What will you do?",
                objective=SceneObjective(
                    description="Explore the area and decide on your next move",
                    success_conditions=["Make a decision"]
                ),
                participating_players=[p.id for p in players],
                current_turn_player=players[0].id if players else None
            )
            return scene, prompt, "Fallback scene generated due to error"
    
    async def generate_scene_from_narrative_event(self, narrative_event: NarrativeEvent, 
                                           world: World, character_narrative_web: str,
                                           players: List[Player], scene_number: int,
                                           previous_scenes: List[Scene]) -> Tuple[Scene, str, str]:
        """Generate a scene from a narrative graph event node
        
        This ensures the scene is consistent with the narrative graph structure.
        """
        
        # Build player context
        player_summaries = []
        for player in players:
            char_info = f"**{player.character.name}** (Lvl {player.stats.level})"
            if player.stats.inventory:
                char_info += f" | Items: {', '.join(player.stats.inventory[:3])}"
            char_info += f" | HP: {player.stats.health}/{player.stats.max_health}"
            player_summaries.append(char_info)
        
        # Previous scene outcomes
        scene_history = ""
        if previous_scenes:
            last_scenes = previous_scenes[-2:]
            scene_history = "\n\n**Recent Events:**\n"
            for scene in last_scenes:
                scene_history += f"- Scene {scene.scene_number}: {scene.title}\n"
                if scene.outcome_summary:
                    scene_history += f"  Outcome: {scene.outcome_summary}\n"
        
        prompt = f"""You are the Dungeon Master. Generate a vivid, immersive scene based on the narrative event below.

**World Context:**
{world.content}

**Character Arcs (PC Narrative Web):**
{character_narrative_web}

**Current Party Status:**
{chr(10).join(player_summaries)}

{scene_history}

**Narrative Event to Adapt into Scene:**
- Event ID: {narrative_event.id}
- Event Name: {narrative_event.name}
- Event Type: {narrative_event.type}
- Narrative Purpose: {narrative_event.narrative_purpose}
- World Context: {narrative_event.world_context}
- PC Relevance: {narrative_event.pc_relevance}
- Scene Setup: {narrative_event.scene_setup}
- Key Conflict: {narrative_event.key_conflict}
- Possible Approaches: {', '.join(narrative_event.possible_approaches)}
- Success Outcomes: {', '.join(narrative_event.success_outcomes)}
- Failure Outcomes: {', '.join(narrative_event.failure_outcomes)}

**Your Task:**
Transform this narrative event into an immersive, playable scene:
1. Write a vivid 2-3 paragraph description that brings the scene to life
2. Frame the key conflict in an engaging way
3. Make players feel the stakes
4. Respect the narrative event's purpose and PC relevance
5. Honor the world lore and character arcs

**Output Format (JSON):**
{{
  "title": "Scene Title (based on event name)",
  "description": "2-3 immersive paragraphs bringing the scene to life",
  "objective": {{
    "description": "Clear objective derived from key conflict",
    "success_conditions": ["condition 1", "condition 2"]
  }},
  "participating_players": ["all"]
}}

Make it dramatic and memorable!"""
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            response_text = response.text.strip()
            
            # Parse JSON
            json_text = response_text
            if "```json" in response_text:
                json_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                json_text = response_text.split("```")[1].split("```")[0].strip()
            
            scene_data = json.loads(json_text)
            
            # Determine participating players
            participating_player_ids = [p.id for p in players]
            
            # Create scene
            scene = Scene(
                scene_id=str(uuid.uuid4()),
                scene_number=scene_number,
                title=scene_data.get("title", narrative_event.name),
                description=scene_data.get("description", narrative_event.scene_setup),
                objective=SceneObjective(
                    description=scene_data["objective"]["description"],
                    success_conditions=scene_data["objective"].get("success_conditions", [])
                ),
                participating_players=participating_player_ids,
                current_turn_player=participating_player_ids[0] if participating_player_ids else None
            )
            
            return scene, prompt, response_text
            
        except Exception as e:
            print(f"Error generating scene from narrative event: {e}")
            # Fallback: use narrative event data directly
            scene = Scene(
                scene_id=str(uuid.uuid4()),
                scene_number=scene_number,
                title=narrative_event.name,
                description=f"{narrative_event.scene_setup}\n\n{narrative_event.world_context}",
                objective=SceneObjective(
                    description=narrative_event.key_conflict,
                    success_conditions=narrative_event.possible_approaches
                ),
                participating_players=[p.id for p in players],
                current_turn_player=players[0].id if players else None
            )
            return scene, prompt, "Fallback scene from narrative event"
    
    async def process_player_action(self, action: PlayerAction, scene: Scene, player: Player,
                             world: World, campaign: str, all_players: List[Player]) -> Tuple[str, Dict[str, Any], str, str]:
        """Process a player's action and generate DM response with consequences"""
        
        # Build context
        scene_context = f"""
**Current Scene:** {scene.title}
{scene.description}

**Objective:** {scene.objective.description}

**Player:** {player.character.name} (Level {player.stats.level}, HP: {player.stats.health}/{player.stats.max_health})
"""
        
        if player.stats.inventory:
            scene_context += f"**Inventory:** {', '.join(player.stats.inventory)}\n"
        
        # Recent actions in this scene
        recent_actions = scene.actions[-5:] if len(scene.actions) > 0 else []
        action_history = ""
        if recent_actions:
            action_history = "\n**Recent Actions:**\n"
            for act in recent_actions:
                action_history += f"- {act.player_name}: {act.action_text}\n"
                if act.dm_response:
                    action_history += f"  → {act.dm_response}\n"
        
        prompt = f"""You are the Dungeon Master. A player has taken an action. Narrate the outcome!

**World Context:**
{world.content}

{scene_context}

{action_history}

**Player's Action:**
"{action.action_text}"

**Your Task:**
1. Narrate what happens as a result of this action (2-3 vivid paragraphs)
2. Determine consequences (HP changes, items gained/lost, etc.)
3. Check if this action helps complete the scene objective
4. Keep the story moving forward

**Output Format (JSON):**
{{
  "narration": "Dramatic narration of what happens",
  "stat_changes": {{
    "health_change": 0,  // positive for healing, negative for damage
    "items_gained": [],
    "items_lost": [],
    "experience_gained": 10,  // XP for meaningful actions
    "status_effects": []  // buffs/debuffs
  }},
  "objective_progress": "Does this help complete the objective? yes/no/partial",
  "scene_complete": false  // true if objective is now complete
}}

Be creative, fair, and make it exciting!"""
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            response_text = response.text.strip()
            
            # Parse JSON
            json_text = response_text
            if "```json" in response_text:
                json_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                json_text = response_text.split("```")[1].split("```")[0].strip()
            
            result = json.loads(json_text)
            
            narration = result["narration"]
            stat_changes = result.get("stat_changes", {})
            
            # Apply stat changes to player
            if "health_change" in stat_changes and stat_changes["health_change"] != 0:
                player.stats.health = max(0, min(player.stats.max_health, 
                                                 player.stats.health + stat_changes["health_change"]))
            
            if "items_gained" in stat_changes:
                player.stats.inventory.extend(stat_changes["items_gained"])
            
            if "items_lost" in stat_changes:
                for item in stat_changes["items_lost"]:
                    if item in player.stats.inventory:
                        player.stats.inventory.remove(item)
            
            if "experience_gained" in stat_changes and stat_changes["experience_gained"] > 0:
                player.stats.experience += stat_changes["experience_gained"]
                # Simple level up check
                if player.stats.experience >= player.stats.level * 100:
                    player.stats.level += 1
                    player.stats.max_health += 10
                    player.stats.health = player.stats.max_health
                    narration += f"\n\n🎉 **{player.character.name} has reached Level {player.stats.level}!**"
            
            # Check if objective completed
            if result.get("scene_complete", False):
                scene.objective.completed = True
            
            return narration, stat_changes, prompt, response_text
            
        except Exception as e:
            print(f"Error processing action: {e}")
            return (f"You attempt to {action.action_text}. The outcome is uncertain...", 
                   {}, prompt, "Fallback response due to error")


# Global AI DM instance
try:
    ai_dm = AIDungeonMaster()
except Exception as e:
    print(f"Error initializing AI DM: {e}")
    ai_dm = None
