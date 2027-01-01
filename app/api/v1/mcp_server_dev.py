# ============================================================
# 1. 导入相关依赖
# ============================================================

# APIRouter 是 FastAPI 提供的路由管理类
# 用于将相关的 API 接口组织在同一个路由模块中
# 方便项目进行模块化开发和维护
from fastapi import APIRouter

# BaseModel：Pydantic 数据模型基类
# 用于定义请求参数的数据结构，并进行数据类型校验
#
# Field：用于设置字段的默认值、校验规则、描述等信息
from pydantic import BaseModel, Field

# 导入上一层代码中已经创建好的 MCP 服务实例
#
# mcp_server_dev_service 负责：
# 1. 获取工具列表
# 2. 调用工具
# 3. 获取资源列表
# 4. 读取资源内容
# 5. 获取提示词模板
# 6. 渲染提示词
# 7. 获取调用日志
from app.mcp_server_dev.service import mcp_server_dev_service

# 导入项目自定义的统一 API 响应模型
#
# 用于统一封装接口返回的数据格式
# 例如统一返回 code、message、data 等字段
# 具体字段以项目中的 ApiResponse 定义为准
from app.schemas.response import ApiResponse


# ============================================================
# 2. 创建 FastAPI 路由实例
# ============================================================

# 创建一个 APIRouter 路由对象
#
# 后续接口通过以下装饰器注册：
# @router.get()    注册 GET 请求接口
# @router.post()   注册 POST 请求接口
#
# 最后需要在 FastAPI 应用中通过 include_router() 挂载路由
router = APIRouter()


# ============================================================
# 3. 定义 MCP 工具调用请求数据模型
# ============================================================

# 继承 Pydantic 的 BaseModel
# 用于定义调用 MCP 工具时，前端需要提交的数据结构
#
# FastAPI 会自动将请求体中的 JSON 数据解析为该模型对象
# 并根据字段定义完成参数校验
class MCPServerToolCallApiRequest(BaseModel):

    # --------------------------------------------------------
    # 工具名称
    # --------------------------------------------------------

    # str 表示字符串类型
    # ... 表示该字段为必填字段
    # min_length=1 表示字符串长度不能小于1
    #
    # 例如：
    # query_order_status：查询订单状态
    # search_enterprise_policy：搜索企业规则
    # query_customer_profile：查询客户信息
    # refund_order：发起订单退款
    tool_name: str = Field(..., min_length=1)

    # --------------------------------------------------------
    # 工具调用参数
    # --------------------------------------------------------

    # dict 表示字典类型
    #
    # default_factory=dict 表示：
    # 如果前端没有传入 arguments
    # 则为当前请求创建一个新的空字典 {}
    #
    # 不同工具需要传递不同的参数
    #
    # 查询订单示例：
    # {"order_id": "10001"}
    #
    # 搜索企业规则示例：
    # {"query": "退款规则"}
    #
    # 申请退款示例：
    # {"order_id": "10001", "reason": "商品质量问题"}
    arguments: dict = Field(default_factory=dict)

    # --------------------------------------------------------
    # 当前用户角色
    # --------------------------------------------------------

    # 默认角色为 customer_service（客服）
    #
    # customer_service：客服角色
    # admin：管理员角色
    #
    # 该参数会传递给 Registry 层进行角色权限检查
    # 当前接口允许请求方直接传入角色，适用于开发测试
    role: str = Field(default="customer_service")

    # --------------------------------------------------------
    # 当前用户 ID
    # --------------------------------------------------------

    # 默认值 anonymous 表示匿名用户
    # 用于记录是哪一个用户调用了工具
    user_id: str = Field(default="anonymous")

    # --------------------------------------------------------
    # 当前租户 ID
    # --------------------------------------------------------

    # 默认租户为 tenant_001
    # 用于标识当前请求所属的企业或组织
    # 当前 Registry 主要将其用于日志记录
    tenant_id: str = Field(default="tenant_001")

    # --------------------------------------------------------
    # 高风险操作确认状态
    # --------------------------------------------------------

    # bool 表示布尔类型
    #
    # False：尚未确认
    # True：已经确认
    #
    # 默认值为 False
    #
    # 例如 refund_order 属于高风险工具
    # Registry 层会检查该确认状态
    confirmed: bool = False


# ============================================================
# 4. 定义 MCP 提示词渲染请求数据模型
# ============================================================

