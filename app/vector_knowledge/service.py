from app.document_chunking.schemas import (
    ChunkConfig,
    ChunkDocument,
    ChunkStrategy,
)
from app.document_chunking.service import document_chunking_service
from app.document_parsing.service import document_parsing_service
from app.vector_knowledge.embedding import EmbeddingModelFactory
from app.vector_knowledge.schemas import (
    EmbeddedChunk,
    EmbeddingConfig,
    IndexBuildResult,
    VectorSearchRequest,
    VectorSearchResponse,
    VectorStoreProvider,
)
from app.vector_knowledge.vector_store import InMemoryVectorStore


# EmbeddingService负责：
# 文本向量化
# Chunk 向量化

class EmbeddingService:
    """封装文本和文档分块的向量化操作。"""

    def __init__(
        self,
        config: EmbeddingConfig | None = None,
    ):
        """使用指定配置创建向量模型；未传配置时采用默认配置。"""
        self.config = config or EmbeddingConfig()
        self.model = EmbeddingModelFactory().create(self.config)

    def embed_text(
        self,
        text: str,
    ) -> list[float]:
        """将单段文本转换为向量。"""
        return self.model.embed_text(text)

    def embed_chunks(
        self,
        chunks: list[ChunkDocument],
    ) -> list[EmbeddedChunk]:
        """将多个文档分块向量化，并保留分块信息和模型元数据。"""
        texts = [
            chunk.content
            for chunk in chunks
        ]

        # 批量生成向量，顺序与 texts 保持一致
        embeddings = self.model.embed_texts(texts)

        embedded_chunks: list[EmbeddedChunk] = []

        for chunk, embedding in zip(chunks, embeddings):
            embedded_chunks.append(
                EmbeddedChunk(
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    content=chunk.content,
                    embedding=embedding,
                    metadata={
                        **chunk.metadata,  # 保留分块原有的元数据
                        "embedding_provider": self.config.provider.value,
                        "embedding_model": self.config.model_name,
                        "embedding_dimension": self.config.dimension,
                    },
                )
            )

        return embedded_chunks

# VectorKnowledgeService负责
# 解析文件
# 切 Chunk
# Embedding
# 写入向量库
# 检索
class VectorKnowledgeService:
    """提供知识库索引构建、检索和清理功能。"""

    def __init__(self):
        """初始化向量化服务和内存向量存储。"""
        self.embedding_service = EmbeddingService()
        self.vector_store = InMemoryVectorStore()

    def index_chunks(
        self,
        chunks: list[ChunkDocument],
    ) -> IndexBuildResult:
        """向量化现有分块，将结果写入向量库并返回构建统计。"""
        embedded_chunks = self.embedding_service.embed_chunks(
            chunks
        )

        self.vector_store.add_many(
            embedded_chunks
        )

        return IndexBuildResult(
            total_chunks=len(chunks),
            embedded_chunks=len(embedded_chunks),
            provider=self.embedding_service.config.provider,
            vector_store=VectorStoreProvider.IN_MEMORY,
            warnings=[
                "当前使用 InMemoryVectorStore，仅适合教学和本地 Demo。"
            ],
        )

    def index_file(
        self,
        file_path: str,
        tenant_id: str = "tenant_001",
        created_by: str = "system",
        chunk_strategy: ChunkStrategy = ChunkStrategy.HEADING,
        chunk_size: int = 500,
        chunk_overlap: int = 80,
    ) -> IndexBuildResult:
        """解析文件、切分文档，再将生成的分块加入向量索引。"""
        parsed_document = document_parsing_service.parse_file(
            file_path=file_path,
            tenant_id=tenant_id,
            created_by=created_by,
        )

        # 根据指定策略和分块参数切分解析后的文档
        chunk_result = document_chunking_service.split_document(
            parsed_document,
            config=ChunkConfig(
                strategy=chunk_strategy,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                min_chunk_size=10,
            ),
        )

        return self.index_chunks(
            chunk_result.chunks
        )

    def search(
        self,
        request: VectorSearchRequest,
    ) -> VectorSearchResponse:
        """向量化查询文本，在索引中搜索并返回匹配结果。"""
        query_embedding = self.embedding_service.embed_text(
            request.query
        )

        results = self.vector_store.similarity_search(
            query_embedding=query_embedding,
            top_k=request.top_k,
            metadata_filter=request.metadata_filter,
        )

        return VectorSearchResponse(
            query=request.query,
            top_k=request.top_k,
            results=results,
        )

    def clear_index(self) -> None:
        """清空当前向量索引。"""
        self.vector_store.clear()

    def count(self) -> int:
        """返回当前索引中的分块数量。"""
        return self.vector_store.count()


# 创建模块级服务实例，供应用其他部分直接导入使用
vector_knowledge_service = VectorKnowledgeService()