from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from app.vector_knowledge.schemas import VectorSearchResult  # 当前代码中尚未使用


# 这组数据类主要用于构建一个 RAG（检索增强生成）中的“高级检索模块”：
# 1. RetrievalMode：定义检索方式，支持向量、关键词和混合检索。
# 2. QueryRewriteResult：保存问题改写、意图识别和关键词提取结果。
# 3. MultiQueryResult：保存由一个问题扩展出的多个检索查询。
# 4. KeywordSearchResult：描述关键词检索命中的结果。
# 5. HybridSearchResult：统一向量检索和关键词检索的结果，并记录各类得分。
# 6. RetrievalConfig：集中控制检索策略、权重、召回数、重排和上下文长度等参数。
# 7. AdvancedRetrievalRequest：高级检索接口的输入。
# 8. AdvancedRetrievalResponse：高级检索接口的输出，包括检索结果、拼接上下文、来源和调试信息。

class RetrievalMode(str, Enum):
    """检索策略类型。继承 str 便于直接序列化为字符串。"""

    VECTOR = "vector"      # 仅使用向量语义检索
    KEYWORD = "keyword"    # 仅使用关键词检索
    HYBRID = "hybrid"      # 同时结合向量与关键词检索


@dataclass
class QueryRewriteResult:
    """查询改写后的结果。"""

    original_query: str       # 用户原始问题
    rewritten_query: str      # 改写、扩展或标准化后的查询语句
    intent: str               # 识别出的用户意图，例如“查找文档”“询问定义”
    keywords: list[str]       # 从问题中提取出的关键词
    filters: dict[str, Any] = field(default_factory=dict)
    # 可用于检索的过滤条件，例如 {"category": "技术文档", "year": 2026}


@dataclass
class MultiQueryResult:
    """一个原始问题生成多个检索查询的结果。"""

    original_query: str  # 用户原始问题
    queries: list[str]   # 扩写出的多个查询语句，用于提高召回率


@dataclass
class KeywordSearchResult:
    """关键词检索返回的一条文本块结果。"""

    chunk_id: str          # 文本块唯一 ID
    document_id: str       # 所属文档 ID
    content: str           # 文本块内容
    score: float           # 关键词匹配得分
    metadata: dict[str, Any] = field(default_factory=dict)
    # 附加元数据，例如标题、来源、页码、创建时间等


@dataclass
class HybridSearchResult:
    """混合检索后的统一结果结构。"""

    chunk_id: str          # 文本块唯一 ID
    document_id: str       # 所属文档 ID
    content: str           # 文本块正文

    vector_score: float = 0.0
    # 向量语义检索得分

    keyword_score: float = 0.0
    # 关键词检索得分

    final_score: float = 0.0
    # 综合排序得分，通常由向量分数和关键词分数加权计算得到

    metadata: dict[str, Any] = field(default_factory=dict)
    # 文档附加信息

    matched_by: list[str] = field(default_factory=list)
    # 命中来源，例如 ["vector"]、["keyword"] 或 ["vector", "keyword"]


@dataclass
class RetrievalConfig:
    """高级检索流程的配置项。"""

    mode: RetrievalMode = RetrievalMode.HYBRID
    # 检索模式，默认使用混合检索

    top_k: int = 5
    # 最终返回前 K 条结果

    candidate_k: int = 20
    # 初步召回的候选数量；后续可经重排、MMR 等步骤筛选为 top_k

    vector_weight: float = 0.7
    keyword_weight: float = 0.3
    # 混合检索时，向量得分与关键词得分的权重

    use_query_rewrite: bool = True
    # 是否先改写用户问题

    use_multi_query: bool = True
    # 是否为同一问题生成多个查询语句，提高召回率

    use_mmr: bool = True
    # 是否使用 MMR（最大边际相关性）减少结果间的内容重复

    use_rerank: bool = True
    # 是否对候选结果进行二次重排序

    min_score: float = 0.05
    # 结果保留的最低得分阈值

    max_context_chars: int = 2000
    # 最终拼接给大模型的上下文最大字符数

    metadata_filter: dict[str, Any] | None = None
    # 可选的元数据筛选条件，例如 {"document_type": "manual"}


@dataclass
class AdvancedRetrievalRequest:
    """高级检索接口的请求参数。"""

    query: str
    # 用户输入的问题

    config: RetrievalConfig = field(default_factory=RetrievalConfig)
    # 检索配置；使用 default_factory 避免多个实例共享同一个配置对象


@dataclass
class AdvancedRetrievalResponse:
    """高级检索接口的完整响应结果。"""

    original_query: str
    # 用户最初输入的问题

    rewritten_query: str
    # 实际用于检索的改写后问题

    queries: list[str]
    # 最终执行过的一个或多个查询语句

    results: list[HybridSearchResult]
    # 排序和筛选后的检索结果

    context: str
    # 根据结果拼接出的上下文，可直接提供给 LLM 生成答案

    sources: list[dict[str, Any]]
    # 引用来源信息，例如文档标题、链接、页码等

    fallback_reason: str | None = None
    # 若检索降级或失败，记录原因；正常情况为 None

    debug: dict[str, Any] = field(default_factory=dict)
    # 调试信息，例如各阶段耗时、候选数量、得分详情等