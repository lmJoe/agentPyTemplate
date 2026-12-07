from app.document_chunking.chunkers import (
    BaseChunker,
    CodeAwareChunker,
    ElementChunker,
    FixedSizeChunker,
    HeadingChunker,
    PageChunker,
    ParagraphChunker,
    TableAwareChunker,
)
from app.document_chunking.schemas import (
    ChunkConfig,
    ChunkStrategy,
)

# `DocumentChunkerFactory` 根据 ChunkConfig 中的 strategy 选择并创建具体切分器，例如按段落、页面、标题、表格或代码切分。
# 所有切分器都接收同一份配置，并通过 BaseChunker 接口供后续代码统一调用；遇到不支持的策略时会抛出 ValueError。
class DocumentChunkerFactory:
    """根据切分配置创建对应的文档切分器。"""

    def create_chunker(
        self,
        config: ChunkConfig,
    ) -> BaseChunker:
        """根据 config.strategy 返回对应的切分器实例。"""

        if config.strategy == ChunkStrategy.FIXED_SIZE:
            return FixedSizeChunker(config)

        if config.strategy == ChunkStrategy.PARAGRAPH:
            return ParagraphChunker(config)

        if config.strategy == ChunkStrategy.PAGE:
            return PageChunker(config)

        if config.strategy == ChunkStrategy.ELEMENT:
            return ElementChunker(config)

        if config.strategy == ChunkStrategy.HEADING:
            return HeadingChunker(config)

        if config.strategy == ChunkStrategy.TABLE_AWARE:
            return TableAwareChunker(config)

        if config.strategy == ChunkStrategy.CODE_AWARE:
            return CodeAwareChunker(config)

        # 如果传入了未支持的切分策略，则明确报错。
        raise ValueError(
            f"不支持的 Chunk 策略：{config.strategy}"
        )