from fastapi import APIRouter
from pydantic import BaseModel, Field

# 导入之前定义的数据分析服务实例
from app.data_analysis_multi_agent.service import (
    data_analysis_multi_agent_service,
)

# 导入项目统一的 API 响应结构
from app.schemas.response import ApiResponse


# 创建路由对象，之后需要将它注册到 FastAPI 应用中
router = APIRouter()


class DataAnalysisRunApiRequest(BaseModel):
    """使用示例数据运行分析时的请求参数。"""

    # 必填字符串，长度至少为 1
    user_goal: str = Field(..., min_length=1)

    # 是否使用示例数据，默认为 True
    use_sample_data: bool = True

    # 是否启用报告审核，默认为 True
    enable_review: bool = True


class DataAnalysisRunWithCsvApiRequest(BaseModel):
    """使用用户提供的 CSV 文本运行分析时的请求参数。"""

    # 必填的分析目标
    user_goal: str = Field(..., min_length=1)

    # 必填的 CSV 文本，长度至少为 1
    csv_text: str = Field(..., min_length=1)

    # 是否启用报告审核
    enable_review: bool = True


@router.get(
    "/data-analysis-agent/sample-csv",
    response_model=ApiResponse[dict],
)
async def sample_csv() -> ApiResponse[dict]:
    """获取示例 CSV 的文件路径和文本内容。"""

    return ApiResponse[dict](
        data=data_analysis_multi_agent_service.get_sample_csv()
    )


@router.post(
    "/data-analysis-agent/run",
    response_model=ApiResponse[dict],
)
async def run_with_sample(
    request: DataAnalysisRunApiRequest,
) -> ApiResponse[dict]:
    """使用示例数据运行分析任务。"""

    return ApiResponse[dict](
        data=data_analysis_multi_agent_service.run(
            user_goal=request.user_goal,
            use_sample_data=request.use_sample_data,
            enable_review=request.enable_review,
        )
    )


@router.post(
    "/data-analysis-agent/run-with-csv",
    response_model=ApiResponse[dict],
)
async def run_with_csv(
    request: DataAnalysisRunWithCsvApiRequest,
) -> ApiResponse[dict]:
    """使用请求中提供的 CSV 文本运行分析任务。"""

    return ApiResponse[dict](
        data=data_analysis_multi_agent_service.run(
            user_goal=request.user_goal,
            csv_text=request.csv_text,

            # 使用用户提供的 CSV，不回退到示例数据
            use_sample_data=False,

            enable_review=request.enable_review,
        )
    )


@router.get(
    "/data-analysis-agent/health",
    response_model=ApiResponse[dict],
)
async def health() -> ApiResponse[dict]:
    """返回一个简单的服务状态响应。"""

    return ApiResponse[dict](
        data={
            "status": "ok",
            "service": "AI Data Analysis Multi-Agent",
        }
    )