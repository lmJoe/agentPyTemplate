"""Embedding 与向量检索流程使用的数据模型。"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from app.document_chunking.schemas import ChunkDocument

# 这段代码定义了向量化和向量检索流程的数据结构，包括提供方配置、待向量化的文本分块、检索请求与结果，以及索引构建统计信息。


class EmbeddingProvider(str, Enum):
    """支持的文本向量化提供方。"""

    HASH = "hash"  # 本地确定性哈希向量，适合测试或无外部依赖场景
    OPENAI = "openai"  # OpenAI Embeddings 服务
    QWEN = "qwen"  # Qwen（通义千问）向量化服务
    BGE = "bge"  # BGE 系列文本向量模型
    JINA = "jina"  # Jina Embeddings 服务


class VectorStoreProvider(str, Enum):
    """支持的向量存储后端。"""

    IN_MEMORY = "in_memory"  # 进程内存储，适合轻量测试或短期运行
    CHROMA = "chroma"  # Chroma 向量数据库
    PGVECTOR = "pgvector"  # PostgreSQL 的 pgvector 扩展
    QDRANT = "qdrant"  # Qdrant 向量数据库
    MILVUS = "milvus"  # Milvus 向量数据库
    ELASTICSEARCH = "elasticsearch"  # Elasticsearch 向量检索后端


@dataclass
class EmbeddingConfig:
    """描述向量化模型及其生成参数。"""

    provider: EmbeddingProvider = EmbeddingProvider.HASH  # 使用哪个向量化提供方
    model_name: str = "deterministic-hash-embedding"  # 提供方使用的模型名称
    dimension: int = 128  # 输出向量的维度
    normalize: bool = True  # 是否对输出向量做归一化

# EmbeddedChunk 表示一个已经向量化的 Chunk。
@dataclass
class EmbeddedChunk:
    """文本分块及其向量表示，通常作为写入向量库的记录。"""

    chunk_id: str  # 分块的唯一标识
    document_id: str  # 分块所属文档的标识
    content: str  # 分块的原始文本内容
    embedding: list[float]  # 文本对应的浮点数向量
    metadata: dict[str, Any] = field(default_factory=dict)  # 附加属性；每个实例使用独立字典


# VectorSearchResult 表示检索结果
@dataclass
class VectorSearchResult:
    """一次向量检索命中的分块及相关性分数。"""

    chunk_id: str  # 命中分块的唯一标识
    document_id: str  # 命中分块所属文档的标识
    content: str  # 命中分块的文本内容
    score: float  # 后端返回的相似度或相关性分数
    metadata: dict[str, Any] = field(default_factory=dict)  # 命中记录的附加属性


# VectorSearchRequest 表示用户查询。
@dataclass
class VectorSearchRequest:
    """向量检索的输入参数。"""

    query: str  # 待检索的自然语言查询
    top_k: int = 5  # 最多返回的结果数
    metadata_filter: dict[str, Any] | None = None  # 可选元数据过滤条件；None 表示不筛选


@dataclass
class VectorSearchResponse:
    """向量检索的完整响应。"""

    query: str  # 本次检索使用的查询文本
    top_k: int  # 本次请求的结果数量上限
    results: list[VectorSearchResult]  # 按检索相关性组织的命中结果


@dataclass
class IndexBuildResult:
    """构建向量索引后的统计信息和提示。"""

    total_chunks: int  # 输入的分块总数
    embedded_chunks: int  # 成功生成向量的分块数
    provider: EmbeddingProvider  # 本次使用的向量化提供方
    vector_store: VectorStoreProvider  # 本次写入的向量存储后端
    warnings: list[str] = field(default_factory=list)  # 构建期间产生的非致命提示


# EmbeddingConfig 表示使用什么 embedding 模型


@dataclass
class ChunkEmbeddingRequest:
    """请求将一个文档分块按指定配置转换为向量。"""

    chunk: ChunkDocument  # 待处理的分块对象
    config: EmbeddingConfig  # 本次向量化采用的配置