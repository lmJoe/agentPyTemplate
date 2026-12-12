from dataclasses import dataclass, field  # 快速定义数据类；field 用于配置字段默认值
from enum import Enum                     # 定义枚举类型
from typing import Any                    # 表示任意类型的数据

# 这段代码定义了一组“知识库问答系统”的数据模型，用于描述文档、检索来源、问答请求/响应、查询日志和用户反馈等信息。
# 底层模块负责能力，业务 Schema 负责项目表达。
# 整体流程可以理解为：

# 上传文档 → 解析/切块/向量化/索引 → 用户提问 → 检索相关文本块 → 生成回答 → 记录日志与反馈

# 其中：
# - Enum：限制状态和评价只能使用预定义值，避免写错字符串。
# - @dataclass：自动生成初始化方法、打印方法和比较方法，适合保存结构化数据。
# - field(default_factory=dict/list)：为每个对象创建独立的字典或列表，避免实例之间意外共享数据。
# - str | None：表示该字段可以是字符串，也可以为空；需要 Python 3.10+。


class KnowledgeDocumentStatus(str, Enum):
    """知识库文档在处理流程中的状态。"""

    UPLOADED = "uploaded"     # 文件已上传
    PARSING = "parsing"       # 正在解析文件内容
    PARSED = "parsed"         # 文件解析完成
    CHUNKING = "chunking"     # 正在将内容切分为文本块
    EMBEDDING = "embedding"   # 正在生成文本向量
    INDEXED = "indexed"       # 已建立索引，可被检索
    FAILED = "failed"         # 处理失败


class FeedbackRating(str, Enum):
    """用户对知识库问答结果的评价。"""

    GOOD = "good"        # 回答有帮助
    BAD = "bad"          # 回答没有帮助
    UNKNOWN = "unknown"  # 未知或未评价


@dataclass
class KnowledgeDocumentRecord:
    """保存单个知识库文档的基本信息及处理状态。"""

    document_id: str                         # 文档唯一 ID
    tenant_id: str                           # 所属租户/组织 ID，用于数据隔离
    title: str                               # 文档标题
    file_name: str                           # 原始文件名
    file_path: str                           # 文件存储路径
    file_type: str                           # 文件类型，例如 pdf、docx、md
    status: KnowledgeDocumentStatus          # 文档当前处理状态
    chunk_count: int = 0                     # 文档被切分出的文本块数量
    error_message: str | None = None         # 失败时记录错误原因
    metadata: dict[str, Any] = field(default_factory=dict)
    # 扩展元数据，例如作者、标签、上传时间等；default_factory 避免多个实例共享同一个字典


@dataclass
class KnowledgeSource:
    """表示一次检索命中的知识片段及其来源信息。"""

    chunk_id: str                            # 命中的文本块 ID
    document_id: str                         # 文本块所属文档 ID
    source_path: str | None                  # 原始文件路径，可为空
    heading: str | None                      # 文本块所在章节标题，可为空
    page_number: int | None                  # 所在页码，可为空
    score: float                             # 检索相似度/相关性分数
    matched_by: list[str] = field(default_factory=list)
    # 命中方式，例如 ["vector", "keyword"]


@dataclass
class KnowledgeChatRequest:
    """知识库问答请求参数。"""

    question: str                            # 用户问题
    tenant_id: str = "tenant_001"            # 租户 ID，默认租户
    user_id: str = "anonymous"               # 用户 ID，默认匿名用户
    top_k: int = 3                           # 最多召回多少个相关文本块
    metadata_filter: dict[str, Any] | None = None
    # 可选的元数据筛选条件，例如 {"category": "产品文档"}


@dataclass
class KnowledgeChatResponse:
    """知识库问答返回结果。"""

    query_id: str                            # 本次查询唯一 ID
    question: str                            # 用户原始问题
    answer: str                              # 系统生成的回答
    sources: list[KnowledgeSource]           # 回答依据的检索来源
    context: str                             # 传给大模型的上下文内容
    fallback_reason: str | None = None       # 无法正常回答时的降级原因
    debug: dict[str, Any] = field(default_factory=dict)
    # 调试信息，例如检索耗时、模型名称、召回参数等


@dataclass
class KnowledgeQueryLog:
    """记录一次完整的知识库问答过程，便于审计和分析。"""

    query_id: str                            # 查询唯一 ID
    tenant_id: str                           # 租户 ID
    user_id: str                             # 用户 ID
    question: str                            # 用户问题
    answer: str                              # 系统回答
    retrieved_chunk_ids: list[str]           # 被召回的文本块 ID 列表
    retrieved_scores: list[float]            # 各文本块对应的相似度分数
    sources: list[dict[str, Any]]            # 来源信息列表
    fallback_reason: str | None              # 降级原因，没有则为 None
    metadata_filter: dict[str, Any] | None = None
    # 本次查询使用的元数据过滤条件


@dataclass
class KnowledgeFeedback:
    """保存用户对某次问答结果的反馈。"""

    feedback_id: str                         # 反馈记录唯一 ID
    query_id: str                            # 对应的问答查询 ID
    tenant_id: str                           # 租户 ID
    user_id: str                             # 提交反馈的用户 ID
    rating: FeedbackRating                   # 好评、差评或未知
    comment: str = ""                        # 用户补充说明


@dataclass
class IndexFileResult:
    """文件索引操作的返回结果。"""

    document: KnowledgeDocumentRecord        # 已处理的文档记录
    chunk_count: int                         # 实际生成的文本块数量
    message: str                             # 操作结果说明


@dataclass
class KnowledgeBaseStats:
    """知识库的统计信息。"""

    document_count: int                      # 文档总数
    indexed_document_count: int              # 已完成索引的文档数
    query_count: int                         # 问答查询总次数
    feedback_count: int                      # 用户反馈总数