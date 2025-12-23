import json
from slider.models.slide import ValidationResult, ValidationIssue
from slider.services.llm import llm_service
from slider.prompts.loader import prompt_loader
from slider.models.style import StyleGuide


class ValidatorService:
    async def validate_slide(
        self,
        html: str,
        image_path: str,
        content_requirements: list[str],
        style_guide: StyleGuide,
        is_draft: bool = False,
    ) -> ValidationResult:
        system_prompt = prompt_loader.get_template("validation", "system")
        template = prompt_loader.get_template("validation", "default")

        validation_mode_instruction = (
            "This is a DRAFT slide. It contains {{IMAGE: ...}} placeholders. "
            "DO NOT penalize the slide for having unrendered images or text placeholders. "
            "Focus on layout, content, and style."
            if is_draft
            else "This is a FINAL slide. All images must be rendered. Penalize any remaining {{IMAGE: ...}} placeholders."
        )

        user_template = template["user"] if isinstance(template, dict) else template
        if isinstance(template, dict):
            user_template = template.get("user", "")
        else:
            user_template = template

        user_prompt = prompt_loader.format_prompt(
            user_template,
            content_requirements="\n".join([f"- {r}" for r in content_requirements]),
            style_guide=str(style_guide.dict()),
            html=html,
            validation_mode_instruction=validation_mode_instruction,
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        response = await llm_service.vision_completion(
            messages, image_paths=[image_path], response_format={"type": "json_object"}
        )

        try:
            # Try to extract JSON if it's wrapped in text or markdown
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "{" in response and "}" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                response = response[start:end]

            data = json.loads(response)
            return ValidationResult(**data)
        except Exception as e:
            # Fallback for parsing errors
            return ValidationResult(
                is_valid=False,
                score=0,
                issues=[
                    ValidationIssue(
                        type="visual",
                        description=f"Failed to parse validation response: {str(e)}",
                        severity="high",
                    )
                ],
            )


validator_service = ValidatorService()
