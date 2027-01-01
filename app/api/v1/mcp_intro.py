# 导入 FastAPI 路由管理器，用于定义和管理 HTTP 接口
from fastapi import APIRouter

# 导入 Pydantic 数据模型和字段配置工具，用于请求参数校验
from pydantic import BaseModel, Field

# 导入上一段代码中创建的 MCP 业务服务实例
from app.mcp_intro.service import mcp_intro_service

# 导入项目中统一定义的 API 响应模型
from app.schemas.response import ApiResponse


# 创建路由实例，用于注册和管理当前模块下的所有接口
router = APIRouter()

# 这段代码使用 FastAPI 实现 MCP 教学项目的 HTTP 接口层（Router），将上一段代码中 MCPIntroService 提供的业务功能暴露为 HTTP 接口，方便前端或其他应用调用。


# ========================================================
# 1. 定义工具调用请求模型
# ========================================================

class MCPToolCallApiRequest(BaseModel):

    # 工具名称，例如 query_order
    # ... 表示必填字段，min_length=1 表示字符串长度至少为 1
    name: str = Field(..., min_length=1)

    # 工具调用参数，例如 {"order_id": "10001"}
    # default_factory=dict 表示未传入参数时创建一个新的空字典
    arguments: dict = Field(default_factory=dict)

    # 是否已经人工确认，默认为 False
    # 用于向服务器传递高风险操作的确认标记
    confirmed: bool = False


# ========================================================
# 2. 定义 Host Agent 运行请求模型
# ========================================================

class MCPHostRunApiRequest(BaseModel):

    # 用户输入的自然语言请求，必填且长度至少为 1
    # 例如 "帮我查询订单10001的物流信息"
    user_request: str = Field(..., min_length=1)


# ========================================================
# 3. 演示不使用 MCP 时存在的问题
# ========================================================

# 注册 GET 请求接口
@router.get(
    "/mcp-intro/without-mcp",         # 接口访问路径
    response_model=ApiResponse[dict],  # 定义响应数据结构
)
async def without_mcp(
    order_id: str = "10001",  # URL 查询参数，默认订单号为 10001
) -> ApiResponse[dict]:

    # 调用业务服务层，演示不同平台重复封装订单接口的问题
    # 使用 ApiResponse 统一封装返回结果
    return ApiResponse[dict](
        data=mcp_intro_service.show_without_mcp_problem(
            order_id=order_id
        )
    )


# ========================================================
# 4. 获取 MCP 服务器能力清单
# ========================================================

@router.get(
    "/mcp-intro/manifest",
    response_model=ApiResponse[dict],
)
async def manifest() -> ApiResponse[dict]:

    # 获取服务器的完整能力清单
    # 包括服务器基本信息、工具列表、资源列表和提示词列表
    return ApiResponse[dict](
        data=mcp_intro_service.get_manifest()
    )


# ========================================================
# 5. 获取 MCP 工具列表
# ========================================================

@router.get(
    "/mcp-intro/tools",

    # 返回数据为列表，列表中的每个元素都是字典
    response_model=ApiResponse[list[dict]],
)
async def list_tools() -> ApiResponse[list[dict]]:

    # 调用业务服务层，获取所有已注册工具的基本信息
    return ApiResponse[list[dict]](
        data=mcp_intro_service.list_tools()
    )


# ========================================================
# 6. 调用指定的 MCP 工具
# ========================================================

# 注册 POST 请求接口，通过请求体接收工具调用参数
@router.post(
    "/mcp-intro/tools/call",
    response_model=ApiResponse[dict],
)
async def call_tool(
    # FastAPI 自动解析 JSON 请求体
    # 并通过 MCPToolCallApiRequest 模型进行参数校验
    request: MCPToolCallApiRequest,
) -> ApiResponse[dict]:

    # 从请求对象中获取参数，调用业务服务层执行工具
    result = mcp_intro_service.call_tool(
        name=request.name,            # 工具名称
        arguments=request.arguments,  # 工具参数
        confirmed=request.confirmed,  # 是否确认执行高风险操作
    )

    # 将工具执行结果封装成统一的 API 响应格式
    return ApiResponse[dict](
        data=result
    )


# ========================================================
# 7. 获取 MCP 资源列表
# ========================================================

@router.get(
    "/mcp-intro/resources",
    response_model=ApiResponse[list[dict]],
)
async def list_resources() -> ApiResponse[list[dict]]:

    # 获取服务器提供的所有资源基本信息
    # 包括资源 URI、名称、描述和内容格式
    return ApiResponse[list[dict]](
        data=mcp_intro_service.list_resources()
    )


# ========================================================
# 8. 读取指定的 MCP 资源
# ========================================================

@router.get(
    "/mcp-intro/resources/read",
    response_model=ApiResponse[dict],
)
async def read_resource(
    uri: str,  # 必填的 URL 查询参数，例如 kb://refund-policy
) -> ApiResponse[dict]:

    # 根据 URI 查询指定资源，返回包含正文的完整资源信息
    return ApiResponse[dict](
        data=mcp_intro_service.read_resource(uri)
    )


# ========================================================
# 9. 运行 MCP Host Agent
# ========================================================

@router.post(
    "/mcp-intro/host/run",
    response_model=ApiResponse[dict],
)
async def run_host(
    # 接收并校验用户提交的 JSON 请求体
    request: MCPHostRunApiRequest,
) -> ApiResponse[dict]:

    # 将用户的自然语言请求传递给 Host Agent
    # 由 Host Agent 自动选择工具、调用工具并生成最终回答
    return ApiResponse[dict](
        data=mcp_intro_service.run_host_agent(
            request.user_request
        )
    )