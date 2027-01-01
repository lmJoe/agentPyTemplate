from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class DataAnalysisAgentRole(str, Enum):
    """数据分析流程中各智能体的角色。"""

    SUPERVISOR = "supervisor"       # 总控：协调任务和各智能体
    DATA = "data_agent"             # 数据智能体：加载、检查数据
    METRIC = "metric_agent"         # 指标智能体：计算业务指标
    INSIGHT = "insight_agent"       # 洞察智能体：分析问题和机会
    CHART = "chart_agent"           # 图表智能体：生成图表配置
    WRITER = "writer_agent"         # 写作智能体：整理分析报告
    REVIEWER = "reviewer_agent"     # 审核智能体：检查分析结果


class DataAnalysisTaskStatus(str, Enum):
    """任务或执行步骤的状态。"""

    PENDING = "pending"  # 等待执行
    RUNNING = "running"  # 正在执行
    SUCCESS = "success"  # 执行成功
    FAILED = "failed"    # 执行失败


@dataclass
class SalesRecord:
    """一条销售数据记录。"""

    date: str             # 日期，例如 "2027-01-01"
    month: str            # 月份，例如 "2027-01"
    channel: str          # 销售渠道，例如 "线上商城"
    product: str          # 产品名称
    revenue: float        # 销售收入
    orders: int           # 订单数
    visitors: int         # 访问人数
    ad_spend: float       # 广告支出
    refunds: int          # 退款订单数
    satisfaction: float   # 满意度，具体取值范围由业务约定


@dataclass
class DataQualityReport:
    """数据质量检查结果。"""

    row_count: int              # 数据行数
    missing_fields: list[str]   # 缺失的字段名称
    warnings: list[str]         # 数据质量警告信息


@dataclass
class MetricSummary:
    """汇总后的业务指标。"""

    total_revenue: float       # 总收入
    total_orders: int          # 总订单数
    total_visitors: int        # 总访问人数
    total_ad_spend: float      # 总广告支出
    total_refunds: int         # 总退款订单数

    conversion_rate: float     # 转化率
    average_order_value: float # 平均订单金额
    ad_roi: float              # 广告投入产出指标
    refund_rate: float         # 退款率

    monthly_revenue: dict[str, float]  # 各月份收入
    channel_revenue: dict[str, float]  # 各销售渠道收入
    product_revenue: dict[str, float]  # 各产品收入


@dataclass
class BusinessInsight:
    """一条业务洞察及其依据和建议。"""

    title: str                    # 洞察标题
    finding: str                  # 发现的问题或现象
    evidence: str                 # 支撑该发现的数据依据
    suggestion: str               # 建议采取的措施
    severity: str = "medium"      # 严重程度，默认 medium


@dataclass
class ChartSpec:
    """一个图表的描述和配置。"""

    chart_id: str             # 图表唯一标识
    title: str                # 图表标题
    chart_type: str           # 图表类型，例如 "bar"、"line"
    option: dict[str, Any]    # 图表配置，具体格式由绘图库约定


@dataclass
class AgentStepResult:
    """某个智能体执行步骤的结果。"""

    role: DataAnalysisAgentRole       # 执行该步骤的智能体角色
    status: DataAnalysisTaskStatus    # 步骤执行状态
    summary: str                      # 步骤执行摘要
    output: Any = None                # 步骤输出，类型由具体步骤决定
    error_message: str | None = None  # 失败时的错误信息


@dataclass
class AnalysisReview:
    """对分析结果的审核意见。"""

    score: int               # 审核评分，评分范围由业务约定
    passed: bool             # 是否通过审核
    issues: list[str]        # 发现的问题
    suggestions: list[str]   # 改进建议


@dataclass
class DataAnalysisRunRequest:
    """启动一次数据分析时传入的请求参数。"""

    user_goal: str                 # 用户的分析目标
    csv_text: str | None = None    # 可选：用户提供的 CSV 文本
    use_sample_data: bool = True   # 是否使用示例数据
    enable_review: bool = True     # 是否启用审核步骤


@dataclass
class DataAnalysisRunResult:
    """一次完整数据分析的最终结果。"""

    user_goal: str                    # 用户的原始分析目标
    metrics: MetricSummary | None     # 指标汇总；没有结果时为 None
    insights: list[BusinessInsight]   # 业务洞察列表
    charts: list[ChartSpec]           # 图表配置列表
    report_markdown: str              # Markdown 格式的分析报告
    review: AnalysisReview | None     # 审核结果；未审核时可为 None

    # 每次创建对象时分别生成新的空列表，避免不同对象共享同一个列表
    step_results: list[AgentStepResult] = field(default_factory=list)
    trace: list[str] = field(default_factory=list)  # 执行过程记录