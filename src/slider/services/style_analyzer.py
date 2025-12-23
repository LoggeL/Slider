import json
from pathlib import Path
from typing import List, Optional
from slider.models.style import StyleGuide
from slider.services.llm import llm_service
from slider.prompts.loader import prompt_loader


class StyleAnalyzer:
    async def analyze_style(self, image_paths: List[Path]) -> StyleGuide:
        if not image_paths:
            # Return a default style if no images provided
            from slider.models.style import TypographySpec

            return StyleGuide(
                color_palette=["#2563eb", "#1e40af", "#f59e0b"],
                typography=TypographySpec(headings_font="Inter", body_font="Inter"),
                layout_pattern="modern",
                visual_elements=["gradients", "clean icons"],
                mood="professional",
            )

        system_prompt = prompt_loader.get_template("style_analysis", "system")
        template = prompt_loader.get_template("style_analysis", "analyze")

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": template["user"]},
        ]

        response = await llm_service.vision_completion(
            messages,
            image_paths=[str(p) for p in image_paths],
            response_format={"type": "json_object"},
        )

        try:
            data = json.loads(response)
            return StyleGuide(**data)
        except Exception as e:
            # Fallback
            from slider.models.style import TypographySpec

            return StyleGuide(
                color_palette=["#000000", "#ffffff"],
                typography=TypographySpec(headings_font="Arial", body_font="Arial"),
                layout_pattern="simple",
                visual_elements=[],
                mood="neutral",
                additional_notes=f"Analysis failed: {str(e)}",
            )


style_analyzer = StyleAnalyzer()
