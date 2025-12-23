from enum import Enum
from typing import List, Optional
from pydantic import BaseModel


class StyleMode(str, Enum):
    EXTRACT = "extract"
    REFERENCE = "reference"
    HYBRID = "hybrid"


class TypographySpec(BaseModel):
    headings_font: str
    body_font: str
    base_size: int = 24


class StyleGuide(BaseModel):
    color_palette: List[str]
    typography: TypographySpec
    layout_pattern: str  # "centered", "grid", "asymmetric"
    visual_elements: List[str]
    mood: str
    additional_notes: Optional[str] = None
