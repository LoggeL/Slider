import yaml
from pathlib import Path
from typing import Dict, Any, Union
from slider.config import settings


class PromptLoader:
    def __init__(self, prompts_dir: Path = settings.prompts_dir):
        self.prompts_dir = prompts_dir
        self.prompts: Dict[str, Any] = {}
        self.load_all()

    def load_all(self):
        if not self.prompts_dir.exists():
            self.prompts_dir.mkdir(parents=True, exist_ok=True)
        for yaml_file in self.prompts_dir.glob("*.yaml"):
            with open(yaml_file, "r", encoding="utf-8") as f:
                self.prompts[yaml_file.stem] = yaml.safe_load(f)

    def get_template(
        self, category: str, template_name: str
    ) -> Union[str, Dict[str, str]]:
        category_prompts = self.prompts.get(category)
        if not category_prompts:
            raise ValueError(f"Prompt category '{category}' not found.")

        template = category_prompts.get("templates", {}).get(template_name)
        if template is None:
            template = category_prompts.get(template_name)

        if template is None:
            raise ValueError(
                f"Template '{template_name}' not found in category '{category}'."
            )

        return template

    def format_prompt(
        self, template: Union[str, Dict[str, str]], **kwargs
    ) -> Union[str, Dict[str, str]]:
        if isinstance(template, str):
            return template.format(**kwargs)
        elif isinstance(template, dict):
            return {
                k: v.format(**kwargs) if isinstance(v, str) else v
                for k, v in template.items()
            }
        return template


prompt_loader = PromptLoader()
