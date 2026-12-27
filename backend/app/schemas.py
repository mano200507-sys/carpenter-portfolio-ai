from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

CategoryLiteral = Literal["custom_furniture", "home_interiors", "repairs"]
CategoryFilter = Literal["all", "custom_furniture", "home_interiors", "repairs"]
ChatRole = Literal["user", "assistant"]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    db: Literal["ok"]
    version: str


class SiteConfigResponse(BaseModel):
    business_name: str
    service_area: str
    whatsapp_number: str
    phone_number: str
    languages: list[str]
    pricing_policy: str


class ProjectItem(BaseModel):
    id: str
    slug: str
    category: CategoryLiteral
    title: str
    summary: str
    location_area: str | None = None
    completion_label: str | None = None
    cover_image_url: str
    gallery_urls: list[str]
    featured: bool


class PortfolioResponse(BaseModel):
    items: list[ProjectItem]
    total: int


class ChatMessage(BaseModel):
    role: ChatRole
    content: str = Field(..., min_length=1, max_length=800)

    @field_validator("content")
    @classmethod
    def reject_blank_content(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Message content cannot be blank")
        return stripped


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128)
    language: str = Field(default="en", min_length=2, max_length=16)
    messages: list[ChatMessage] = Field(..., min_length=1, max_length=20)


class ChatResponse(BaseModel):
    reply: str
    status: Literal["qualifying", "completed"]
    handoff_ready: bool
    draft_summary: str | None = None
    whatsapp_url: str | None = None
    matched_projects: list[str] = Field(default_factory=list)
