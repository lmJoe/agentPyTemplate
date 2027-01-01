# dataclass 用于定义数据类，自动生成 __init__、__repr__、__eq__ 等方法
# field 用于配置数据类字段，例如设置列表、字典的默认值
from dataclasses import dataclass, field

# Enum 用于定义枚举类型，限制可选值的范围
from enum import Enum

# Any 表示任意数据类型
from typing import Any


class CollaborationPattern(str, Enum):
    """
    多智能体协作模式枚举。

    定义系统支持的各种 Multi-Agent 协作模式，
    用于统一管理协作模式名称，避免直接使用字符串导致拼写错误。

    继承 str 和 Enum，使枚举成员同时具备字符串和枚举的特性。
    """

    # 主管模式：由一个主管 Agent 统一分配任务、调度其他 Agent
    SUPERVISOR = "supervisor"

    # 交接模式：当前 Agent 根据任务需求，将控制权移交给其他 Agent
    HANDOFF = "handoff"

    # 流水线模式：多个 Agent 按照固定顺序执行任务
    # 前一个 Agent 的输出作为后一个 Agent 的输入
    PIPELINE = "pipeline"

    # 并行模式：多个 Agent 同时处理不同的子任务，最后汇总结果
    PARALLEL = "parallel"

    # 黑板模式：多个 Agent 通过共享数据空间读写信息，协同完成任务
    BLACKBOARD = "blackboard"

    # 辩论模式：多个 Agent 提出不同观点，通过讨论、质疑和评判得出结论
    DEBATE = "debate"

    # 层级模式：采用多层管理结构，上级 Agent 管理下级 Agent
    HIERARCHICAL = "hierarchical"

    # 群体模式：多个 Agent 自主协作，根据环境和任务动态调整行为
    SWARM = "swarm"


class PatternAgentRole(str, Enum):
    """
    多智能体角色枚举。

    定义协作系统中不同 Agent 的身份和职责，
    用于任务分配、角色识别、任务交接和执行结果记录。
    """

    # 主管 Agent：负责分析任务、拆分任务、分配任务以及汇总结果
    SUPERVISOR = "supervisor"

    # 研究员 Agent：负责资料收集、信息搜索和背景研究
    RESEARCHER = "researcher"

    # 数据分析 Agent：负责数据处理、统计分析和提取关键指标
    DATA_ANALYST = "data_analyst"

    # 写作 Agent：负责生成文章、报告和总结内容
    WRITER = "writer"

    # 审核 Agent：负责检查内容质量、逻辑和准确性
    REVIEWER = "reviewer"

    # 风险分析 Agent：负责识别潜在风险并提出风险控制建议
    RISK_ANALYST = "risk_analyst"

    # 裁判 Agent：负责评估多个 Agent 的观点并给出最终结论
    JUDGE = "judge"

    # 客服 Agent：负责接收用户问题、识别需求和处理一般咨询
    CUSTOMER_SERVICE = "customer_service"

    # 退款专员 Agent：负责处理退款、退货等相关业务
    REFUND_SPECIALIST = "refund_specialist"

    # 物流专员 Agent：负责处理物流查询、配送异常等相关业务
    LOGISTICS_SPECIALIST = "logistics_specialist"


@dataclass
class PatternAgentOutput:
    """
    单个 Agent 的执行结果。

    用于统一封装每个 Agent 完成任务后的输出信息，
    方便其他 Agent 继续处理，也方便系统记录执行过程。
    """

    # 当前输出是由哪个角色的 Agent 产生的
    role: PatternAgentRole

    # 当前 Agent 执行结果的简短摘要
    summary: str

    # 当前 Agent 执行任务后生成的详细内容
    details: str

    # 指定下一个需要接手任务的 Agent 角色
    # 主要用于 Handoff（交接模式）
    # 如果为 None，则表示当前输出没有指定下一个接手角色
    handoff_to: PatternAgentRole | None = None

    # 附加元数据，用于存储额外信息
    # 例如置信度、执行耗时、Token 消耗、数据来源等
    # default_factory=dict 确保每个实例拥有独立的空字典
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class BlackboardItem:
    """
    黑板模式中的一条共享信息。

    在 Blackboard（黑板模式）中，
    多个 Agent 可以将自己的研究结果、分析结果等写入共享黑板，
    其他 Agent 可以读取这些信息并继续完成任务。
    """

    # 当前黑板信息的标识，例如 market_research、risk_analysis
    key: str

    # 写入这条信息的 Agent 角色
    author: PatternAgentRole

    # 当前黑板信息的具体内容
    content: str

    # 附加元数据
    # 例如信息来源、写入时间、可信度、版本号等
    # 每个 BlackboardItem 实例拥有独立的字典
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class PatternRunResult:
    """
    一次完整的多智能体协作执行结果。

    用于记录用户目标、使用的协作模式、各个 Agent 的输出、
    黑板共享信息、执行轨迹以及最终回答。

    可以作为业务服务层统一返回的结果对象。
    """

    # 本次任务采用的多智能体协作模式
    pattern: CollaborationPattern

    # 用户提出的原始任务或目标
    user_goal: str

    # 多个 Agent 协作完成后生成的最终答案
    final_answer: str

    # 保存本次任务中所有 Agent 的执行结果
    # 列表中的每个元素都是一个 PatternAgentOutput 对象
    # 默认创建一个独立的空列表
    agent_outputs: list[PatternAgentOutput] = field(default_factory=list)

    # 保存黑板模式中产生的共享信息
    # 列表中的每个元素都是一个 BlackboardItem 对象
    # 如果没有使用黑板模式，可以保持为空列表
    blackboard_items: list[BlackboardItem] = field(default_factory=list)

    # 保存任务的执行轨迹，用于日志记录、调试和流程追踪
    # 例如记录哪个 Agent 开始执行、完成任务或者发生任务交接
    trace: list[str] = field(default_factory=list)


@dataclass
class PatternRecommendation:
    """
    多智能体协作模式推荐结果。

    根据用户的任务目标，记录系统推荐使用的协作模式、
    推荐原因以及需要注意的问题。

    通常由 recommender.py 中的推荐逻辑生成。
    """

    # 用户输入的任务目标
    user_goal: str

    # 系统推荐使用的协作模式
    recommended_pattern: CollaborationPattern

    # 推荐使用该协作模式的原因
    reason: str

    # 使用该协作模式时需要注意的问题或风险
    # 例如执行成本较高、耗时较长、Agent 之间存在依赖关系等
    # 如果没有需要提醒的问题，则默认为空列表
    warnings: list[str] = field(default_factory=list)