# 用于接收前端提交的提示词模板名称和模板参数
class MCPPromptRenderApiRequest(BaseModel):

    # --------------------------------------------------------
    # 提示词模板名称
    # --------------------------------------------------------

    # 必填字段，字符串长度至少为1
    #
    # 当前支持：
    # customer_service_reply：客服回复模板
    # refund_review_prompt：退款审核模板
    name: str = Field(..., min_length=1)

    # --------------------------------------------------------
    # 提示词模板参数
    # --------------------------------------------------------

    # 如果没有传入参数，则默认创建一个空字典
    #
    # 客服回复模板参数示例：
    # {
    #     "question": "我的订单什么时候到？",
    #     "context": "订单已经发货，预计明天送达。"
    # }
    #
    # 退款审核模板参数示例：
    # {
    #     "order_info": "订单10001，待发货",
    #     "policy": "未发货订单允许申请退款"
    # }
    arguments: dict = Field(default_factory=dict)


# ============================================================
# 5. API 接口一：获取 MCP 工具列表
# ============================================================

# 注册一个 GET 请求接口
@router.get(

    # 接口访问路径
    # GET /mcp-server-dev/tools
    "/mcp-server-dev/tools",

    # 定义接口的响应数据模型
    #
    # ApiResponse 表示使用项目统一响应格式
    # list[dict] 表示 data 字段预期为字典列表
    #
    # FastAPI 会根据该模型进行响应数据校验和序列化
    # 同时生成 OpenAPI 接口文档
    response_model=ApiResponse[list[dict]],
)
async def list_tools(

    # 查询参数 Query Parameter
    #
    # 当前用户角色，默认值为 customer_service
    #
    # 请求示例：
    # GET /mcp-server-dev/tools
    # GET /mcp-server-dev/tools?role=admin
    role: str = "customer_service",

) -> ApiResponse[list[dict]]:
    """
    获取当前角色可以使用的 MCP 工具列表。
    """

    # 调用 Service 层的 list_tools() 方法
    # Service 层继续调用 Registry 层
    # Registry 根据角色过滤没有权限的工具
    #
    # 最后使用 ApiResponse 对返回的数据进行统一封装
    return ApiResponse[list[dict]](

        # 将工具列表存放在响应对象的 data 字段中
        data=mcp_server_dev_service.list_tools(role)
    )


# ============================================================
# 6. API 接口二：调用 MCP 工具
# ============================================================

# 注册一个 POST 请求接口
@router.post(

    # 接口访问路径
    # POST /mcp-server-dev/tools/call
    "/mcp-server-dev/tools/call",

    # 定义响应数据模型
    # data 字段预期返回一个字典
    response_model=ApiResponse[dict],
)
async def call_tool(

    # 接收 HTTP 请求体中的 JSON 数据
    #
    # FastAPI 会自动使用 MCPServerToolCallApiRequest
    # 对请求参数进行解析和校验
    #
    # 校验成功后，request 就是一个 Pydantic 模型实例
    request: MCPServerToolCallApiRequest,

) -> ApiResponse[dict]:
    """
    根据工具名称和参数调用指定的 MCP 工具。
    """

    # 使用统一响应模型封装工具调用结果
    return ApiResponse[dict](

        # 调用 Service 层的 call_tool() 方法
        data=mcp_server_dev_service.call_tool(

            # 从请求模型中获取工具名称
            tool_name=request.tool_name,

            # 获取工具所需的业务参数
            arguments=request.arguments,

            # 获取调用者角色
            # 传递给 Registry 层进行权限检查
            role=request.role,

            # 获取调用者用户 ID
            # 用于记录工具调用日志
            user_id=request.user_id,

            # 获取租户 ID
            tenant_id=request.tenant_id,

            # 获取高风险操作的确认状态
            confirmed=request.confirmed,
        )
    )


# ============================================================
# 7. API 接口三：获取 MCP 资源列表
# ============================================================

@router.get(

    # 接口访问路径
    # GET /mcp-server-dev/resources
    "/mcp-server-dev/resources",

    # 返回统一响应模型
    # data 字段中存放资源信息列表
    response_model=ApiResponse[list[dict]],
)
async def list_resources(

    # 查询参数：当前用户角色
    # 默认值为 customer_service
    #
    # 请求示例：
    # GET /mcp-server-dev/resources?role=admin
    role: str = "customer_service",

) -> ApiResponse[list[dict]]:
    """
    获取当前用户角色允许访问的 MCP 资源列表。
    """

    # 调用 Service 层获取资源列表
    #
    # 当前包括：
    # policy://refund      退款规则
    # policy://logistics   物流规则
    #
    # 此处返回资源元数据，不包含实际文档正文
    return ApiResponse[list[dict]](

        # 将资源列表封装到 data 字段
        data=mcp_server_dev_service.list_resources(role)
    )


