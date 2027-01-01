from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.multi_agent_patterns.service import multi_agent_patterns_service
from app.schemas.response import ApiResponse

# 实现 FastAPI Router

router = APIRouter()


class PatternRecommendApiRequest(BaseModel):
    user_goal: str = Field(..., min_length=1)


class PatternRunApiRequest(BaseModel):
    pattern: str = Field(..., min_length=1)
    user_goal: str = Field(..., min_length=1)


class PatternCompareApiRequest(BaseModel):
    user_goal: str = Field(..., min_length=1)


@router.post(
    "/multi-agent-patterns/recommend",
    response_model=ApiResponse[dict],
)
async def recommend_pattern(
    request: PatternRecommendApiRequest,
) -> ApiResponse[dict]:
    return ApiResponse[dict](
        data=multi_agent_patterns_service.recommend(
            request.user_goal
        )
    )


@router.post(
    "/multi-agent-patterns/run",
    response_model=ApiResponse[dict],
)
async def run_pattern(
    request: PatternRunApiRequest,
) -> ApiResponse[dict]:
    return ApiResponse[dict](
        data=multi_agent_patterns_service.run_pattern(
            pattern=request.pattern,
            user_goal=request.user_goal,
        )
    )


@router.post(
    "/multi-agent-patterns/compare",
    response_model=ApiResponse[dict],
)
async def compare_patterns(
    request: PatternCompareApiRequest,
) -> ApiResponse[dict]:
    return ApiResponse[dict](
        data=multi_agent_patterns_service.compare_all(
            request.user_goal
        )
    )


@router.get(
    "/multi-agent-patterns/health",
    response_model=ApiResponse[dict],
)
async def health() -> ApiResponse[dict]:
    return ApiResponse[dict](
        data={
            "status": "ok",
            "service": "Multi-Agent Patterns",
        }
    )