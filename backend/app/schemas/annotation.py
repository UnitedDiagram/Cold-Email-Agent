from typing import Optional
from pydantic import BaseModel


class AnnotationCreate(BaseModel):
    section_id: Optional[str] = None
    annotation_type: str  # "comment" | "flag" | "approve_section"
    content: str
    selected_text: Optional[str] = None
    char_start: Optional[int] = None
    char_end: Optional[int] = None


class AnnotationUpdate(BaseModel):
    content: Optional[str] = None
    resolved: Optional[bool] = None


class AnnotationOut(BaseModel):
    id: str
    report_id: str
    section_id: Optional[str]
    created_by: str
    annotation_type: str
    content: str
    resolved: bool
    selected_text: Optional[str]
    char_start: Optional[int]
    char_end: Optional[int]
    created_at: str

    model_config = {"from_attributes": True}
