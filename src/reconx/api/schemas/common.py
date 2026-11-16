from typing import Any

from pydantic import BaseModel, Field


class StandardResponse(BaseModel):
    success: bool
    message: str
    data: Any = {}
    errors: list[str] = []


class ScanRequest(BaseModel):
    target: str = Field(..., examples=["example.com"], description="The target to scan")
    workflow: str = Field(..., examples=["passive"], description="The workflow name to run")
    options: dict[str, Any] | None = Field(default_factory=dict, description="Additional options")
