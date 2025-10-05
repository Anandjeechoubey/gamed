import os
import json
import uuid
from typing import Dict, List
import google.generativeai as genai
from models import GameTurn, Prompt, PromptType, World, Character, NarrativeGraph, NarrativeEvent, NarrativeEdge
from dotenv import load_dotenv

load_dotenv()


class AIDungeonMaster:
    """AI Dungeon Master powered by Gemini-2.0-flash-exp"""
    
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel("gemini-2.0-flash-exp")
        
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
            with open(instruction_path, 'r') as f:
                return f.read()
        except FileNotFoundError:
            print(f"Warning: Instruction file {filename} not found")
            return ""
    
    def start_game(self) -> GameTurn:
        """Generate the initial game introduction"""
        prompt = f"""{self.system_prompt}

Generate the opening scene for a new D&D adventure. Set the scene, introduce the setting, 
and give players their first choice. Return ONLY valid JSON."""
        
        try:
            response = self.model.generate_content(prompt)
            return self._parse_response(response.text, turn_number=1)
        except Exception as e:
            print(f"Error starting game: {e}")
            return self._get_fallback_start()
    
    def process_turn(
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
            response = self.model.generate_content(prompt)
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
    
    def generate_world(self, user_input: str) -> tuple[World, str, str]:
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
            response = self.model.generate_content(prompt)
            world_content = response.text
            return World(content=world_content), prompt, world_content
        except Exception as e:
            print(f"Error generating world: {e}")
            fallback = "A mysterious world awaits to be explored..."
            return World(content=fallback), prompt, fallback
    
    def generate_characters(self, num_players: int, world: World) -> List[Character]:
        """Generate characters based on the number of players and the world"""
        prompt = f"""Based on the following world:

{world.content[:2000]}...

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
            response = self.model.generate_content(prompt)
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
    
    def generate_character_narrative_web(self, world: World, characters: List[Character]) -> tuple[str, str, str]:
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
            response = self.model.generate_content(prompt)
            narrative_web_text = response.text
            return narrative_web_text, prompt, narrative_web_text
        except Exception as e:
            print(f"Error generating character narrative web: {e}")
            fallback = "Character narrative web placeholder..."
            return fallback, prompt, fallback
    
    def generate_campaign_narrative_web(self, world: World, characters: List[Character], character_narrative_web: str) -> tuple[NarrativeGraph, str, str]:
        """Generate campaign narrative web using thinking model for consistency
        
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
            # Use thinking model (gemini-2.0-flash-thinking-exp) for better consistency
            thinking_model = genai.GenerativeModel("gemini-2.0-flash-thinking-exp")
            response = thinking_model.generate_content(prompt)
            response_text = response.text
            
            # Parse and validate response
            narrative_graph = self._parse_and_validate_narrative_graph(response_text)
            return narrative_graph, prompt, response_text
            
        except Exception as e:
            print(f"Error generating campaign narrative web: {e}")
            # Fallback to regular model if thinking model fails
            try:
                response = self.model.generate_content(prompt)
                response_text = response.text
                narrative_graph = self._parse_and_validate_narrative_graph(response_text)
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
                            possible_approaches=["Accept quest", "Decline and leave"]
                        )
                    ],
                    edges=[]
                )
                return fallback_graph, prompt, str(fallback_graph.model_dump_json())
    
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
        
        # Validate using Pydantic
        narrative_graph = NarrativeGraph(**data)
        
        print(f"✅ Validated narrative graph: {narrative_graph.title}")
        print(f"   - Events: {len(narrative_graph.events)}")
        print(f"   - Edges: {len(narrative_graph.edges)}")
        
        return narrative_graph
    
    def generate_campaign(self, world: World, characters: List[Character]) -> tuple[str, str, str]:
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
            response = self.model.generate_content(prompt)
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


# Global AI DM instance
try:
    ai_dm = AIDungeonMaster()
except Exception as e:
    print(f"Error initializing AI DM: {e}")
    ai_dm = None
