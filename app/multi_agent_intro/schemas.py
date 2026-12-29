# dataclass：自动生成构造方法、对象打印方法、比较方法等
# field：用于自定义数据类字段的默认值及初始化方式
from dataclasses import dataclass, field

# Enum：枚举类，用于定义一组固定的可选值
from enum import Enum

# Any：表示允许任意数据类型
from typing import Any

# 核心是 MultiAgentState
# 它保存整个多智能体任务的全局状态：
# 用户目标
# 任务列表
# Agent 消息
# Worker 结果
# Review 结果
# 最终回答
# Trace


# ============================================================
# 1. 智能体角色枚举
# ============================================================
class AgentRole(str, Enum):
    """
    定义多智能体系统中的角色。

    继承 str：
        使枚举成员具备字符串特性，方便比较和 JSON 序列化。

    继承 Enum：
        统一管理角色名称，减少手动输入字符串产生的拼写错误。

    使用示例：
        role = AgentRole.RESEARCHER
        print(role.value)  # researcher
    """

    # 主管智能体：负责任务拆分、任务分配、调度和结果汇总
    SUPERVISOR = "supervisor"

    # 调研智能体：负责搜索、收集和整理资料
    RESEARCHER = "researcher"

    # 数据分析智能体：负责数据处理、统计和分析
    DATA_ANALYST = "data_analyst"

    # 写作智能体：负责根据已有资料生成文章或报告
    WRITER = "writer"

    # 审核智能体：负责检查最终回答质量并提出修改建议
    REVIEWER = "reviewer"


# ============================================================
# 2. 任务状态枚举
# ============================================================
class TaskStatus(str, Enum):
    """
    定义子任务在执行过程中可能出现的状态。

    正常执行流程：
        PENDING -> RUNNING -> SUCCESS

    执行失败流程：
        PENDING -> RUNNING -> FAILED

    跳过执行流程：
        PENDING -> SKIPPED

    状态变化需要由后续的任务执行代码主动更新。
    """

    # 等待执行：任务已经创建，但尚未开始执行
    PENDING = "pending"

    # 执行中：智能体正在处理任务
    RUNNING = "running"

    # 执行成功：任务已经正常完成
    SUCCESS = "success"

    # 执行失败：任务执行过程中出现错误
    FAILED = "failed"

    # 已跳过：由于某些条件不满足，任务没有执行
    SKIPPED = "skipped"


# ============================================================
# 3. 多智能体子任务数据模型
# ============================================================

# @dataclass 是 Python 提供的数据类装饰器
# 可以根据类中定义的字段自动生成常用方法，例如：
# __init__：对象初始化方法
# __repr__：对象打印方法
# __eq__：对象相等比较方法
@dataclass
class MultiAgentTask:
    """
    定义一个需要由智能体执行的子任务。

    当用户提出一个复杂需求时，主管智能体可以将需求拆分成
    多个 MultiAgentTask，并将它们分配给不同的工作智能体。

    例如用户要求生成一份行业报告，可以拆分为：
        task_001：收集行业资料
        task_002：分析行业数据
        task_003：撰写行业报告
    """

    # 任务编号，用于标识任务并关联对应的执行结果
    # 例如："task_001"
    task_id: str

    # 任务标题，简短描述任务名称
    # 例如："新能源汽车市场调研"
    title: str

    # 任务详细描述，说明智能体具体需要完成什么工作
    # 例如："收集近三年的新能源汽车销售数据"
    description: str

    # 负责执行该任务的智能体角色
    # 例如：AgentRole.RESEARCHER
    assigned_role: AgentRole

    # 当前任务状态
    # 创建任务时默认处于等待执行状态
    status: TaskStatus = TaskStatus.PENDING

    # 任务执行结果
    # str | None 表示字段可以是字符串，也可以是 None
    # 任务尚未完成时，默认没有执行结果
    result: str | None = None

    # 任务执行失败时记录的错误信息
    # 例如："模型调用超时"、"数据获取失败"
    # 默认没有错误信息
    error_message: str | None = None


