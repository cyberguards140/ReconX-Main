from datetime import datetime

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=10_000)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=10_000)
    status: str | None = None


class ProjectRead(BaseModel):
    id: str
    name: str
    description: str | None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TargetCreate(BaseModel):
    value: str = Field(min_length=1, max_length=2048)
    target_type: str | None = None
    in_scope: bool = True
    is_scope_rule: bool = False


class TargetUpdate(BaseModel):
    in_scope: bool | None = None


class TargetRead(BaseModel):
    id: str
    project_id: str
    value: str
    target_type: str
    normalized_value: str
    in_scope: bool
    is_scope_rule: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ScanCreate(BaseModel):
    project_id: str = Field(..., max_length=128)
    target_ids: list[str] = Field(..., min_length=1, max_length=1000)
    profile: str = Field(default="basic", max_length=64)


class JobRead(BaseModel):
    id: str
    scan_id: str
    tool_id: str
    status: str
    priority: int
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    exit_code: int | None
    error: str | None
    execution_mode: str = "native"
    capability_level: str = "full"
    fallback_reason: str | None = None

    model_config = {"from_attributes": True}


class ScanRead(BaseModel):
    id: str
    project_id: str
    profile: str
    status: str
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    error: str | None
    target_ids: list[str]
    execution_mode: str = "native"
    capability_level: str = "full"
    fallback_reason: str | None = None

    model_config = {"from_attributes": True}
