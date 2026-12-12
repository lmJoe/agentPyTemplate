from dataclasses import dataclass, field  # 简化数据类定义；field 用于安全地设置默认值
from enum import Enum                    # 定义固定枚举值
from typing import Any                   # 表示可接受任意类型的数据


# 核心作用可以概括为：
# - RAGEvaluationCase：定义“拿什么题目来测”以及正确答案/正确资料应是什么。它就是一条标准评估样本。


# - RetrievedItemForEval：记录检索系统实际找到了哪些知识片段。
# - GeneratedAnswerForEval：记录模型回答、引用来源和输入上下文。
# - RetrievalEvaluationResult：衡量“资料找得准不准”。
# - GenerationEvaluationResult：衡量“答案答得对不对、有没有胡编”。
# - EvaluationReport：汇总一次评测的总体指标。
# - StrategyComparisonResult：对比不同检索或生成策略的效果。

class EvaluationCaseDifficulty(str, Enum):
    """评测用例的难度等级。"""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class EvaluationCategory(str, Enum):
    """RAG 问题所属的业务分类。"""
    REFUND = "refund"                    # 退款
    LOGISTICS = "logistics"              # 物流
    INVOICE = "invoice"                  # 发票
    LEAVE = "leave"                      # 请假
    REIMBURSEMENT = "reimbursement"      # 报销
    UNKNOWN = "unknown"                  # 无法归类


@dataclass
class RAGEvaluationCase:
    """一条 RAG 评测用例：问题、标准检索结果和期望答案。"""

    case_id: str                         # 用例唯一 ID
    question: str                        # 用户提问
    category: EvaluationCategory         # 问题类别

    # 理想情况下，检索结果应命中的知识块 ID
    expected_chunk_ids: list[str]

    # 理想情况下，检索结果应命中的文档 ID
    expected_document_ids: list[str]

    # 最终回答中应该包含的关键词
    expected_answer_keywords: list[str]

    # 理想引用的原始文件路径
    expected_source_paths: list[str]

    # 检索时应附加的元数据过滤条件，例如 {"department": "finance"}
    metadata_filter: dict[str, Any] = field(default_factory=dict)

    # 该用例的难度，默认简单
    difficulty: EvaluationCaseDifficulty = EvaluationCaseDifficulty.EASY

    # 可选的标准答案文本
    expected_answer: str | None = None

    # 用例说明、人工备注等
    notes: str = ""


@dataclass
class RetrievedItemForEval:
    """RAG 检索阶段返回的一条知识片段。"""

    chunk_id: str                        # 知识块 ID
    document_id: str                     # 所属文档 ID
    content: str                         # 知识块文本内容
    score: float                         # 检索相似度或排序得分

    # 原始文档路径；可能不存在，因此允许为 None
    source_path: str | None = None

    # 额外元数据，例如文档类型、创建时间、部门等
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class GeneratedAnswerForEval:
    """RAG 系统生成的一次回答及其上下文信息。"""

    answer: str                          # 模型最终回答
    sources: list[dict[str, Any]]        # 回答引用的来源列表
    context: str                         # 提供给模型的检索上下文


@dataclass
class RetrievalEvaluationResult:
    """单个问题在检索阶段的评估结果。"""

    case_id: str                         # 对应评测用例 ID
    question: str                        # 原始问题
    retrieved_chunk_ids: list[str]       # 实际检索到的 chunk ID
    expected_chunk_ids: list[str]        # 期望命中的 chunk ID

    hit_rate: float                      # 是否至少命中一个正确结果的比例
    recall_at_k: float                   # Top-K 结果覆盖正确结果的比例
    precision_at_k: float                # Top-K 结果中正确结果的比例
    mrr: float                           # 第一个正确结果排名的倒数
    ndcg_at_k: float                     # 考虑排名位置的检索质量评分
    source_accuracy: float               # 引用来源路径/文档是否正确的比例


@dataclass
class GenerationEvaluationResult:
    """单个问题在答案生成阶段的评估结果。"""

    case_id: str                         # 对应评测用例 ID
    question: str                        # 原始问题
    answer: str                          # 模型生成的回答

    faithfulness: float                  # 回答是否忠实于检索上下文
    answer_relevance: float              # 回答与问题的相关程度
    answer_correctness: float            # 回答与标准答案的一致程度
    context_relevance: float             # 检索上下文与问题的相关程度
    citation_accuracy: float             # 回答引用是否准确

    # 期望出现但实际未出现的关键词
    missing_keywords: list[str] = field(default_factory=list)

    # 回答中无法由上下文支持的表述
    unsupported_claims: list[str] = field(default_factory=list)


@dataclass
class EvaluationReport:
    """一次完整评测任务的汇总报告。"""

    name: str                            # 报告名称
    total_cases: int                     # 总评测用例数

    # 检索指标汇总，例如 {"recall_at_k": 0.85, "mrr": 0.72}
    retrieval_metrics: dict[str, float]

    # 生成指标汇总，例如 {"faithfulness": 0.91}
    generation_metrics: dict[str, float]

    # 每条用例的详细评测结果
    case_results: list[dict[str, Any]]

    # 本次评测的配置，如模型名称、top_k、数据集版本等
    config: dict[str, Any] = field(default_factory=dict)


@dataclass
class StrategyComparisonResult:
    """用于比较不同 RAG 策略的评测结果。"""

    strategy_name: str                   # 策略名称，如“向量检索 + 重排序”
    report: EvaluationReport             # 该策略对应的完整评测报告