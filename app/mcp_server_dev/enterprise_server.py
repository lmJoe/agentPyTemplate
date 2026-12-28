# Annotated 用于给 Python 类型添加额外的元数据信息
# 例如给一个字符串参数添加参数描述
from typing import Annotated

# Field 来自 Pydantic
# 用于定义字段的描述、校验规则、默认值等信息
from pydantic import Field

# 导入 MCP 服务端类
# 用于创建 MCP Server，并注册工具、资源和提示词
from mcp.server import MCPServer

# 导入自定义的模拟企业业务系统
# Mock 表示模拟系统，用于开发和测试
from app.mcp_server_dev.mock_systems import (
    MockCRMSystem,            # 模拟 CRM 客户管理系统
    MockKnowledgeBaseSystem,  # 模拟企业知识库系统
    MockOrderSystem,          # 模拟订单管理系统
)



# 模拟了一个电商智能客服系统，让大模型能够查询订单、搜索企业规则、查询客户信息，以及发起退款申请




# ============================================================
# 1. 创建 MCP Server 服务实例
# ============================================================

# 创建一个名为 Enterprise MCP Server 的 MCP 服务器
# 后续所有 Tool、Resource、Prompt 都注册到这个实例上
mcp = MCPServer("Enterprise MCP Server")


# ============================================================
# 2. 初始化企业内部业务系统
# ============================================================

# 创建订单系统实例
# 用于查询订单、申请退款等操作
order_system = MockOrderSystem()

# 创建 CRM 客户管理系统实例
# 用于查询客户等级、客户标签、历史订单等信息
crm_system = MockCRMSystem()

# 创建企业知识库系统实例
# 用于检索退款规则、物流规则、售后政策等
kb_system = MockKnowledgeBaseSystem()


# ============================================================
# 3. 注册 MCP Tools（工具）
# ============================================================


# ------------------------------------------------------------
# Tool 1：查询订单状态
# ------------------------------------------------------------

# 使用 @mcp.tool 装饰器将普通 Python 函数注册为 MCP 工具
# title 是工具的展示名称
@mcp.tool(title="查询订单状态")
def query_order_status(

    # order_id：订单号
    # str：参数的数据类型为字符串
    # Annotated：为字符串类型附加额外的描述信息
    # Field：告诉调用方这个参数的具体含义
    order_id: Annotated[str, Field(description="订单号，例如 10001")],

) -> dict:
    """
    根据订单号查询订单状态、金额、物流和是否可退款。
    """

    # 调用模拟订单系统中的查询方法
    # 将查询结果以字典形式返回给 MCP 客户端
    return order_system.query_order_status(order_id)


# ------------------------------------------------------------
# Tool 2：搜索企业规则
# ------------------------------------------------------------

@mcp.tool(title="搜索企业规则")
def search_enterprise_policy(

    # query：用户提出的问题或者需要搜索的关键词
    # 例如：商品签收后多少天可以退款？
    query: Annotated[str, Field(description="用户问题或检索关键词")],

) -> list[dict]:
    """
    检索企业内部退款、物流、售后规则。
    """

    # 调用企业知识库系统进行搜索
    # 返回一个列表，列表中的每个元素都是一个字典
    # 每个字典可以代表一条匹配到的企业规则
    return kb_system.search_policy(query)


# ------------------------------------------------------------
# Tool 3：查询客户信息
# ------------------------------------------------------------

@mcp.tool(title="查询客户信息")
def query_customer_profile(

    # mobile：客户手机号
    # 使用字符串类型可以保留手机号的完整格式
    mobile: Annotated[str, Field(description="客户手机号")],

) -> dict:
    """
    根据手机号查询客户等级、标签和近期订单。
    """

    # 调用 CRM 客户管理系统
    # 根据手机号查询客户相关信息
    return crm_system.query_customer(mobile)


# ------------------------------------------------------------
# Tool 4：发起订单退款
# ------------------------------------------------------------

