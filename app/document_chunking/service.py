from app.document_chunking.chunker_factory import DocumentChunkerFactory
from app.document_chunking.schemas import (
    ChunkConfig,
    ChunkResult,
    ChunkStrategy,
)
from app.document_parsing.schemas import ParsedDocument


class DocumentChunkingService:
    """协调文档切分流程的服务类。"""

    def __init__(self):
        # 创建切分器工厂，由工厂根据配置选择具体切分器。
        self.factory = DocumentChunkerFactory()

    def split_document(
        self,
        document: ParsedDocument,
        config: ChunkConfig | None = None,
    ) -> ChunkResult:
        """根据配置切分文档；未提供配置时使用默认的段落策略。"""

        if config is None:
            config = ChunkConfig(
                strategy=ChunkStrategy.PARAGRAPH,  # 默认按段落切分
                chunk_size=500,                    # 每个切片的目标长度
                chunk_overlap=80,                  # 相邻切片的重叠长度
            )

        # 根据策略和参数创建对应的切分器。
        chunker = self.factory.create_chunker(config)

        # 执行切分并返回结果。
        return chunker.split(document)

    def split_with_strategy(
        self,
        document: ParsedDocument,
        strategy: ChunkStrategy,
        chunk_size: int = 500,
        chunk_overlap: int = 80,
        min_chunk_size: int = 30,
    ) -> ChunkResult:
        """通过独立参数指定切分策略及切分长度。"""

        # 将传入的参数组装成统一的切分配置对象。
        config = ChunkConfig(
            strategy=strategy,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            min_chunk_size=min_chunk_size,
        )

        # 复用统一的文档切分入口。
        return self.split_document(
            document=document,
            config=config,
        )


# 创建服务实例，供其他模块直接导入并调用。
document_chunking_service = DocumentChunkingService()