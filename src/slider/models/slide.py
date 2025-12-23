from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class SlideSpec(BaseModel):
    type: str
    required: bool = True
    content_requirements: List[str] = Field(default_factory=list)
    repeat_for: Optional[str] = None
    max_items_per_slide: Optional[int] = None
    filter: Optional[str] = None
    max_slides: Optional[int] = None


class SlideConfig(BaseModel):
    width: int = 1600
    height: int = 1200
    slides: List[SlideSpec]


class ValidationIssue(BaseModel):
    type: str  # "content", "visual", "style", "readability"
    description: str
    severity: str  # "low", "medium", "high"


class ValidationResult(BaseModel):
    is_valid: bool
    score: float  # 0 to 1
    issues: List[ValidationIssue] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)


class Slide(BaseModel):
    index: int
    type: str
    html: str
    image_path: Optional[str] = None
    validation_results: List[ValidationResult] = Field(default_factory=list)
    attempts: int = 1