@mcp.tool(title="发起订单退款")
def refund_order(

    # 需要退款的订单号
    order_id: Annotated[str, Field(description="订单号")],

    # 用户申请退款的原因
    reason: Annotated[str, Field(description="退款原因")],

) -> dict:
    """
    为订单发起退款申请。

    注意：
    这是高风险写操作。
    生产环境必须接入权限校验、人工确认和审计日志。
    """

    # 调用订单系统的退款方法
    # 使用关键字参数传递订单号和退款原因
    #
    # 该操作可能改变订单状态，属于写操作
    # 当前函数本身没有实现权限校验和人工确认
    return order_system.refund_order(
        order_id=order_id,
        reason=reason,
    )


# ============================================================
# 4. 注册 MCP Resources（资源）
# ============================================================


# ------------------------------------------------------------
# Resource 1：退款规则文档
# ------------------------------------------------------------

# 将退款规则注册为一个 MCP 资源
# policy://refund 是该资源的唯一访问标识（URI）
@mcp.resource("policy://refund")
def refund_policy() -> str:
    """
    读取退款规则文档。
    """

    # 从企业知识库中读取名为 refund 的规则文档
    # 返回字符串类型的文档内容
    return kb_system.read_policy("refund")


# ------------------------------------------------------------
# Resource 2：物流规则文档
# ------------------------------------------------------------

# 注册物流规则资源
# 客户端可以通过 policy://logistics 读取该资源
@mcp.resource("policy://logistics")
def logistics_policy() -> str:
    """
    读取物流规则文档。
    """

    # 从知识库中读取物流相关规则
    return kb_system.read_policy("logistics")


# ------------------------------------------------------------
# Resource 3：动态订单资源
# ------------------------------------------------------------

# 注册一个动态资源模板
# {order_id} 是动态参数，可以传入不同的订单号
#
# 例如：
# order://10001
# order://10002
# order://10003
@mcp.resource("order://{order_id}")
def order_resource(order_id: str) -> str:
    """
    把订单信息作为 Resource 暴露。
    """

    # 根据资源 URI 中的订单号查询订单信息
    # 将返回的字典通过 str() 转换成字符串
    # 最终作为文本资源返回给客户端
    return str(
        order_system.query_order_status(order_id)
    )


# ============================================================
# 5. 注册 MCP Prompts（提示词模板）
# ============================================================


# ------------------------------------------------------------
# Prompt 1：客服回复模板
# ------------------------------------------------------------

# 将该函数注册为 MCP 提示词模板
# 客户端可以获取该模板，并将其提供给大模型
@mcp.prompt(title="客服回复模板")
def customer_service_reply(

    # 用户原始问题
    question: Annotated[str, Field(description="用户问题")],

    # 参考资料
    # 可以来自订单系统、CRM 系统、知识库等
    context: Annotated[str, Field(description="参考资料")],

) -> str:
    """
    根据参考资料生成客服回复。
    """

    # 使用 Python 的 f-string 动态构建提示词
    # {question} 会被替换成用户问题
    # {context} 会被替换成实际查询到的参考资料
    #
    # strip() 用于去除字符串首尾的空格和换行符
    return f"""
你是电商客服助手。

用户问题：
{question}

参考资料：
{context}

回答要求：
1. 语气自然、口语化。
2. 只能基于参考资料回答。
3. 资料不足时说明“我这边暂时无法确认”。
4. 涉及退款、赔付、修改订单等高风险动作时，不要直接承诺。
""".strip()


# ------------------------------------------------------------
# Prompt 2：退款审核模板
# ------------------------------------------------------------

@mcp.prompt(title="退款审核模板")
def refund_review_prompt(

    # 订单的详细信息
    # 例如订单状态、订单金额、签收时间等
    order_info: Annotated[str, Field(description="订单信息")],

    # 企业内部退款规则
    policy: Annotated[str, Field(description="退款规则")],

) -> str:
    """
    根据订单信息和退款规则生成退款审核判断。
    """

    # 将订单信息和退款规则组合成完整的提示词
    # 引导大模型按照指定格式进行退款审核分析
    return f"""
请根据订单信息和退款规则判断是否可以退款。

订单信息：
{order_info}

退款规则：
{policy}

输出格式：
- 是否可退
- 判断依据
- 是否需要人工确认
- 给客服的建议话术
""".strip()