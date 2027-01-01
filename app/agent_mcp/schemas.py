# dataclass：用于快速定义数据类，自动生成 __init__、__repr__、__eq__ 等方法
# field：用于自定义数据类字段的默认值及其他配置
from dataclasses import dataclass, field

# Enum：用于定义枚举类型，统一管理固定的状态值和意图类型
from enum import Enum

# Any：表示变量可以是任意数据类型
from typing import Any

# 于定义 AI Agent 与 MCP（Model Context Protocol，模型上下文协议）工具交互过程中的数据结构，包括用户请求、意图识别、工具发现、工具选择、工具执行、风险审批以及最终结果返回
# | 类名 | 类型 | 主要作用 |
# |---|---|---|
# | `AgentMCPStatus` | 枚举类 | 定义 Agent 运行状态 |
# | `AgentMCPIntent` | 枚举类 | 定义用户意图类型 |
# | `MCPDiscoveredTool` | 数据类 | 描述系统中可用的 MCP 工具 |
# | `MCPToolSelection` | 数据类 | 记录 Agent 选择了什么工具以及调用参数 |
# | `MCPToolExecutionResult` | 数据类 | 封装工具执行结果 |
# | `MCPApprovalRequest` | 数据类 | 封装高风险操作的审批请求 |
# | `AgentMCPRunRequest` | 数据类 | 统一封装 Agent 的输入 |
# | `AgentMCPRunResult` | 数据类 | 统一封装 Agent 的输出 |


class AgentMCPStatus(str, Enum):
    """
    Agent MCP 运行状态枚举。

    用于描述一次 Agent 请求的最终执行状态。
    继承 str 和 Enum，使枚举成员同时具有字符串特性。
    """

    # 工具执行成功
    SUCCESS = "success"

    # 工具执行失败，或者 Agent 处理请求失败
    FAILED = "failed"

    # 当前操作需要审批，等待用户或管理员确认
    WAITING_APPROVAL = "waiting_approval"

    # 当前请求不需要调用任何工具，可以直接回答
    NO_TOOL_NEEDED = "no_tool_needed"


class AgentMCPIntent(str, Enum):
    """
    Agent 用户意图枚举。

    用于表示 Agent 对用户自然语言请求的分类结果，
    后续可以根据意图选择对应的 MCP 工具。
    """

    # 查询订单，例如：帮我查询订单 10001 的状态
    QUERY_ORDER = "query_order"

    # 搜索业务政策，例如：七天无理由退款的条件是什么？
    SEARCH_POLICY = "search_policy"

    # 查询客户信息，例如：查询客户 C001 的基本资料
    QUERY_CUSTOMER = "query_customer"

    # 订单退款，例如：帮我给订单 10001 退款
    REFUND_ORDER = "refund_order"

    # 普通聊天，例如：你好、你是谁等
    GENERAL_CHAT = "general_chat"


@dataclass
class MCPDiscoveredTool:
    """
    MCP 工具发现模型。

    用于描述 Agent 从 MCP Server 获取的工具信息，
    包括工具名称、功能描述、风险等级以及权限要求。

    Agent 可以根据这些信息判断应该使用哪个工具，
    以及调用工具前是否需要进行权限检查或审批。
    """

    # 工具名称，通常作为调用工具时的标识
    # 例如：get_order、refund_order
    name: str

    # 工具功能描述，帮助 Agent 理解工具的用途
    # 例如：根据订单编号查询订单详情
    description: str

    # 工具风险等级，默认为低风险
    # 可以约定为 low、medium、high
    risk_level: str = "low"

    # 是否为只读工具
    # True：只查询数据，不修改业务数据
    # False：可能修改数据，例如退款、删除、更新
    read_only: bool = True

    # 调用该工具所要求的角色列表
    # 例如：["admin", "finance"]
    # 使用 default_factory=list 为每个实例创建独立的列表
    required_roles: list[str] = field(default_factory=list)


@dataclass
class MCPToolSelection:
    """
    MCP 工具选择结果模型。

    用于记录 Agent 分析用户请求之后做出的工具选择决策。

    包括识别出的用户意图、选择的工具、调用参数、
    选择原因以及置信度。
    """

    # 识别出的用户意图
    # 例如：AgentMCPIntent.QUERY_ORDER
    intent: AgentMCPIntent

    # 选择调用的工具名称
    # 如果当前请求不需要调用工具，则可以为 None
    tool_name: str | None

    # 调用工具时需要传入的参数
    # 例如：{"order_id": "10001"}
    arguments: dict[str, Any]

    # 选择该工具的原因，便于调试和审计
    # 例如：用户希望查询订单状态，因此选择订单查询工具
    reason: str

    # 工具选择的置信度，默认为 0.8
    # 通常约定取值范围为 0.0 ~ 1.0
    # 数值越大，表示 Agent 对选择结果越有信心
    confidence: float = 0.8