# ============================================================
# 4. 智能体消息数据模型
# ============================================================
@dataclass
class AgentMessage:
    """
    定义智能体之间传递或记录的消息。

    用于保存哪个智能体发送了消息、发送了什么内容，
    以及消息携带的其他附加信息。

    例如：
        调研智能体：市场调研已经完成。
        分析智能体：数据分析已经完成。
        写作智能体：报告已经生成。
    """

    # 消息发送者的角色
    # 例如：AgentRole.RESEARCHER
    agent_role: AgentRole

    # 消息正文
    # 例如："已经完成新能源汽车市场资料收集"
    content: str

    # 消息的附加信息，也叫元数据
    #
    # dict[str, Any] 表示：
    #   字典的键必须是字符串
    #   字典的值可以是任意类型
    #
    # 例如：
    # {
    #     "task_id": "task_001",
    #     "source_count": 5,
    #     "success": True
    # }
    #
    # field(default_factory=dict) 表示：
    # 每次创建 AgentMessage 对象时，如果没有传入 metadata，
    # 就自动创建一个独立的空字典 {}。
    # 避免多个对象共享同一个可变字典。
    metadata: dict[str, Any] = field(default_factory=dict)


# ============================================================
# 5. 工作智能体执行结果数据模型
# ============================================================
@dataclass
class WorkerAgentResult:
    """
    定义工作智能体执行任务后返回的详细结果。

    Worker Agent 指具体负责执行任务的智能体，例如：
        Researcher：调研智能体
        Data Analyst：数据分析智能体
        Writer：写作智能体

    MultiAgentTask 记录任务要求和状态。
    WorkerAgentResult 记录智能体提交的执行报告。

    两者通过 task_id 建立关联。
    """

    # 实际执行任务的智能体角色
    agent_role: AgentRole

    # 对应的任务编号
    # 用于确定该执行结果属于哪个子任务
    task_id: str

    # 任务是否执行成功
    # True：执行成功
    # False：执行失败
    success: bool

    # 执行结果摘要
    # 方便主管智能体快速了解任务执行情况
    # 例如："已完成新能源汽车市场数据分析"
    summary: str

    # 详细执行结果
    # 可以包含具体数据、分析过程、参考资料、完整结论等
    # 后续其他智能体可以利用这些内容继续执行任务
    details: str

    # 执行过程中的警告信息
    #
    # 即使任务执行成功，也可能存在一些需要注意的问题。
    # 例如：
    # [
    #     "部分数据来源未经验证",
    #     "缺少最近一个季度的数据"
    # ]
    #
    # field(default_factory=list) 表示：
    # 每个对象默认拥有一个独立的空列表 []
    warnings: list[str] = field(default_factory=list)


# ============================================================
# 6. 审核智能体返回结果数据模型
# ============================================================
@dataclass
class ReviewResult:
    """
    定义审核智能体对最终回答进行检查后返回的结果。

    审核智能体可以检查：
        1. 是否满足用户需求
        2. 内容是否完整
        3. 数据是否准确
        4. 是否存在逻辑错误
        5. 是否需要重新生成回答

    主管智能体可以根据审核结果决定是否继续修改。
    """

    # 是否通过审核
    # True：审核通过
    # False：审核未通过
    passed: bool

    # 审核过程中发现的问题列表
    # 例如：
    # [
    #     "缺少数据来源",
    #     "分析结论不够完整"
    # ]
    #
    # 如果没有问题，可以传入空列表 []
    issues: list[str]

    # 针对问题提出的修改建议列表
    # 例如：
    # [
    #     "补充权威数据来源",
    #     "增加竞争对手分析"
    # ]
    #
    # 如果没有建议，可以传入空列表 []
    suggestions: list[str]


