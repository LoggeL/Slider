import httpx
import json
import base64
from typing import List, Dict, Any, Optional, Union
from slider.config import settings


class LLMService:
    def __init__(self, api_key: str = settings.openrouter_api_key):
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/opencode-slider",  # Site name for OpenRouter
        }

    async def completion(
        self,
        messages: List[Dict[str, str]],
        model: str = settings.generation_model,
        response_format: Optional[Dict[str, str]] = None,
        timeout: float = 120.0,
        **kwargs,
    ) -> str:
        payload = {"model": model, "messages": messages}
        if response_format:
            payload["response_format"] = response_format

        # Only add supported kwargs if they are provided
        if "temperature" in kwargs:
            payload["temperature"] = kwargs["temperature"]
        if "max_tokens" in kwargs:
            payload["max_tokens"] = kwargs["max_tokens"]

        async with httpx.AsyncClient(timeout=timeout) as client:
            # print(f"DEBUG: Payload for {model}: {json.dumps(payload)[:200]}...")
            response = await client.post(
                self.base_url, headers=self.headers, json=payload
            )
            response.raise_for_status()
            data = response.json()

            if "choices" not in data or not data["choices"]:
                print(f"DEBUG: OpenRouter Response Error: {json.dumps(data, indent=2)}")
                return ""

            # Check for image URL in different possible locations
            choice = data["choices"][0]
            message = choice.get("message", {})

            # Prioritize images field in message (some OpenRouter models)
            if (
                "images" in message
                and isinstance(message["images"], list)
                and message["images"]
            ):
                img_obj = message["images"][0]
                if isinstance(img_obj, dict) and "image_url" in img_obj:
                    return img_obj["image_url"].get("url", "")
                elif isinstance(img_obj, str):
                    return img_obj

            if "url" in choice:
                return choice["url"]

            if "content" in message:
                content = message["content"]
                # If there's content AND it's an image model, the image might be in the content
                # but if we have a real image field, we should have caught it above.
                if content:
                    return content

            # Some models return it in 'data' field (like OpenAI direct)
            if (
                "data" in data
                and isinstance(data["data"], list)
                and "url" in data["data"][0]
            ):
                return data["data"][0]["url"]

            return ""

    async def vision_completion(
        self,
        messages: List[Dict[str, Any]],
        image_paths: List[str],
        model: str = settings.generation_model,
        **kwargs,
    ) -> str:
        # Construct vision message
        content = []
        for msg in messages:
            if msg["role"] == "user":
                content.append({"type": "text", "text": msg["content"]})
                for path in image_paths:
                    from PIL import Image
                    import io

                    # Resize and compress image to stay under OpenRouter limits
                    with Image.open(path) as img:
                        # Convert to RGB if necessary (e.g. if PNG has alpha)
                        if img.mode in ("RGBA", "P"):
                            img = img.convert("RGB")

                        # Max 1024x1024
                        img.thumbnail((1024, 1024))

                        buffer = io.BytesIO()
                        img.save(buffer, format="JPEG", quality=80)
                        encoded_string = base64.b64encode(buffer.getvalue()).decode(
                            "utf-8"
                        )

                        content.append(
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{encoded_string}"
                                },
                            }
                        )
                msg["content"] = content
                break

        return await self.completion(messages, model=model, **kwargs)


llm_service = LLMService()
