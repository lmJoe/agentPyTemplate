# 导入 FastAPI 的路由管理器
# APIRouter 用于将相关的 API 接口组织到同一个路由模块中
from fastapi import APIRouter

# 导入 Pydantic 数据模型基类和字段定义工具
# BaseModel：用于定义请求数据模型，并对请求参数进行校验
# Field：用于设置字段的默认值、长度限制等约束条件
from pydantic import BaseModel, Field

# 导入之前创建的 Agent MCP 全局业务服务实例
# 负责执行 Agent、查询工具、管理审批、读取资源和渲染提示词
from app.agent_mcp.service import agent_mcp_service

# 导入项目统一的 API 响应数据模型
# 用于规范所有接口的返回数据结构
from app.schemas.response import ApiResponse


# ==========================================================
# 一、创建 API 路由对象
# ==========================================================

# 创建 APIRouter 实例
# 当前模块中的所有 API 接口都注册到该路由对象中
# 后续可以通过 app.include_router(router) 注册到 FastAPI 主应用
router = APIRouter()


# ==========================================================
# 二、定义 Agent 运行接口的请求数据模型
# ==========================================================

class AgentMCPRunApiRequest(BaseModel):
    """
    Agent MCP 运行接口的请求数据模型。

    用于接收前端发送的 JSON 请求数据，
    并通过 Pydantic 对请求参数进行解析和校验。

    对应接口：
        POST /agent-mcp/run
    """

    # 用户输入的原始请求
    # ... 表示该字段为必填字段
    # min_length=1 表示字符串长度至少为 1，不能是空字符串
    user_request: str = Field(..., min_length=1)

    # 当前用户的唯一标识
    # 如果请求中没有提供该字段，则默认使用 anonymous（匿名用户）
    user_id: str = Field(default="anonymous")

    # 当前用户所属的租户 ID
    # 用于标识用户所属的企业或组织
    # 默认租户为 tenant_001
    tenant_id: str = Field(default="tenant_001")

    # 当前用户的角色
    # 用于 MCP 工具发现以及工具访问权限判断
    # 默认角色为 customer_service（客服人员）
    role: str = Field(default="customer_service")

    # 高风险工具调用相关的审批 ID
    # str | None 表示该字段可以是字符串，也可以是 None
    # 首次发起请求时通常不需要提供审批 ID
    # 后续确认操作时可以携带对应的审批 ID
    confirmed_approval_id: str | None = None


# ==========================================================
# 三、定义 MCP 提示词渲染接口的请求数据模型
# ==========================================================

class AgentMCPPromptRenderApiRequest(BaseModel):
    """
    MCP 提示词模板渲染接口的请求数据模型。

    用于接收提示词模板名称以及模板需要的动态参数。

    对应接口：
        POST /agent-mcp/prompts/render
    """

    # 提示词模板名称
    # 必填字段，字符串长度至少为 1
    # 例如：order_answer、refund_assistant
    name: str = Field(..., min_length=1)

    # 提示词模板所需要的动态参数
    # default_factory=dict 表示字段未提供时，
    # 为当前请求模型创建一个新的空字典 {}
    # 每个模型实例拥有独立的默认字典
    arguments: dict = Field(default_factory=dict)


# ==========================================================
# 四、查询 MCP 工具列表接口
# ==========================================================

# 使用 @router.get() 装饰器注册一个 HTTP GET 接口
# 接口路径：/agent-mcp/tools
# response_model 指定接口的响应数据模型
# ApiResponse[list[dict]] 表示响应中的 data 字段为字典列表
@router.get(
    "/agent-mcp/tools",
    response_model=ApiResponse[list[dict]],
)
async def list_tools(
    # 用户角色，作为 URL 查询参数传入
    # 如果未传入，则默认使用客服人员角色
    role: str = "customer_service",
) -> ApiResponse[list[dict]]:
    """
    查询指定角色可以使用的 MCP 工具列表。

    请求方式：
        GET

    请求示例：
        /agent-mcp/tools?role=customer_service

    参数：
        role：当前用户角色。

    返回：
        当前角色对应的 MCP 工具列表。
    """

    # 调用 Service 层的 list_tools() 方法
    # 根据用户角色查询对应的 MCP 工具
    # 使用统一的 ApiResponse 响应模型封装返回结果
    return ApiResponse[list[dict]](
        data=agent_mcp_service.list_tools(role)
    )