# ============================================================
# 7. 多智能体共享运行状态（核心数据模型）
# ============================================================
@dataclass
class MultiAgentState:
    """
    保存多智能体系统一次运行过程中的完整状态。

    这是整个多智能体系统中的核心数据结构。

    不同智能体可以通过读取和更新这个对象，
    共享任务信息、执行结果、审核意见等数据。

    典型使用过程：
        1. 接收用户目标
        2. 创建运行状态
        3. 拆分任务并保存到 tasks
        4. 执行任务并记录 messages
        5. 保存执行结果到 worker_results
        6. 生成最终回答 final_answer
        7. 保存审核结果 review
        8. 通过 trace 记录整个执行过程

    每次独立运行通常创建一个新的 MultiAgentState 对象。
    """

    # 用户的原始目标
    # 例如："帮我生成一份新能源汽车行业分析报告"
    user_goal: str

    # 子任务列表
    # 保存任务拆解后生成的所有 MultiAgentTask 对象
    #
    # list[MultiAgentTask] 表示：
    # 列表中的元素预期为 MultiAgentTask 类型
    #
    # 默认创建一个独立的空列表
    tasks: list[MultiAgentTask] = field(default_factory=list)

    # 智能体消息列表
    # 保存不同智能体在协作过程中产生的消息
    #
    # 可以用于查看智能体之间的交流记录
    # 也可以作为后续智能体执行任务时的上下文
    messages: list[AgentMessage] = field(default_factory=list)

    # 工作智能体执行结果列表
    # 保存所有工作智能体返回的详细执行报告
    #
    # 例如：
    #   调研智能体返回的资料
    #   数据分析智能体返回的分析结果
    #   写作智能体返回的报告内容
    worker_results: list[WorkerAgentResult] = field(default_factory=list)

    # 审核结果
    #
    # ReviewResult | None 表示：
    # 可以是 ReviewResult 对象，也可以是 None
    #
    # 尚未进行审核或者关闭审核功能时，默认为 None
    review: ReviewResult | None = None

    # 最终回答
    # 保存多个智能体协作完成后生成的最终内容
    #
    # 在系统刚开始运行时，还没有生成最终回答
    # 因此默认值为 None
    final_answer: str | None = None

    # 执行轨迹，也可以理解为执行日志
    #
    # 按顺序记录系统执行了哪些操作
    # 方便开发者调试、排查错误和观察智能体协作流程
    #
    # 例如：
    # [
    #     "Supervisor 开始拆分任务",
    #     "Researcher 开始收集资料",
    #     "Data Analyst 完成数据分析",
    #     "Writer 完成报告撰写",
    #     "Reviewer 审核通过"
    # ]
    trace: list[str] = field(default_factory=list)


# ============================================================
# 8. 多智能体运行请求数据模型（输入参数）
# ============================================================
@dataclass
class MultiAgentRunRequest:
    """
    定义调用多智能体系统时需要传入的请求参数。

    可以用于：
        1. 接收 API 请求参数
        2. 调用 Service 业务方法
        3. 编写测试脚本
        4. 启动一次完整的多智能体任务

    使用示例：
        request = MultiAgentRunRequest(
            user_goal="生成新能源汽车行业报告",
            enable_review=True
        )
    """

    # 用户希望多智能体系统完成的目标
    # 这是必填参数
    user_goal: str

    # 是否启用审核智能体
    #
    # True：启用审核流程
    # False：跳过审核流程
    #
    # 默认为 True，具体是否执行审核由业务逻辑控制
    enable_review: bool = True


# ============================================================
# 9. 多智能体运行返回结果数据模型（输出参数）
# ============================================================
@dataclass
class MultiAgentRunResult:
    """
    定义多智能体系统执行完成后返回给调用方的数据。

    与 MultiAgentState 的区别：

    MultiAgentState：
        用于系统内部，保存任务执行过程中的状态。
        在运行过程中可以不断更新。

    MultiAgentRunResult：
        用于系统对外返回执行结果。
        包含最终回答、任务信息、执行报告和审核结果等。

    可以作为 Service 方法或 API 接口的返回数据模型。
    """

    # 用户最初提出的需求
    # 方便调用方确认本次执行对应的目标
    user_goal: str

    # 多个智能体协作生成的最终回答
    # 这里声明为 str，预期返回的是字符串内容
    final_answer: str

    # 所有子任务列表
    # 包含每个任务的分工、最终状态、结果和错误信息
    tasks: list[MultiAgentTask]

    # 所有工作智能体的执行结果
    # 用于查看每个智能体具体完成了哪些工作
    worker_results: list[WorkerAgentResult]

    # 最终审核结果
    #
    # 如果启用了审核，可以返回 ReviewResult 对象
    # 如果没有进行审核，可以传入 None
    #
    # 注意：这里没有设置默认值
    # 因此创建 MultiAgentRunResult 对象时，
    # 即使没有审核结果，也必须显式传入 review=None
    review: ReviewResult | None

    # 完整的执行轨迹
    # 用于查看系统执行流程、调试和问题追踪
    trace: list[str]