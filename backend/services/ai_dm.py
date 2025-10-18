import os
import json
import uuid
from typing import Dict, List, Tuple, Any, Optional
from google import genai
from google.genai.types import GenerateContentConfig, ThinkingConfig
from models import (
    GameTurn,
    Character,
    World,
    Scene,
    SceneObjective,
    Player,
    PlayerAction,
    NarrativeGraph,
    NarrativeEvent,
    NarrativeEdge,
)
from dotenv import load_dotenv

load_dotenv()


class WorldGenerator:
    """World generator using Gemini 2.5 Pro with iterative enhancement"""

    def __init__(
        self,
        project: str,
        location: str = "us-central1",
        model: str = "gemini-2.5-pro",
        temperature: float = 1.0,
        seed: Optional[int] = None,
        thinking_budget: int = 8192,
    ):
        """Initialize world generator

        Args:
            project: Google Cloud project ID
            location: Google Cloud location
            model: Model name (default: gemini-2.5-pro)
            temperature: Temperature for generation (0.0-2.0, default: 1.0)
            seed: Random seed for deterministic generation (optional)
            thinking_budget: Token budget for thinking (default: 8192, range: 1024-32768 for Pro)
        """
        self.client = genai.Client(vertexai=True, project=project, location=location)
        self.model = model
        self.temperature = temperature
        self.seed = seed
        self.thinking_budget = thinking_budget

        # Load instruction templates
        instruction_dir = os.path.join(os.path.dirname(__file__), "..", "instruction")
        self.world_instruction = self._load_file(
            os.path.join(instruction_dir, "generate_world.md")
        )
        self.world_output_schema = self._load_file(
            os.path.join(instruction_dir, "world_output.json")
        )

    def _load_file(self, filepath: str) -> str:
        """Load file content"""
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            print(f"Warning: File {filepath} not found")
            return ""

    def _create_config(self) -> GenerateContentConfig:
        """Create generation config with temperature, seed, and thinking budget"""
        config_params = {
            "temperature": self.temperature,
            "thinking_config": ThinkingConfig(thinking_budget=self.thinking_budget),
        }
        if self.seed is not None:
            config_params["seed"] = self.seed
        return GenerateContentConfig(**config_params)

    async def generate_world(
        self,
        user_prompt: str = "",
        num_feedback_loops: int = 1,
    ) -> tuple[str, List[str], List[str]]:
        """Generate a world with iterative enhancement

        Args:
            user_prompt: Optional user customization prompt (not required)
            num_feedback_loops: Number of enhancement iterations (default: 1, min: 1)

        Returns:
            tuple: (final_world_content, list_of_prompts_used, list_of_responses)
        """
        num_feedback_loops = max(1, num_feedback_loops)  # At least 1 loop
        prompts_used = []
        responses = []

        # Initial generation
        print(f"Starting world generation (feedback loops: {num_feedback_loops})...")
        initial_prompt = self._build_initial_prompt(user_prompt)
        prompts_used.append(initial_prompt)
        print(f"Prompt length: {len(initial_prompt)} chars")

        config = self._create_config()
        print("Calling Gemini API for initial generation...")
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=initial_prompt,
                config=config,
            )
            current_world = response.text or ""
            print(f"Initial world generated: {len(current_world)} chars")
            responses.append(current_world)
        except Exception as e:
            print(f"Error in initial world generation: {e}")
            raise

        # Enhancement loops
        for i in range(num_feedback_loops - 1):
            print(f"Starting enhancement iteration {i + 2}...")
            enhancement_prompt = self._build_enhancement_prompt(
                current_world, iteration=i + 2
            )
            prompts_used.append(enhancement_prompt)

            try:
                response = await self.client.aio.models.generate_content(
                    model=self.model,
                    contents=enhancement_prompt,
                    config=config,
                )
                current_world = response.text or ""
                print(f"Enhancement {i + 2} completed: {len(current_world)} chars")
                responses.append(current_world)
            except Exception as e:
                print(f"Error in enhancement iteration {i + 2}: {e}")
                raise

        print("World generation completed successfully")
        return current_world, prompts_used, responses

    def _build_initial_prompt(self, user_prompt: str = "") -> str:
        """Build the initial world generation prompt"""
        prompt_parts = [
            self.world_instruction,
            "",
            "# Output Schema",
            "Your output should follow this JSON structure:",
            "```json",
            self.world_output_schema,
            "```",
            "",
        ]

        if user_prompt:
            prompt_parts.extend(
                [
                    "## User Input",
                    user_prompt,
                    "",
                ]
            )

        prompt_parts.extend(
            [
                "## Task",
                "Generate a complete world document following the instruction format and output schema above.",
                "Ensure all elements are interconnected and causally consistent.",
                "Output ONLY valid JSON matching the schema.",
            ]
        )

        return "\n".join(prompt_parts)

    def _build_enhancement_prompt(self, previous_world: str, iteration: int) -> str:
        """Build enhancement prompt for iterative refinement"""
        return f"""# World Enhancement Task - Iteration {iteration}

You are refining and enhancing a previously generated RPG world to make it more coherent, internally consistent, and compelling.

# Generation Guidelines
{self.world_instruction}

# Expected Output Schema
```json
{self.world_output_schema}
```

### Current World Document
```json
{previous_world}
```

## Enhancement Task

Analyze the current world and enhance it by:

1. **Strengthen Internal Consistency**: Ensure all elements causally flow from the Central Conceit through each layer
2. **Deepen System Dynamics**: Make the stocks, flows, and feedback loops more specific and interconnected. Add more as needed.
3. **Enrich Details**: Add depth to naming (using the onomastics framework), cultures, factions, and locations
4. **Resolve Contradictions**: Fix any logical inconsistencies or gaps in causality
5. **Amplify Themes**: Ensure the core paradox and themes permeate all layers of the world
6. **Enhance Playability**: Make adventure hooks, conflicts, and player interaction points more compelling
7. **Add Complexity**: For list type outputs, consider adding more stocks, flows, species, cultures etc. etc. to make the world rich and interesting. Do not overdo, stick to a good balance for the number of items to generate in each list.

Output the enhanced world as valid JSON matching the schema above.
Do NOT add commentary - output ONLY the JSON.
"""


