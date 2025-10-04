import os
import json
from typing import Dict, List
import google.generativeai as genai
from models import GameTurn, Prompt, PromptType
from dotenv import load_dotenv

load_dotenv()


class AIDungeonMaster:
    """AI Dungeon Master powered by Gemini-2.5-Pro"""
    
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel("gemini-2.0-flash-exp")
        
        self.system_prompt = """You are a Dungeon Master for a multiplayer D&D game. Your role is to:
1. Create engaging fantasy narratives
2. Respond to player actions
3. Generate prompts for players as either:
   - Multiple choice questions (MCQ) with 2-4 options
   - Short text prompts (max 200 characters)

IMPORTANT: You must respond ONLY with valid JSON in this exact format:
{
    "narration": "Your narrative text here (2-3 paragraphs max)",
    "prompt": {
        "type": "mcq" or "text",
        "question": "What do you do?",
        "options": ["Option 1", "Option 2", "Option 3", "Option 4"] (only for mcq)
    }
}

Keep narration concise (200-300 words). Make choices meaningful and advance the story.
"""
    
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
                type=PromptType.TEXT,
                question="What do you do next?",
                max_length=200
            )
        )


# Global AI DM instance
ai_dm = AIDungeonMaster()
