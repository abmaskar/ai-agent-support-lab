"""Central registry — wires all step classes to the API."""

from __future__ import annotations

from fastapi import APIRouter

from backend.steps import ALL_STEPS


def get_features() -> list[dict]:
    return [s.to_dict() for s in ALL_STEPS]


def get_ready_step() -> int:
    return max((s.step for s in ALL_STEPS if s.status == "ready"), default=1)


def register_all_routes(router: APIRouter) -> None:
    for step in ALL_STEPS:
        step.register_routes(router)