# ============================================================
# 8. API 接口四：读取指定 MCP 资源
# ============================================================

@router.get(

    # 接口访问路径
    # GET /mcp-server-dev/resources/read
    "/mcp-server-dev/resources/read",

    # 返回字典类型的资源详细信息
    response_model=ApiResponse[dict],
)
async def read_resource(

    # 必填查询参数
    # 需要读取的资源唯一标识 URI
    #
    # 例如：
    # policy://refund
    # policy://logistics
    #
    # 由于 uri 没有设置默认值
    # 因此前端请求时必须提供该参数
    uri: str,

    # 可选查询参数
    # 用于判断用户是否拥有资源读取权限
    role: str = "customer_service",

) -> ApiResponse[dict]:
    """
    根据资源 URI 读取指定的企业内部资源文档。
    """

    # 调用 Service 层的 read_resource() 方法
    # 获取资源元数据和实际文档内容
    return ApiResponse[dict](

        data=mcp_server_dev_service.read_resource(

            # 传递需要读取的资源 URI
            uri=uri,

            # 传递当前用户角色
            role=role,
        )
    )


# ============================================================
# 9. API 接口五：获取 MCP 提示词模板列表
# ============================================================

@router.get(

    # 接口访问路径
    # GET /mcp-server-dev/prompts
    "/mcp-server-dev/prompts",

    # 返回提示词模板信息列表
    response_model=ApiResponse[list[dict]],
)
async def list_prompts() -> ApiResponse[list[dict]]:
    """
    获取所有已注册的 MCP Prompt 提示词模板信息。
    """

    # 调用 Service 层获取提示词模板列表
    #
    # 当前包括：
    # customer_service_reply：客服回复模板
    # refund_review_prompt：退款审核模板
    #
    # 返回模板名称、描述、参数名称等元数据信息
    return ApiResponse[list[dict]](

        # 将提示词模板列表放入 data 字段
        data=mcp_server_dev_service.list_prompts()
    )


# ============================================================
# 10. API 接口六：渲染 MCP 提示词模板
# ============================================================

@router.post(

    # 接口访问路径
    # POST /mcp-server-dev/prompts/render
    "/mcp-server-dev/prompts/render",

    # 返回字典类型的数据
    response_model=ApiResponse[dict],
)
async def render_prompt(

    # 接收前端提交的 JSON 请求体
    # 并使用 MCPPromptRenderApiRequest 进行参数校验
    request: MCPPromptRenderApiRequest,

) -> ApiResponse[dict]:
    """
    根据提示词模板名称和参数生成完整的 Prompt 文本。
    """

    # 调用 Service 层的 render_prompt() 方法
    #
    # Registry 层根据模板名称选择对应的提示词
    # 将前端传递的 arguments 填充到模板中
    # 最终返回一段完整的字符串
    prompt = mcp_server_dev_service.render_prompt(

        # 提示词模板名称
        name=request.name,

        # 提示词模板所需的参数
        arguments=request.arguments,
    )

    # 将模板名称和渲染后的提示词一起返回
    return ApiResponse[dict](

        data={

            # 返回本次使用的提示词模板名称
            "name": request.name,

            # 返回渲染完成的提示词文本
            "prompt": prompt,
        }
    )


# ============================================================
# 11. API 接口七：获取 MCP 工具调用日志
# ============================================================

@router.get(

    # 接口访问路径
    # GET /mcp-server-dev/logs
    "/mcp-server-dev/logs",

    # 返回日志字典列表
    response_model=ApiResponse[list[dict]],
)
async def list_logs() -> ApiResponse[list[dict]]:
    """
    获取当前本地注册中心保存的 MCP 工具调用日志。
    """

    # 调用 Service 层的 list_logs() 方法
    #
    # 获取工具调用过程中产生的日志记录
    #
    # 日志可能包括：
    # 1. 工具名称
    # 2. 调用参数
    # 3. 调用是否成功
    # 4. 工具执行结果
    # 5. 错误信息
    # 6. 用户 ID
    # 7. 租户 ID
    # 8. 是否经过确认
    #
    # 当前接口本身没有进行角色权限校验
    # 生产环境需要限制日志访问范围
    return ApiResponse[list[dict]](

        # 将日志列表封装到统一响应对象中
        data=mcp_server_dev_service.list_logs()
    )