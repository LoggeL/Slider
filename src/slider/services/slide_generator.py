import re
import asyncio
from typing import List, Dict, Any, Optional
from slider.models.profile import CompanyProfile, TargetProfile
from slider.models.style import StyleGuide
from slider.services.llm import llm_service
from slider.services.image_generator import image_generator_service
from slider.prompts.loader import prompt_loader


class SlideGenerator:
    def __init__(self, width: int = 1600, height: int = 1200):
        self.width = width
        self.height = height

    async def generate_slide_html(
        self,
        slide_type: str,
        company: CompanyProfile,
        target: TargetProfile,
        style_guide: StyleGuide,
        content_requirements: List[str],
        validation_feedback: str = "",
        generate_images: bool = False,
        history: Optional[List[Dict[str, Any]]] = None,
    ) -> tuple[str, dict]:
        style_instructions = f"""
        ## Style Guide
        Colors: {style_guide.color_palette}
        Typography: {style_guide.typography}
        Layout: {style_guide.layout_pattern}
        Mood: {style_guide.mood}
        """

        system_prompt = prompt_loader.get_template("slide_generation", "system")
        system_prompt = prompt_loader.format_prompt(
            system_prompt,
            width=self.width,
            height=self.height,
            style_instructions=style_instructions,
        )

        history_context = ""
        if history:
            history_context = "\n## Attempt History\n"
            for i, h in enumerate(history):
                history_context += f"### Attempt {i + 1} Failed\n"
                history_context += f"Feedback: {h['feedback']}\n"

        template = prompt_loader.get_template("slide_generation", slide_type)
        formatted_template = prompt_loader.format_prompt(
            template,
            company_name=company.name,
            company_tagline=company.tagline,
            brand_colors=company.brand_colors,
            target_company_name=target.company_name,
            pain_points=", ".join(target.pain_points),
            services=", ".join([s.name for s in company.services]),
            content_requirements="\n".join([f"- {r}" for r in content_requirements]),
            validation_feedback=f"\n## Previous Feedback\n{validation_feedback}"
            if validation_feedback
            else "",
            history=history_context,
        )

        user_prompt = ""
        if isinstance(formatted_template, dict):
            user_prompt = formatted_template.get("user", "")
        elif isinstance(formatted_template, str):
            user_prompt = formatted_template

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        html = await llm_service.completion(messages)

        prompts = {"system": system_prompt, "user": user_prompt}

        # Strip markdown code blocks if present
        if "```html" in html:
            html = html.split("```html")[1].split("```")[0].strip()
        elif "```" in html:
            html = html.split("```")[1].split("```")[0].strip()

        if generate_images:
            html = await self._process_images(html, style_guide)

        return html, prompts

    async def _process_images(self, html: str, style_guide: StyleGuide) -> str:
        # Placeholder pattern: support both {{IMAGE: ...}} and {IMAGE: ...}
        pattern = r"\{+IMAGE:\s*(.*?),\s*aspect_ratio:\s*(.*?)\}+"
        matches = re.findall(pattern, html)

        if not matches:
            return html

        style_guide_str = str(style_guide.dict())

        # Generate images sequentially to avoid 400 Bad Request/Concurrency issues
        for description, aspect_ratio in matches:
            img_data = await image_generator_service.generate_image(
                description=description,
                context="A slide for a business pitch deck",
                mood=style_guide.mood,
                style_guide_str=style_guide_str,
            )

            desc_esc = re.escape(description)
            ar_esc = re.escape(aspect_ratio)
            placeholder_pattern = (
                r"\{+IMAGE:\s*" + desc_esc + r",\s*aspect_ratio:\s*" + ar_esc + r"\}+"
            )

            # Ensure img_data is a clean URL or base64
            if isinstance(img_data, str):
                # Handle markdown images
                if "![" in img_data and "](" in img_data:
                    parts = img_data.split("](")
                    if len(parts) > 1:
                        img_data = parts[1].split(")")[0]

                # Handle plain URLs with extra text
                if "http" in img_data:
                    url_match = re.search(r"https?://\S+", img_data)
                    if url_match:
                        img_data = (
                            url_match.group(0).rstrip(".)").rstrip('"').rstrip("'")
                        )

            img_tag = (
                '<img src="'
                + str(img_data)
                + '" alt="'
                + str(description)
                + '" style="max-width: 100%; height: auto; display: block; border-radius: 8px;">'
            )
            html = re.sub(placeholder_pattern, img_tag, html)

        return html


slide_generator = SlideGenerator()
