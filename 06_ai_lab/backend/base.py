"""Base class for every AI Lab step (backend)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from fastapi import APIRouter


class BaseStep(ABC):
    """Each Stage 3 pattern = one subclass with metadata + routes + logic."""

    id: str
    step: int
    status: str  # "ready" | "coming_soon"
    title: str
    title_ar: str
    icon: str
    project: str
    concept: str
    learn: str
    controls: list[dict[str, Any]]
    try_prompts: list[str]

    @abstractmethod
    def register_routes(self, router: APIRouter) -> None:
        """Attach this step's API endpoints to the shared router."""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "step": self.step,
            "status": self.status,
            "title": self.title,
            "title_ar": self.title_ar,
            "icon": self.icon,
            "project": self.project,
            "concept": self.concept,
            "learn": self.learn,
            "controls": self.controls,
            "try_prompts": self.try_prompts,
        }
