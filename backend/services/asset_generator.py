# Asset Generator
import os
import base64
from io import BytesIO
from typing import Optional
import httpx
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()


class AssetGenerator:
    """Asset generator powered by OpenAI DALL-E for creating game visuals"""
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        
        self.client = AsyncOpenAI(api_key=api_key)
        print(f"Asset Generator initialized with OpenAI DALL-E")
    
    async def generate_avatar(
        self, 
        description: str,
        style: str = "fantasy art, detailed character portrait"
    ) -> Optional[bytes]:
        """Generate a character avatar based on text description
        
        Args:
            description: Text description of the character
            style: Art style for the avatar (default: fantasy art portrait)
            
        Returns:
            Image bytes (PNG format) or None if generation fails
        """
        try:
            # Enhance prompt for avatar generation - focus on face only for display purposes
            enhanced_prompt = (
                f"{description}. {style}. "
                f"Close-up headshot portrait, face only, shoulders visible. "
                f"Centered face composition, professional profile picture style. "
                f"High quality character avatar suitable for game UI display. "
                f"No full body, focus on facial features and expression."
            )
            
            # Generate image using OpenAI DALL-E
            response = await self.client.images.generate(
                model="dall-e-3",
                prompt=enhanced_prompt,
                size="1024x1024",
                quality="standard",
                n=1,
            )
            
            # Get the image URL
            image_url = response.data[0].url
            
            # Download the image asynchronously
            async with httpx.AsyncClient() as client:
                img_response = await client.get(image_url)
                if img_response.status_code == 200:
                    return img_response.content
            
            return None
            
        except Exception as e:
            print(f"Error generating avatar: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def generate_scene_background(
        self, 
        description: str,
        style: str = "fantasy landscape, cinematic, atmospheric"
    ) -> Optional[bytes]:
        """Generate a scene background based on text description
        
        Args:
            description: Text description of the scene
            style: Art style for the background (default: fantasy landscape)
            
        Returns:
            Image bytes (PNG format) or None if generation fails
        """
        try:
            # Enhance prompt for scene generation
            enhanced_prompt = f"{description}. {style}. Wide angle, immersive environment, rich details, epic scale."
            
            # Generate image using OpenAI DALL-E
            response = await self.client.images.generate(
                model="dall-e-3",
                prompt=enhanced_prompt,
                size="1792x1024",  # Landscape format for backgrounds
                quality="standard",
                n=1,
            )
            
            # Get the image URL and download asynchronously
            image_url = response.data[0].url
            async with httpx.AsyncClient() as client:
                img_response = await client.get(image_url)
                if img_response.status_code == 200:
                    return img_response.content
            
            return None
            
        except Exception as e:
            print(f"Error generating scene background: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def generate_item_icon(
        self, 
        description: str,
        style: str = "game icon, detailed, clean background"
    ) -> Optional[bytes]:
        """Generate an item icon based on text description
        
        Args:
            description: Text description of the item
            style: Art style for the icon (default: game icon style)
            
        Returns:
            Image bytes (PNG format) or None if generation fails
        """
        try:
            # Enhance prompt for item icon generation
            enhanced_prompt = f"{description}. {style}. Centered object, professional game asset, clear details."
            
            # Generate image using OpenAI DALL-E
            response = await self.client.images.generate(
                model="dall-e-3",
                prompt=enhanced_prompt,
                size="1024x1024",  # Square format for icons
                quality="standard",
                n=1,
            )
            
            # Get the image URL and download asynchronously
            image_url = response.data[0].url
            async with httpx.AsyncClient() as client:
                img_response = await client.get(image_url)
                if img_response.status_code == 200:
                    return img_response.content
            
            return None
            
        except Exception as e:
            print(f"Error generating item icon: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def generate_monster_portrait(
        self, 
        description: str,
        style: str = "fantasy creature art, dramatic lighting, detailed"
    ) -> Optional[bytes]:
        """Generate a monster/creature portrait based on text description
        
        Args:
            description: Text description of the monster
            style: Art style for the portrait (default: fantasy creature art)
            
        Returns:
            Image bytes (PNG format) or None if generation fails
        """
        try:
            # Enhance prompt for monster generation
            enhanced_prompt = f"{description}. {style}. Menacing pose, intricate details, professional concept art."
            
            # Generate image using OpenAI DALL-E
            response = await self.client.images.generate(
                model="dall-e-3",
                prompt=enhanced_prompt,
                size="1024x1024",  # Square format for portraits
                quality="standard",
                n=1,
            )
            
            # Get the image URL and download asynchronously
            image_url = response.data[0].url
            async with httpx.AsyncClient() as client:
                img_response = await client.get(image_url)
                if img_response.status_code == 200:
                    return img_response.content
            
            return None
            
        except Exception as e:
            print(f"Error generating monster portrait: {e}")
            import traceback
            traceback.print_exc()
            return None


# Global asset generator instance
try:
    asset_generator = AssetGenerator()
except Exception as e:
    print(f"Error initializing Asset Generator: {e}")
    asset_generator = None