# ==========================================================
# 五、执行 Agent MCP 核心业务接口
# ==========================================================

# 注册一个 HTTP POST 接口
# 接口路径：/agent-mcp/run
# 请求体使用 AgentMCPRunApiRequest 数据模型
# 响应体使用 ApiResponse[dict] 数据模型
@router.post(
    "/agent-mcp/run",
    response_model=ApiResponse[dict],
)
async def run_agent_mcp(
    # FastAPI 自动读取 HTTP 请求体中的 JSON 数据
    # 并将其解析、校验为 AgentMCPRunApiRequest 对象
    request: AgentMCPRunApiRequest,
) -> ApiResponse[dict]:
    """
    执行一次完整的 Agent MCP 请求。

    主要业务流程：

    1. 接收用户的自然语言请求
    2. 根据用户角色发现可用的 MCP 工具
    3. 识别用户意图并选择工具
    4. 判断工具风险等级
    5. 根据需要处理人工审批
    6. 调用 MCP 工具
    7. 构建 Agent 上下文
    8. 生成最终回答
    9. 返回执行结果和执行轨迹

    请求方式：
        POST

    请求路径：
        /agent-mcp/run

    返回：
        Agent 的完整运行结果。
    """

    # 调用 Agent MCP 业务服务层的 run() 方法
    # 将前端传入的请求参数传递给 Service 层
    result = agent_mcp_service.run(
        # 用户输入的原始问题
        user_request=request.user_request,

        # 当前用户 ID
        user_id=request.user_id,

        # 当前用户所属租户 ID
        tenant_id=request.tenant_id,

        # 当前用户角色
        role=request.role,

        # 高风险工具调用相关的审批 ID
        confirmed_approval_id=request.confirmed_approval_id,
    )

    # 将 Agent 执行结果封装到统一的 API 响应模型中
    # result 已经由 Service 层转换为普通 Python 字典
    return ApiResponse[dict](
        data=result
    )


# ==========================================================
# 六、通过 MCP 工具审批接口
# ==========================================================

# 注册一个 HTTP POST 接口
# {approval_id} 表示 URL 中的动态路径参数
# 例如：/agent-mcp/approvals/approval_001/approve
@router.post(
    "/agent-mcp/approvals/{approval_id}/approve",
    response_model=ApiResponse[dict],
)
async def approve(
    # 从 URL 路径中获取审批请求 ID
    approval_id: str,
) -> ApiResponse[dict]:
    """
    通过指定的 MCP 工具审批请求。

    请求方式：
        POST

    请求示例：
        /agent-mcp/approvals/approval_001/approve

    参数：
        approval_id：需要通过的审批请求 ID。

    返回：
        审批通过后的审批记录。

    注意：
        当前接口只负责修改审批状态，
        不会自动执行对应的 MCP 工具。
    """

    # 调用 Service 层的 approve() 方法
    # 将对应审批记录的状态修改为 approved（已通过）
    # 并将更新后的审批记录封装到统一响应模型中
    return ApiResponse[dict](
        data=agent_mcp_service.approve(approval_id)
    )


# ==========================================================
# 七、拒绝 MCP 工具审批接口
# ==========================================================

# 注册一个 HTTP POST 接口
# 用于拒绝指定的高风险工具审批请求
@router.post(
    "/agent-mcp/approvals/{approval_id}/reject",
    response_model=ApiResponse[dict],
)
async def reject(
    # 从 URL 路径中获取需要拒绝的审批请求 ID
    approval_id: str,
) -> ApiResponse[dict]:
    """
    拒绝指定的 MCP 工具审批请求。

    请求方式：
        POST

    请求示例：
        /agent-mcp/approvals/approval_001/reject

    参数：
        approval_id：需要拒绝的审批请求 ID。

    返回：
        审批拒绝后的审批记录。
    """

    # 调用 Service 层的 reject() 方法
    # 将对应审批记录的状态修改为 rejected（已拒绝）
    # 返回更新后的审批记录
    return ApiResponse[dict](
        data=agent_mcp_service.reject(approval_id)
    )


