import base64
from datetime import datetime
from slider.config import settings
from slider.services.llm import llm_service
from slider.prompts.loader import prompt_loader


class ImageGeneratorService:
    def __init__(self, model: str = "openai/dall-e-3"):
        self.model = model

    async def generate_image(
        self, description: str, context: str, mood: str, style_guide_str: str
    ) -> str:
        """Generates an image and returns URL."""
        # Use Pollinations AI as primary because OpenRouter is giving 403/400 errors
        import urllib.parse

        encoded_desc = urllib.parse.quote(
            f"{description} {mood} business presentation style, high quality, professional"
        )
        url = f"https://image.pollinations.ai/prompt/{encoded_desc}?width=1024&height=768&nologo=true&seed={int(datetime.now().timestamp())}"
        print(f"DEBUG: Generated image URL: {url[:60]}...")
        return url


image_generator_service = ImageGeneratorService()