@dataclass
class MCPToolExecutionResult:
    """
    MCP 工具执行结果模型。

    用于封装 MCP 工具实际调用后的返回结果，
    包括执行是否成功、返回数据、错误信息以及风险信息。
    """

    # 实际执行的工具名称
    tool_name: str

    # 工具是否执行成功
    # True：执行成功
    # False：执行失败
    success: bool

    # 工具执行后返回的业务数据
    # 可以是字典、列表、字符串或其他数据类型
    # 例如：{"order_id": "10001", "status": "已发货"}
    result: Any = None

    # 工具执行失败时的错误信息
    # 执行成功时通常为 None
    error_message: str | None = None

    # 当前执行工具的风险等级，默认为低风险
    risk_level: str = "low"

    # 当前操作是否已经过确认
    # 对于退款等高风险操作，可以记录是否已获得确认
    confirmed: bool = False


@dataclass
class MCPApprovalRequest:
    """
    MCP 高风险操作审批请求模型。

    当 Agent 准备执行退款、删除数据等高风险操作时，
    可以先创建审批请求，等待审批通过后再执行工具。
    """

    # 审批请求的唯一标识
    # 例如：approval_001 或 UUID
    approval_id: str

    # 发起本次操作的用户 ID
    user_id: str

    # 租户 ID，用于区分不同组织或企业的数据
    tenant_id: str

    # 需要审批的工具名称
    # 例如：refund_order
    tool_name: str

    # 待审批的工具调用参数
    # 例如：{"order_id": "10001", "amount": 100}
    arguments: dict[str, Any]

    # 发起审批的原因
    # 例如：订单退款涉及资金变动，需要人工确认
    reason: str

    # 操作风险等级，审批请求默认属于高风险
    risk_level: str = "high"

    # 当前审批状态，默认为等待审批
    # 可以约定以下状态：
    # pending：等待审批
    # approved：审批通过
    # rejected：审批拒绝
    status: str = "pending"


@dataclass
class AgentMCPRunRequest:
    """
    Agent MCP 运行请求模型。

    作为 Agent 执行流程的统一输入对象，
    封装用户请求、用户身份、租户、角色以及审批信息。
    """

    # 用户输入的自然语言请求
    # 例如：帮我查询订单 10001 的物流状态
    user_request: str

    # 当前用户 ID，默认为匿名用户
    user_id: str = "anonymous"

    # 当前用户所属的租户 ID
    # 用于支持多租户业务场景
    tenant_id: str = "tenant_001"

    # 当前用户的角色，默认为客服角色
    # 例如：customer_service、admin、finance
    role: str = "customer_service"

    # 已确认的审批请求 ID
    # 首次发起请求时通常为 None
    # 审批完成后，可以携带审批 ID 再次发起请求
    # 执行前仍需由服务端验证审批记录
    confirmed_approval_id: str | None = None


@dataclass
class AgentMCPRunResult:
    """
    Agent MCP 运行结果模型。

    作为 Agent 执行流程的统一输出对象，
    汇总本次请求的运行状态、用户意图、工具选择、
    工具执行结果、最终回答、审批信息和执行轨迹。
    """

    # 本次 Agent 的最终运行状态
    # 例如：SUCCESS、FAILED、WAITING_APPROVAL
    status: AgentMCPStatus

    # 用户最初输入的请求内容
    user_request: str

    # Agent 识别出的用户意图
    intent: AgentMCPIntent

    # Agent 选择的工具及其调用参数
    # 如果不需要调用工具，则可以为 None
    selected_tool: MCPToolSelection | None

    # MCP 工具实际执行后的结果
    # 如果工具尚未执行，例如正在等待审批，则可以为 None
    tool_result: MCPToolExecutionResult | None

    # Agent 最终返回给用户的自然语言回答
    final_answer: str

    # 审批请求信息
    # 当运行状态为 WAITING_APPROVAL 时，可以返回审批详情
    approval_request: MCPApprovalRequest | None = None

    # 本次请求使用的上下文信息
    # 例如：知识库检索结果、业务背景、工具返回的数据摘要
    context: str | None = None

    # Agent 的执行轨迹，用于日志记录、问题排查和审计
    # 例如：
    # [
    #     "收到用户请求",
    #     "识别用户意图为查询订单",
    #     "选择 get_order 工具",
    #     "工具执行成功",
    #     "生成最终回答"
    # ]
    # 每个实例拥有独立的执行轨迹列表
    trace: list[str] = field(default_factory=list)