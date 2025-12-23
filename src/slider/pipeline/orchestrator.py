import yaml
import json
import asyncio
from pathlib import Path
from typing import List, Optional
from slider.models.profile import CompanyProfile, TargetProfile
from slider.models.slide import Slide, SlideConfig, SlideSpec
from slider.models.style import StyleGuide, StyleMode
from slider.services.slide_generator import slide_generator
from slider.services.renderer import renderer_service
from slider.services.validator import validator_service
from slider.config import settings


from slider.pipeline.tracker import GenerationTracker


class Orchestrator:
    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.slides_dir = output_dir / "slides"
        self.slides_dir.mkdir(parents=True, exist_ok=True)
        self.tracker = GenerationTracker()

    async def run(
        self,
        company_path: Path,
        target_path: Path,
        slides_config_path: Optional[Path] = None,
        style_ref_paths: Optional[List[Path]] = None,
        style_mode: StyleMode = StyleMode.HYBRID,
        generate_images: bool = False,
        max_retries: int = 3,
    ):
        self.tracker.log("init", f"Starting generation in {self.output_dir}")
        # 1. Load profiles
        self.tracker.log(
            "profiles", f"Loading profiles from {company_path} and {target_path}"
        )
        company = self._load_yaml(company_path, CompanyProfile)
        target = self._load_yaml(target_path, TargetProfile)

        # 2. Load slide config
        if slides_config_path:
            self.tracker.log(
                "config", f"Loading slide config from {slides_config_path}"
            )
            slides_config = self._load_yaml(slides_config_path, SlideConfig)
        else:
            self.tracker.log("config", "Using default slide config")
            slides_config = self._get_default_slides_config()

        self.tracker.log(
            "outline",
            "Planned slides",
            details={"slides": [s.type for s in slides_config.slides]},
        )

        # 3. Handle Style
        from slider.services.style_analyzer import style_analyzer

        self.tracker.log(
            "style",
            "Analyzing style references",
            details={"refs": [str(p) for p in (style_ref_paths or [])]},
        )
        style_guide = await style_analyzer.analyze_style(style_ref_paths or [])
        self.tracker.log("style", "Style analysis complete", details=style_guide)

        # 4. Generate slides
        generated_slides = []
        for i, spec in enumerate(slides_config.slides):
            slide = await self._generate_slide_with_retry(
                index=i + 1,
                spec=spec,
                company=company,
                target=target,
                style_guide=style_guide,
                generate_images=generate_images,
                max_retries=max_retries,
            )
            generated_slides.append(slide)

        # 5. Compile final SPA (Placeholder)
        self.tracker.log("compile", "Compiling final SPA")
        self._compile_spa(generated_slides)

        self.tracker.log("complete", "Generation finished successfully")
        self.tracker.save_log(self.output_dir / "debug_log.html")

        return generated_slides

    async def _generate_slide_with_retry(
        self,
        index: int,
        spec: SlideSpec,
        company: CompanyProfile,
        target: TargetProfile,
        style_guide: StyleGuide,
        generate_images: bool,
        max_retries: int,
    ) -> Slide:
        attempts = 0
        history = []
        feedback = ""
        html = ""
        image_path = Path()
        validation = None

        # Increase max_retries if needed (dynamic)
        current_max_retries = max_retries
        best_score = 0.0

        # Phase 1: Draft Layout & Content Generation
        while attempts < current_max_retries:
            attempts += 1
            self.tracker.log(
                "slide_gen",
                f"Generating draft for slide {index} ({spec.type}) - Attempt {attempts}",
                details={"feedback": feedback} if feedback else None,
            )

            # Note: generate_images=False for drafts
            html, prompts = await slide_generator.generate_slide_html(
                slide_type=spec.type,
                company=company,
                target=target,
                style_guide=style_guide,
                content_requirements=spec.content_requirements,
                validation_feedback=feedback,
                generate_images=False,
                history=history,
            )

            image_path = self.slides_dir / f"{index:02d}_{spec.type}_draft.png"
            html_path = self.slides_dir / f"{index:02d}_{spec.type}_draft.html"

            with open(html_path, "w", encoding="utf-8") as f:
                f.write(html)

            await renderer_service.render_html_to_png(html, image_path)

            self.tracker.log("validate", f"Validating draft {index}", prompts=prompts)

            validation = await validator_service.validate_slide(
                html=html,
                image_path=str(image_path),
                content_requirements=spec.content_requirements,
                style_guide=style_guide,
                is_draft=True,
            )

            history.append(
                {
                    "attempt": attempts,
                    "html": html,
                    "feedback": "\n".join([i.description for i in validation.issues]),
                    "score": validation.score,
                }
            )

            if validation.is_valid:
                self.tracker.log(
                    "validate", f"Draft {index} is valid", details=validation
                )
                break

            # Dynamic retry: if score is improving significantly, allow more attempts
            if validation.score > best_score + 0.1 and attempts >= current_max_retries:
                current_max_retries += 1
                self.tracker.log(
                    "retry", f"Extending retries for slide {index} due to improvement"
                )

            best_score = max(best_score, validation.score)
            feedback = "\n".join([i.description for i in validation.issues])
            self.tracker.log(
                "retry", f"Retrying draft {index} because: {feedback[:100]}..."
            )

        # Phase 2: Final Image Generation (if requested)
        if generate_images:
            self.tracker.log("image_gen", f"Generating final images for slide {index}")
            html = await slide_generator._process_images(html, style_guide)

            # Re-save and re-render final
            image_path = self.slides_dir / f"{index:02d}_{spec.type}.png"
            html_path = self.slides_dir / f"{index:02d}_{spec.type}.html"

            with open(html_path, "w", encoding="utf-8") as f:
                f.write(html)

            await renderer_service.render_html_to_png(html, image_path)

            self.tracker.log("validate", f"Final validation for slide {index}")
            validation = await validator_service.validate_slide(
                html=html,
                image_path=str(image_path),
                content_requirements=spec.content_requirements,
                style_guide=style_guide,
                is_draft=False,
            )
            self.tracker.log(
                "validate_result",
                f"Final validation result for slide {index}",
                details=validation,
            )

        return Slide(
            index=index,
            type=spec.type,
            html=html,
            image_path=str(image_path),
            attempts=attempts,
            validation_results=[validation] if validation else [],
        )

    def _load_yaml(self, path: Path, model):
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            return model(**data)

    def _get_default_slides_config(self) -> SlideConfig:
        return SlideConfig(
            width=1600,
            height=1200,
            slides=[
                SlideSpec(
                    type="title",
                    required=True,
                    content_requirements=[
                        "Company name",
                        "Logo placeholder",
                        "Target name",
                    ],
                ),
                SlideSpec(
                    type="problem",
                    required=True,
                    content_requirements=["3 key pain points", "Impact assessment"],
                ),
                SlideSpec(
                    type="solution",
                    required=True,
                    content_requirements=["Core offering", "Benefit to target"],
                ),
                SlideSpec(
                    type="market",
                    required=True,
                    content_requirements=["Market size", "Growth potential"],
                ),
                SlideSpec(
                    type="traction",
                    required=True,
                    content_requirements=["Key milestones", "Metrics"],
                ),
                SlideSpec(
                    type="team",
                    required=True,
                    content_requirements=["Core team", "Experience"],
                ),
                SlideSpec(
                    type="contact",
                    required=True,
                    content_requirements=["Contact info", "CTA"],
                ),
            ],
        )

    def _get_default_style_guide(self, company: CompanyProfile) -> StyleGuide:
        from slider.models.style import TypographySpec

        return StyleGuide(
            color_palette=[
                company.brand_colors.get("primary", "#000000"),
                company.brand_colors.get("secondary", "#ffffff"),
            ],
            typography=TypographySpec(headings_font="Inter", body_font="Inter"),
            layout_pattern="modern",
            visual_elements=["minimalist"],
            mood="professional",
        )

    def _compile_spa(self, slides: List[Slide]):
        from jinja2 import Environment, FileSystemLoader

        env = Environment(loader=FileSystemLoader(str(settings.templates_dir)))
        template = env.get_template("deck_spa.html")

        slide_data = []
        for s in slides:
            if s.image_path:
                filename = Path(s.image_path).with_suffix(".html").name
                slide_data.append({"filename": filename})

        output_html = template.render(deck_title="My Pitch Deck", slides=slide_data)

        with open(self.output_dir / "deck.html", "w", encoding="utf-8") as f:
            f.write(output_html)