# ==========================================================
# 八、查询 MCP 审批记录列表接口
# ==========================================================

# 注册一个 HTTP GET 接口
# 接口路径：/agent-mcp/approvals
# 返回的数据类型为多个审批记录组成的列表
@router.get(
    "/agent-mcp/approvals",
    response_model=ApiResponse[list[dict]],
)
async def list_approvals() -> ApiResponse[list[dict]]:
    """
    查询当前审批管理器中的所有审批记录。

    请求方式：
        GET

    请求路径：
        /agent-mcp/approvals

    返回：
        所有审批记录，包括：
        1. pending：待审批
        2. approved：已通过
        3. rejected：已拒绝

    注意：
        当前实现没有根据用户、租户以及审批状态进行过滤。
    """

    # 调用 Service 层的 list_approvals() 方法
    # 获取审批管理器中保存的所有审批记录
    # 使用统一的 API 响应模型封装结果
    return ApiResponse[list[dict]](
        data=agent_mcp_service.list_approvals()
    )


# ==========================================================
# 九、读取 MCP 资源接口
# ==========================================================

# 注册一个 HTTP GET 接口
# 接口路径：/agent-mcp/resources/read
# 用于读取 MCP 客户端提供的资源数据
@router.get(
    "/agent-mcp/resources/read",
    response_model=ApiResponse[dict],
)
async def read_resource(
    # MCP 资源的统一资源标识符（URI）
    # 必填查询参数，用于指定需要读取的资源
    uri: str,

    # 当前用户角色
    # 作为可选查询参数传入，默认角色为客服人员
    role: str = "customer_service",
) -> ApiResponse[dict]:
    """
    根据资源 URI 读取指定的 MCP Resource。

    MCP Resource 可以用于提供企业内部的各种数据资源，
    例如企业制度、退款政策、业务文档和知识库内容等。

    请求方式：
        GET

    请求示例：
        /agent-mcp/resources/read?uri=enterprise://policies/refund

    参数：
        uri：需要读取的资源标识符。
        role：当前用户角色。

    返回：
        MCP 客户端读取到的资源数据。
    """

    # 调用 Service 层的 read_resource() 方法
    # 将资源 URI 和用户角色传递给 MCP 客户端
    # 具体的资源读取及权限判断逻辑由底层组件负责
    return ApiResponse[dict](
        data=agent_mcp_service.read_resource(
            # 指定需要读取的资源
            uri=uri,

            # 指定当前用户的角色
            role=role,
        )
    )


# ==========================================================
# 十、渲染 MCP 提示词模板接口
# ==========================================================

# 注册一个 HTTP POST 接口
# 接口路径：/agent-mcp/prompts/render
# 用于根据模板名称和动态参数生成完整的提示词
@router.post(
    "/agent-mcp/prompts/render",
    response_model=ApiResponse[dict],
)
async def render_prompt(
    # FastAPI 自动将请求体中的 JSON 数据
    # 解析为 AgentMCPPromptRenderApiRequest 对象
    request: AgentMCPPromptRenderApiRequest,
) -> ApiResponse[dict]:
    """
    渲染指定的 MCP 提示词模板。

    根据前端提供的提示词模板名称以及动态参数，
    生成完整的提示词文本。

    请求方式：
        POST

    请求路径：
        /agent-mcp/prompts/render

    请求参数：
        name：提示词模板名称。
        arguments：提示词模板需要的动态参数。

    返回：
        name：提示词模板名称。
        prompt：渲染完成的提示词内容。
    """

    # 调用 Service 层的 render_prompt() 方法
    # 根据模板名称查找对应的提示词模板
    # 并使用 arguments 中的动态参数填充模板
    prompt = agent_mcp_service.render_prompt(
        # 提示词模板名称
        name=request.name,

        # 提示词模板的动态参数
        arguments=request.arguments,
    )

    # Service 层返回的是字符串类型的提示词
    # 此处将模板名称和提示词内容组合成字典
    # 再使用统一的 API 响应模型进行封装
    return ApiResponse[dict](
        data={
            # 原始提示词模板名称
            "name": request.name,

            # 渲染完成后的完整提示词内容
            "prompt": prompt,
        }
    )