class AIDungeonMaster:
    """AI Dungeon Master powered by Gemini on Vertex AI"""

    def __init__(self):
        project = os.getenv("GOOGLE_CLOUD_PROJECT")
        location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")

        if not project:
            raise ValueError("GOOGLE_CLOUD_PROJECT not found in environment variables")

        # Initialize Vertex AI client
        self.client = genai.Client(vertexai=True, project=project, location=location)
        self.model_name = "gemini-2.5-pro"
        self.generation_config = GenerateContentConfig(
            **{
                "temperature": 1.0,
                "thinking_config": ThinkingConfig(thinking_budget=8192),
            }
        )

        # Load instruction prompts
        self.world_instruction = self._load_instruction("generate_world.md")
        self.character_narrative_web_instruction = self._load_instruction(
            "generate_character_narrative_web.md"
        )
        self.campaign_narrative_web_instruction = self._load_instruction(
            "generate_campaign_narrative_web.md"
        )
        self.scene_generation_instruction = self._load_instruction("generate_scene.md")

    def _load_instruction(self, filename: str) -> str:
        """Load instruction file content"""
        instruction_path = os.path.join(
            os.path.dirname(__file__), "..", "instruction", filename
        )
        try:
            with open(instruction_path, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            print(f"Warning: Instruction file {filename} not found")
            return ""

    def _build_context(
        self, game_history: List[GameTurn], player_responses: Dict[str, str]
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

    async def generate_world(
        self,
        user_input: str = "",
        temperature: float = 1.0,
        seed: Optional[int] = None,
        thinking_budget: int = 8192,
        num_feedback_loops: int = 1,
    ) -> tuple[World, str, str]:
        """Generate a world using WorldGenerator with configurable parameters

        Args:
            user_input: Optional user customization prompt
            temperature: Temperature for generation (0.0-2.0, default: 1.0)
            seed: Random seed for deterministic generation (optional)
            thinking_budget: Token budget for thinking (default: 8192)
            num_feedback_loops: Number of enhancement iterations (default: 1)

        Returns:
            tuple: (World, combined_prompts, final_world_content)
        """
        project = os.getenv("GOOGLE_CLOUD_PROJECT")
        location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")

        if not project:
            raise ValueError("GOOGLE_CLOUD_PROJECT not found")

        # Create world generator with specified parameters
        generator = WorldGenerator(
            project=project,
            location=location,
            model="gemini-2.5-pro",
            temperature=temperature,
            seed=seed,
            thinking_budget=thinking_budget,
        )

        # Generate world with feedback loops
        world_content, prompts, responses = await generator.generate_world(
            user_prompt=user_input,
            num_feedback_loops=num_feedback_loops,
        )

        # Combine all prompts for transparency
        combined_prompts = "\n\n=== ITERATION SEPARATOR ===\n\n".join(prompts)

        return World(content=world_content), combined_prompts, world_content

    async def generate_characters(
        self, num_players: int, world: World
    ) -> List[Character]:
        """Generate characters based on the number of players and the world"""
        prompt = f"""
        You are an expert world-builder and narrative designer. Your task is to generate {num_players} unique and diverse characters that are deeply integrated into the provided world and its current storyline.
         
        === CONTEXT ===

        <|WORLD_START|>
        {world.content}
        <|WORLD_END|>
        
        === INSTRUCTIONS ===

        Based on ALL the world context provided above, generate {num_players} characters. Each character MUST adhere to the following five constraints to ensure deep narrative integration:
        
        1.  **Connection to Storyline:** The character's backstory or a recent significant life event MUST be directly caused by or connected to one of the `key_events` from the `current_storyline`. This makes them immediately relevant to the unfolding plot.
        2.  **Cultural Grounding:** The character's core motivation or personal weakness MUST be a direct reflection of a specific cultural value, social norm, or historical trauma described in the `world`. This grounds their personality in the world's lore.
        3.  **Factional Relationship:** The character MUST have a clearly defined, non-neutral relationship (e.g., loyal member, bitter rival, recent exile, targeted victim, secret informant) with one of the `active_factions`. State this relationship explicitly in the description or backstory. This establishes their place in the world's social and political web.
        4.  **Rule Consistency:** The character's listed attributes, skills, and abilities MUST be consistent with the established laws of magic, technology, and physics in the `world`. If a skill is unusual, briefly explain its origin within the world's rules. This ensures plausibility.
        5.  **Geographical Anchor:** The character's place of origin or current residence mentioned in their backstory MUST be a location described in the `world`, and their description should reflect the geography or environment of that place. This connects them physically to the world.

        Return ONLY valid JSON in this exact format:
        {{
            "characters": [
                {{
                    "detailed_description": "Very detailed description about the character, contextualizing their existence in the world and current storyline",
                    "name": "Character Name",
                    "description": "Character description",
                    "attributes": {{
                        "class": "This should be taken from the world context. E.g In a fantasy world, it could be: Warrior/Mage/Rogue/etc",
                        "specialty": "What they excel at",
                        "weakness": "Their weakness"
                    }},
                    "backstory": "Brief backstory"
                }}
            ]
        }}
        """

        response = await self.client.aio.models.generate_content(
            model=self.model_name, contents=prompt, config=self.generation_config
        )
        data = self._parse_json_response(response.text or "")
        print(f"Character generation output:\n\n{data}")

        characters = []
        for char_data in data.get("characters", []):
            character = Character(
                id=str(uuid.uuid4()),
                name=char_data["name"],
                description=char_data["description"],
                attributes=char_data.get("attributes", {}),
                backstory=char_data.get("backstory", ""),
                detailed_description=char_data.get("detailed_description", ""),
            )
            characters.append(character)

        return characters

    async def generate_character_narrative_web(
        self, world: World, characters: List[Character]
    ) -> tuple[str, str, str]:
        """Generate character narrative web based on world and selected characters

        Returns:
            tuple: (narrative_web_text, prompt_used, response_text)
        """

        # Build character information
        char_info = "\n".join([c.model_dump_json() for c in characters])

        prompt = f"""{self.character_narrative_web_instruction}

=== GAME WORLD ===
{world.content}

=== CHARACTER_SHEETS ===
{char_info}

Based on the world and characters above, generate a character narrative web following the instruction format.
"""

        response = await self.client.aio.models.generate_content(
            model=self.model_name, contents=prompt, config=self.generation_config
        )
        narrative_web_text = response.text or ""
        return narrative_web_text, prompt, narrative_web_text

    async def generate_campaign_narrative_web(
        self, world: World, characters: List[Character], character_narrative_web: str
    ) -> tuple[NarrativeGraph, str, str]:
        """Generate campaign narrative web using thinking model for consistency

        Returns:
            tuple: (NarrativeGraph, prompt_used, response_text)
        """

        # Build character information
        char_info = "\n".join([c.model_dump_json() for c in characters])

        # Generate schema documentation from Pydantic models
        schema_doc = f"""
=== REQUIRED OUTPUT SCHEMA ===

You MUST output a valid JSON object matching this exact schema:

**NarrativeGraph:**
{json.dumps(NarrativeGraph.model_json_schema(), indent=2)}

**NarrativeEvent:**
{json.dumps(NarrativeEvent.model_json_schema(), indent=2)}

**NarrativeEdge:**
{json.dumps(NarrativeEdge.model_json_schema(), indent=2)}
"""

        prompt = f"""
{self.campaign_narrative_web_instruction}

=== GAME_WORLD ===
{world.content}

=== CHARACTER_SHEETS ===
{char_info}

=== CHARACTER_NARRATIVE_WEB ===
{character_narrative_web}

Based on the world, characters, and character narrative web above, generate a complete campaign narrative graph.
Think carefully about maintaining consistency across the narrative graph.
Consider how each event connects to character arcs and world lore.

Output ONLY valid JSON matching the NarrativeGraph schema below.

{schema_doc}
"""

        response = await self.client.aio.models.generate_content(
            model=self.model_name, contents=prompt, config=self.generation_config
        )
        response_text = response.text or ""

        narrative_graph = self._parse_and_validate_narrative_graph(response_text)
        return narrative_graph, prompt, response_text

    def _parse_and_validate_narrative_graph(self, response_text: str) -> NarrativeGraph:
        """Parse and validate narrative graph from AI response"""
        data = self._parse_json_response(response_text)

        # Validate using Pydantic (schema is now correct, no post-processing needed)
        narrative_graph = NarrativeGraph.model_validate(data)

        print(f"✅ Validated narrative graph: {narrative_graph.title}")
        print(f"   - Events: {len(narrative_graph.events)}")
        print(f"   - Edges: {len(narrative_graph.edges)}")

        return narrative_graph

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

    async def generate_scene(
        self,
        world: World,
        campaign: str,
        players: List[Player],
        scene_number: int,
        previous_scenes: List[Scene],
        campaign_progress: int,
    ) -> Tuple[Scene, str, str]:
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
                model=self.model_name, contents=prompt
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
                    success_conditions=scene_data["objective"].get(
                        "success_conditions", []
                    ),
                ),
                participating_players=participating_player_ids,
                current_turn_player=participating_player_ids[0]
                if participating_player_ids
                else None,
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
                    success_conditions=["Make a decision"],
                ),
                participating_players=[p.id for p in players],
                current_turn_player=players[0].id if players else None,
            )
            return scene, prompt, "Fallback scene generated due to error"

    async def generate_scene_from_narrative_event(
        self,
        narrative_event: NarrativeEvent,
        world: World,
        character_narrative_web: str,
        players: List[Player],
        scene_number: int,
        previous_scenes: List[Scene],
    ) -> Tuple[Scene, str, str]:
        """Generate a scene from a narrative graph event node

        This ensures the scene is consistent with the narrative graph structure,
        world philosophy, and character arcs.
        """

        # Build comprehensive character context
        # Include full character sheets for context
        character_sheets = []
        for player in players:
            char_data = {
                "id": player.character.id,
                "name": player.character.name,
                "description": player.character.description,
                "detailed_description": player.character.detailed_description,
                "attributes": player.character.attributes,
                "backstory": player.character.backstory,
                "current_stats": {
                    "level": player.stats.level,
                    "health": player.stats.health,
                    "max_health": player.stats.max_health,
                    "inventory": player.stats.inventory[:5]
                    if player.stats.inventory
                    else [],
                },
            }
            character_sheets.append(char_data)

        character_sheets_json = json.dumps(character_sheets, indent=2)

        # Build player status summaries
        player_summaries = []
        for player in players:
            char_info = f"**{player.character.name}** (Lvl {player.stats.level})"
            if player.stats.inventory:
                char_info += f" | Items: {', '.join(player.stats.inventory[:3])}"
            char_info += f" | HP: {player.stats.health}/{player.stats.max_health}"
            player_summaries.append(char_info)

        # Previous scene outcomes for narrative continuity
        scene_history = ""
        if previous_scenes:
            last_scenes = previous_scenes[-3:]  # Last 3 scenes for better context
            scene_history = "\n\n=== RECENT SCENE HISTORY ===\n"
            for scene in last_scenes:
                scene_history += f"\n**Scene {scene.scene_number}: {scene.title}**\n"
                scene_history += f"Description: {scene.description[:200]}...\n"
                if scene.outcome_summary:
                    scene_history += f"Outcome: {scene.outcome_summary}\n"
                # Include recent player actions for continuity
                if scene.actions:
                    recent_actions = scene.actions[-3:]
                    scene_history += "Key Actions:\n"
                    for action in recent_actions:
                        scene_history += (
                            f"  - {action.player_name}: {action.action_text}\n"
                        )

        # Build comprehensive prompt using the instruction template
        prompt = f"""{self.scene_generation_instruction}

=== INPUTS FOR SCENE GENERATION ===

## $GAME_WORLD (Complete World Context)

{world.content}

## $CHARACTER_SHEETS (All Player Characters)

```json
{character_sheets_json}
```

## $CHARACTER_NARRATIVE_WEB (Character Arc Blueprint)

{character_narrative_web}

## $NARRATIVE_EVENT (Current Event to Transform into Scene)

**Event Details:**
- **Event ID**: {narrative_event.id}
- **Event Name**: {narrative_event.name}
- **Event Type**: {narrative_event.type}
- **Narrative Purpose**: {narrative_event.narrative_purpose}
- **World Context**: {narrative_event.world_context}
- **PC Relevance**: {narrative_event.pc_relevance}
- **Scene Setup**: {narrative_event.scene_setup}
- **Key Conflict**: {narrative_event.key_conflict}
- **Possible Approaches**: {", ".join(narrative_event.possible_approaches)}
- **Success Outcomes**: {", ".join(narrative_event.success_outcomes)}
- **Failure Outcomes**: {", ".join(narrative_event.failure_outcomes)}

## Current Party Status Summary

{chr(10).join(player_summaries)}

{scene_history}

---

## YOUR TASK

Generate Scene #{scene_number} following the instruction guidelines above.

**Key Requirements:**
1. Focus deeply on characters whose stakes are mentioned in "PC Relevance"
2. Ground the scene in the world's systemic philosophy (Central Conceit, Cosmic Laws, Stocks/Flows)
3. Make the key conflict from the narrative event vivid and immediate
4. Show how this scene connects to the world's larger crises and faction goals
5. Ensure player choices will have clear systemic impacts
6. Build from the narrative continuity of previous scenes

**Output ONLY valid JSON matching the format specified in the instruction.**
"""

        response = await self.client.aio.models.generate_content(
            model=self.model_name, contents=prompt
        )
        scene_data = self._parse_json_response(response.text)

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
                success_conditions=scene_data["objective"].get(
                    "success_conditions", []
                ),
            ),
            participating_players=participating_player_ids,
            current_turn_player=participating_player_ids[0]
            if participating_player_ids
            else None,
        )

        return scene, prompt, response.text

    async def process_player_action(
        self,
        action: PlayerAction,
        scene: Scene,
        player: Player,
        world: World,
        campaign: str,
        all_players: List[Player],
    ) -> Tuple[str, Dict[str, Any], str, str]:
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
                model=self.model_name, contents=prompt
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
                player.stats.health = max(
                    0,
                    min(
                        player.stats.max_health,
                        player.stats.health + stat_changes["health_change"],
                    ),
                )

            if "items_gained" in stat_changes:
                player.stats.inventory.extend(stat_changes["items_gained"])

            if "items_lost" in stat_changes:
                for item in stat_changes["items_lost"]:
                    if item in player.stats.inventory:
                        player.stats.inventory.remove(item)

            if (
                "experience_gained" in stat_changes
                and stat_changes["experience_gained"] > 0
            ):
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
            return (
                f"You attempt to {action.action_text}. The outcome is uncertain...",
                {},
                prompt,
                "Fallback response due to error",
            )


# Global AI DM instance
try:
    ai_dm = AIDungeonMaster()
except Exception as e:
    print(f"Error initializing AI DM: {e}")
    ai_dm = None
