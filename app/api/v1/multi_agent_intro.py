# APIRouter 用于将相关接口组织在一起。
# 后续需要将 router 注册到 FastAPI 应用或上级路由。
from fastapi import APIRouter

# BaseModel 用于定义和校验请求数据。
# Field 用于为字段添加校验条件。
from pydantic import BaseModel, Field

# 导入之前创建的多智能体服务实例。
from app.multi_agent_intro.service import multi_agent_intro_service

# 导入项目统一的 API 响应模型。
from app.schemas.response import ApiResponse


# 创建路由对象，下面定义的接口都注册在这个对象上。
router = APIRouter()


class MultiAgentIntroRunApiRequest(BaseModel):
    """
    运行多智能体流程时使用的请求体。

    FastAPI 会读取 POST 请求中的 JSON，
    并使用这个模型进行解析和校验。
    """

    # 用户目标是必填字符串，长度至少为 1。
    # Field(...) 中的 ... 表示该字段没有默认值，必须提供。
    user_goal: str = Field(..., min_length=1)

    # 是否启用审核，调用方省略时默认启用。
    enable_review: bool = True


@router.get(
    "/multi-agent-intro/single-agent-problem",
    # 声明并校验接口返回的数据结构。
    response_model=ApiResponse[dict],
)
async def single_agent_problem() -> ApiResponse[dict]:
    """
    获取单智能体问题和多智能体角色分工的教学说明。
    """

    # 调用服务方法，取得说明字典。
    # 再将字典放入统一响应模型的 data 字段。
    return ApiResponse[dict](
        data=multi_agent_intro_service.explain_single_agent_problem()
    )


@router.post(
    "/multi-agent-intro/run",
    response_model=ApiResponse[dict],
)
async def run_multi_agent_intro(
    # FastAPI 根据这个 Pydantic 模型读取并校验 JSON 请求体。
    request: MultiAgentIntroRunApiRequest,
) -> ApiResponse[dict]:
    """
    根据用户目标启动一次多智能体流程。

    返回的 data 包含最终回答、任务状态、
    智能体执行结果、审核结果和执行轨迹。
    """

    # 将请求中的字段传给服务层。
    # 服务层负责构造内部请求并调用 Supervisor。
    return ApiResponse[dict](
        data=multi_agent_intro_service.run(
            user_goal=request.user_goal,
            enable_review=request.enable_review,
        )
    )


@router.get(
    "/multi-agent-intro/health",
    response_model=ApiResponse[dict],
)
async def health() -> ApiResponse[dict]:
    """
    返回这个模块的简单状态信息。
    """

    return ApiResponse[dict](
        data={
            "status": "ok",
            "service": "Multi-Agent Intro",
        }
    )