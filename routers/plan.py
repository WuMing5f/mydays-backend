"""AI 规划接口 — 核心功能"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from services.planner import generate_plan

router = APIRouter(prefix="/api", tags=["plan"])


class PlanRequest(BaseModel):
    raw_input: str
    existing_tasks: list = []
    existing_events: list = []
    goals: list = []
    user_prefs: str = ""


class PlanResponse(BaseModel):
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None
    tokens_used: int = 0


@router.post("/plan", response_model=PlanResponse)
async def create_plan(req: PlanRequest):
    if not req.raw_input.strip():
        return PlanResponse(success=False, error="请描述你今天的情况")

    result = await generate_plan(
        raw_input=req.raw_input,
        existing_tasks=req.existing_tasks,
        existing_events=req.existing_events,
        goals=req.goals,
        user_prefs=req.user_prefs,
    )

    if result.get("error"):
        return PlanResponse(success=False, error=result["error"])

    return PlanResponse(
        success=True,
        data=result.get("parsed", {}),
        tokens_used=result.get("tokens_used", 0),
    )
