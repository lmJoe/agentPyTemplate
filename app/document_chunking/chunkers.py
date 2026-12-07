import re
from abc import ABC, abstractmethod

from app.document_chunking.schemas import (
    ChunkConfig,
    ChunkDocument,
    ChunkResult,
    ChunkStrategy,
)
from app.document_parsing.schemas import (
    ParsedDocument,
    ParsedElement,
    ParsedElementType,
)
# `BaseChunker` 为不同切分策略提供共用基础功能。初始化时会检查切片长度和重叠长度配置；
# 子类需要实现 split()。其他方法负责生成切片 ID、构造切片元数据、创建 ChunkDocument，以及判断切片是否达到最小长度。

class BaseChunker(ABC):
    """切分器的抽象基类，提供通用校验和切片构造方法。"""

    def __init__(
        self,
        config: ChunkConfig,
    ):
        # 校验切片长度配置，避免出现无效参数。
        if config.chunk_size <= 0:
            raise ValueError("chunk_size 必须大于 0")

        if config.chunk_overlap < 0:
            raise ValueError("chunk_overlap 不能小于 0")

        if config.chunk_overlap >= config.chunk_size:
            raise ValueError("chunk_overlap 必须小于 chunk_size")

        self.config = config  # 保存切分配置，供子类使用

    @abstractmethod
    def split(
        self,
        document: ParsedDocument,
    ) -> ChunkResult:
        """切分文档并返回结果；具体切分方式由子类实现。"""
        raise NotImplementedError

    def build_chunk_id(
        self,
        document_id: str,
        chunk_index: int,
    ) -> str:
        """根据文档 ID 和切片序号生成切片 ID。"""
        return f"{document_id}_chunk_{chunk_index}"

    def build_base_metadata(
        self,
        document: ParsedDocument,
        chunk_index: int,
    ) -> dict:
        """构造切片共用的元数据，并附加文档和切片信息。"""

        metadata = {
            **document.metadata,                # 复制来源文档的元数据
            "document_id": document.document_id,
            "document_title": document.title,
            "file_name": document.file_name,
            "file_type": document.file_type,
            "source_path": document.source_path,
            "chunk_index": chunk_index,
        }

        return metadata

    def create_chunk(
        self,
        document: ParsedDocument,
        content: str,
        chunk_index: int,
        strategy: ChunkStrategy,
        extra_metadata: dict | None = None,
    ) -> ChunkDocument:
        """创建一个切片，并组合基础元数据和额外元数据。"""

        # 根据来源文档和切片序号生成基础元数据。
        metadata = self.build_base_metadata(
            document=document,
            chunk_index=chunk_index,
        )

        # 如果调用方提供了额外信息，将其合并到切片元数据中。
        if extra_metadata:
            metadata.update(extra_metadata)

        # 创建并返回标准化的切片对象。
        return ChunkDocument(
            chunk_id=self.build_chunk_id(
                document.document_id,
                chunk_index,
            ),
            document_id=document.document_id,
            title=document.title,
            content=content.strip(),  # 去掉切片首尾空白
            chunk_index=chunk_index,
            strategy=strategy,
            metadata=metadata,
        )

    def should_keep_chunk(
        self,
        content: str,
    ) -> bool:
        """判断切片去掉首尾空白后，是否达到最小长度要求。"""
        return len(content.strip()) >= self.config.min_chunk_size


# `FixedSizeChunker` 按 chunk_size 指定的字符数切分文档全文。相邻切片会保留 chunk_overlap 个字符的重叠，帮助减少内容在切片边界处被截断带来的上下文损失。每个切片还会记录它在原文中的起止字符位置。

# 低于 min_chunk_size 的切片会被跳过。结果中的提示说明：固定长度切分实现简单，适合作为教学示例或兜底方案，但可能从句子、段落中间截断内容。

# 固定长度切分最简单。
# 缺点:它不理解标题、段落、表格、语义。所以真实项目里，它适合当兜底方案，而不是默认方案比如解析后的文本没有结构，才考虑固定长度切。
class FixedSizeChunker(BaseChunker):
    """按固定字符长度切分文档的切分器。"""

    def split(
        self,
        document: ParsedDocument,
    ) -> ChunkResult:
        """按配置的切片长度切分全文，并在相邻切片之间保留重叠文本。"""

        text = document.text
        chunks: list[ChunkDocument] = []

        start = 0          # 当前切片的起始字符位置
        chunk_index = 0     # 当前切片的序号

        # 从文档开头开始，逐段截取文本。
        while start < len(text):
            end = start + self.config.chunk_size
            content = text[start:end]

            # 只保留达到最小长度要求的切片。
            if self.should_keep_chunk(content):
                chunks.append(
                    self.create_chunk(
                        document=document,
                        content=content,
                        chunk_index=chunk_index,
                        strategy=ChunkStrategy.FIXED_SIZE,
                        extra_metadata={
                            # 记录该切片在原文中的字符范围，便于追溯。
                            "start_char": start,
                            "end_char": min(end, len(text)),
                        },
                    )
                )
                chunk_index += 1

            # 已经处理到文档末尾时，结束循环。
            if end >= len(text):
                break

            # 下一个切片从当前切片末尾往回移动一段距离，
            # 使相邻切片共享 chunk_overlap 个字符。
            start = end - self.config.chunk_overlap

        # 返回切分结果，并附上一条策略使用提示。
        return ChunkResult(
            document_id=document.document_id,
            title=document.title,
            total_chunks=len(chunks),
            strategy=ChunkStrategy.FIXED_SIZE,
            chunks=chunks,
            warnings=[
                "FixedSizeChunker 只适合教学或兜底，不建议作为企业默认策略。"
            ],
        )



# `ParagraphChunker` 先按空行把全文拆成段落，再依次将段落组合成切片，尽量保持段落完整。加入新段落后若会超过 chunk_size，就先保存当前切片；
# 如果启用了重叠，则把上一片的最后一个段落带到下一片作为上下文。每个切片的元数据会记录其中的段落数。

# 段落切分比固定长度更自然
# 它尽量不打断段落。适合：制度文档,FAQ 文档,普通说明文档,售后规则,员工手册
# 如果某个段落特别长，还是可能超过 chunk_size。
# 所以生产环境通常会组合：先按结构切,再对过长块做递归切分
class ParagraphChunker(BaseChunker):
    """按段落组合切分文档的切分器。"""

    def split(
        self,
        document: ParsedDocument,
    ) -> ChunkResult:
        """尽量不拆开段落，将多个段落组合成不超过目标长度的切片。"""

        # 按空行分割全文，并去掉空段落及段落首尾的空白。
        paragraphs = [
            paragraph.strip()
            for paragraph in re.split(r"\n\s*\n", document.text)
            if paragraph.strip()
        ]

        chunks: list[ChunkDocument] = []  # 保存生成的切片
        current_parts: list[str] = []     # 当前切片中已收集的段落
        current_size = 0                  # 当前切片的字符数
        chunk_index = 0                   # 下一个切片的序号

        for paragraph in paragraphs:
            paragraph_size = len(paragraph)

            # 加入新段落后会超过目标长度时，先保存当前切片。
            if current_parts and current_size + paragraph_size > self.config.chunk_size:
                content = "\n\n".join(current_parts)

                # 只保留达到最小长度要求的切片。
                if self.should_keep_chunk(content):
                    chunks.append(
                        self.create_chunk(
                            document=document,
                            content=content,
                            chunk_index=chunk_index,
                            strategy=ChunkStrategy.PARAGRAPH,
                            extra_metadata={
                                "paragraph_count": len(current_parts),
                            },
                        )
                    )
                    chunk_index += 1

                # 如果启用了重叠，则把当前切片的最后一个段落
                # 留作下一片的上下文；否则从空内容开始。
                if self.config.chunk_overlap > 0 and current_parts:
                    current_parts = [current_parts[-1]]
                    current_size = len(current_parts[-1])
                else:
                    current_parts = []
                    current_size = 0

            # 将当前段落加入正在构建的切片。
            current_parts.append(paragraph)
            current_size += paragraph_size

        # 循环结束后，保存尚未处理的最后一组段落。
        if current_parts:
            content = "\n\n".join(current_parts)

            if self.should_keep_chunk(content):
                chunks.append(
                    self.create_chunk(
                        document=document,
                        content=content,
                        chunk_index=chunk_index,
                        strategy=ChunkStrategy.PARAGRAPH,
                        extra_metadata={
                            "paragraph_count": len(current_parts),
                        },
                    )
                )

        # 返回所有切片及本次使用的策略。
        return ChunkResult(
            document_id=document.document_id,
            title=document.title,
            total_chunks=len(chunks),
            strategy=ChunkStrategy.PARAGRAPH,
            chunks=chunks,
        )
    


# 按页切适合 PDF。
# 优点是来源引用很清楚：第几页
# 缺点是页本身不一定是语义边界。一个章节可能跨多页。一个页面也可能包含多个主题。所以按页切适合：需要强来源追踪的 PDF 场景

class PageChunker(BaseChunker):
    """按页切分文档的切分器，适合带页码信息的文档。"""

    def split(
        self,
        document: ParsedDocument,
    ) -> ChunkResult:
        """将每个带页码的文档元素作为一个候选切片。"""

        chunks: list[ChunkDocument] = []
        chunk_index = 0

        # 只选取带有页码信息的元素。
        page_elements = [
            element
            for element in document.elements
            if element.page_number is not None
        ]

        # 没有页码信息时无法按页切分，返回空结果并附上提示。
        if not page_elements:
            return ChunkResult(
                document_id=document.document_id,
                title=document.title,
                total_chunks=0,
                strategy=ChunkStrategy.PAGE,
                chunks=[],
                warnings=["当前文档没有 page_number，无法按页切分。"],
            )

        # 逐个处理带页码的元素。
        for element in page_elements:
            content = element.content

            # 跳过未达到最小长度要求的内容。
            if not self.should_keep_chunk(content):
                continue

            # 将当前元素内容创建为一个页面切片，并保存来源信息。
            chunks.append(
                self.create_chunk(
                    document=document,
                    content=content,
                    chunk_index=chunk_index,
                    strategy=ChunkStrategy.PAGE,
                    extra_metadata={
                        "page_number": element.page_number,  # 来源页码
                        "element_id": element.element_id,    # 来源元素 ID
                        "element_type": element.type.value,  # 来源元素类型
                    },
                )
            )

            # 为下一个切片递增序号。
            chunk_index += 1

        # 返回所有页面切片及本次使用的策略。
        return ChunkResult(
            document_id=document.document_id,
            title=document.title,
            total_chunks=len(chunks),
            strategy=ChunkStrategy.PAGE,
            chunks=chunks,
        )


# ElementChunker 是直接按上一章解析出来的元素切。
# 比如:一个标题,一个段落,一个表格,一个代码块,一页文本
# 优点是结构清楚。
# 缺点是有些 element 可能太短。
# 比如标题单独成为一个 Chunk，语义不完整。
# 所以后面我们会做 HeadingChunker，把标题和下面的段落合并。
class ElementChunker(BaseChunker):
    """按解析出的文档元素逐个切分的切分器。"""

    def split(
        self,
        document: ParsedDocument,
    ) -> ChunkResult:
        """将每个达到最小长度要求的文档元素作为一个切片。"""

        chunks: list[ChunkDocument] = []
        chunk_index = 0

        # 按原有顺序遍历文档中的标题、段落、表格等元素。
        for element in document.elements:
            content = element.content

            # 跳过低于最小长度要求的元素。
            if not self.should_keep_chunk(content):
                continue

            # 将当前元素创建为一个切片，并保存其来源信息。
            chunks.append(
                self.create_chunk(
                    document=document,
                    content=content,
                    chunk_index=chunk_index,
                    strategy=ChunkStrategy.ELEMENT,
                    extra_metadata={
                        "element_id": element.element_id,      # 来源元素 ID
                        "element_type": element.type.value,    # 来源元素类型
                        "page_number": element.page_number,    # 来源页码
                        "order_index": element.order_index,    # 元素在文档中的顺序
                    },
                )
            )

            # 更新切片序号。
            chunk_index += 1

        # 返回生成的切片及汇总信息。
        return ChunkResult(
            document_id=document.document_id,
            title=document.title,
            total_chunks=len(chunks),
            strategy=ChunkStrategy.ELEMENT,
            chunks=chunks,
        )


# 标题 + 标题下面的正文 作为一个 Chunk。保证上下文完整。
class HeadingChunker(BaseChunker):
    """按标题组织内容并切分文档的切分器。"""

    def split(
        self,
        document: ParsedDocument,
    ) -> ChunkResult:
        """遇到标题时开始新的内容组，并在达到目标长度时保存切片。"""

        chunks: list[ChunkDocument] = []
        current_heading = document.title           # 当前内容组所属标题
        current_parts: list[str] = []              # 当前切片的文本片段
        current_element_ids: list[str] = []         # 当前切片包含的来源元素 ID
        current_page_numbers: set[int] = set()      # 当前切片涉及的页码
        chunk_index = 0

        def flush_current():
            """将当前收集的内容保存为切片，然后清空当前内容。"""

            nonlocal chunk_index
            nonlocal current_parts
            nonlocal current_element_ids
            nonlocal current_page_numbers

            # 当前没有内容时，无需生成切片。
            if not current_parts:
                return

            # 用空行连接各段内容。
            content = "\n\n".join(current_parts)

            # 内容未达到最小长度时不生成切片，但仍清空当前内容。
            if not self.should_keep_chunk(content):
                current_parts = []
                current_element_ids = []
                current_page_numbers = set()
                return

            # 创建切片，并记录标题、来源元素和页码信息。
            chunks.append(
                self.create_chunk(
                    document=document,
                    content=content,
                    chunk_index=chunk_index,
                    strategy=ChunkStrategy.HEADING,
                    extra_metadata={
                        "heading": current_heading,
                        "element_ids": current_element_ids,
                        "page_numbers": sorted(current_page_numbers),
                    },
                )
            )

            # 更新切片序号，并清空当前组的内容及来源信息。
            chunk_index += 1
            current_parts = []
            current_element_ids = []
            current_page_numbers = set()

        # 按文档元素顺序处理内容。
        for element in document.elements:
            # 遇到标题元素时，先保存上一组，再开始新的标题组。
            if element.type == ParsedElementType.TITLE:
                flush_current()
                current_heading = element.content

                # 将标题本身也放入新组，便于切片保留标题上下文。
                current_parts = [element.content]
                current_element_ids = [element.element_id]

                if element.page_number:
                    current_page_numbers.add(element.page_number)

                continue

            # 非标题元素加入当前标题组。
            current_parts.append(element.content)
            current_element_ids.append(element.element_id)

            # 收集当前切片涉及的页码。
            if element.page_number:
                current_page_numbers.add(element.page_number)

            # 计算当前内容的字符数。
            current_content_size = len("\n\n".join(current_parts))

            # 达到目标长度后保存当前切片。
            if current_content_size >= self.config.chunk_size:
                flush_current()

                # 启用重叠时，在下一片开头加入当前标题作为上下文。
                if self.config.chunk_overlap > 0:
                    current_parts = [f"上级标题：{current_heading}"]
                    current_element_ids = []
                    current_page_numbers = set()

        # 循环结束后保存最后一组尚未输出的内容。
        flush_current()

        return ChunkResult(
            document_id=document.document_id,
            title=document.title,
            total_chunks=len(chunks),
            strategy=ChunkStrategy.HEADING,
            chunks=chunks,
        )

# 表格要尽量保持完整。
# 企业文档里很多关键信息在表格里
# 报销标准
# 会员等级权益
# 退款时效
# SLA
# 价格表
# 权限矩阵
# 把表格硬切成几段，很容易丢掉行列关系。
# TableAwareChunker 的策略是：表格尽量作为独立 Chunk，正文另外合并
class TableAwareChunker(BaseChunker):
    """识别表格元素，并将表格与普通文本分开切分。"""

    def split(
        self,
        document: ParsedDocument,
    ) -> ChunkResult:
        """将表格元素单独作为切片，其他元素合并为文本切片。"""

        chunks: list[ChunkDocument] = []
        chunk_index = 0
        text_buffer: list[str] = []  # 暂存普通文本元素

        def flush_text_buffer():
            """将缓冲的普通文本合并为一个切片。"""

            nonlocal chunk_index, text_buffer

            # 没有待处理的文本时，不生成切片。
            if not text_buffer:
                return

            content = "\n\n".join(text_buffer)

            # 只保留达到最小长度要求的文本切片。
            if self.should_keep_chunk(content):
                chunks.append(
                    self.create_chunk(
                        document=document,
                        content=content,
                        chunk_index=chunk_index,
                        strategy=ChunkStrategy.TABLE_AWARE,
                        extra_metadata={
                            "chunk_content_type": "text",
                        },
                    )
                )
                chunk_index += 1

            # 清空缓冲区，开始收集下一组文本。
            text_buffer = []

        # 按文档元素顺序处理内容。
        for element in document.elements:
            if element.type == ParsedElementType.TABLE:
                # 遇到表格时，先保存之前积累的普通文本。
                flush_text_buffer()

                # 表格元素单独作为一个切片，保留其来源信息。
                if self.should_keep_chunk(element.content):
                    chunks.append(
                        self.create_chunk(
                            document=document,
                            content=element.content,
                            chunk_index=chunk_index,
                            strategy=ChunkStrategy.TABLE_AWARE,
                            extra_metadata={
                                "chunk_content_type": "table",
                                "element_id": element.element_id,
                                "page_number": element.page_number,
                                "order_index": element.order_index,
                            },
                        )
                    )
                    chunk_index += 1

                # 表格已单独处理，继续检查下一个元素。
                continue

            # 非表格元素暂存为普通文本。
            text_buffer.append(element.content)

            # 普通文本达到目标长度后，合并保存为一个切片。
            if len("\n\n".join(text_buffer)) >= self.config.chunk_size:
                flush_text_buffer()

        # 循环结束后，保存剩余的普通文本。
        flush_text_buffer()

        return ChunkResult(
            document_id=document.document_id,
            title=document.title,
            total_chunks=len(chunks),
            strategy=ChunkStrategy.TABLE_AWARE,
            chunks=chunks,
        )



# 代码文档不能乱切。
# 不能把函数签名和函数体切开。
# 技术文档里经常有代码块。
# 如果代码块被切碎，后面问代码问题时召回质量会很差。
# LangChain 也支持代码切分，可以通过 RecursiveCharacterTextSplitter.from_language(...) 按 Python、JS、Markdown 等语言的结构进行切分。
class CodeAwareChunker(BaseChunker):
    """识别代码元素，并尽量让代码与普通文本分开切分。"""

    def split(
        self,
        document: ParsedDocument,
    ) -> ChunkResult:
        """将代码元素单独作为切片，其他元素组合成文本切片。"""

        chunks: list[ChunkDocument] = []
        chunk_index = 0
        text_buffer: list[str] = []  # 暂存普通文本元素

        def flush_text_buffer():
            """将缓冲的普通文本合并为一个切片。"""

            nonlocal chunk_index, text_buffer

            # 没有待处理的文本时，无需生成切片。
            if not text_buffer:
                return

            content = "\n\n".join(text_buffer)

            # 只保留达到最小长度的文本切片。
            if self.should_keep_chunk(content):
                chunks.append(
                    self.create_chunk(
                        document=document,
                        content=content,
                        chunk_index=chunk_index,
                        strategy=ChunkStrategy.CODE_AWARE,
                        extra_metadata={
                            "chunk_content_type": "text",
                        },
                    )
                )
                chunk_index += 1

            # 无论是否生成切片，都清空缓冲区。
            text_buffer = []

        # 按解析后的文档顺序处理各个元素。
        for element in document.elements:
            if element.type == ParsedElementType.CODE:
                # 先保存代码块之前积累的普通文本。
                flush_text_buffer()

                # 代码元素单独作为一个切片，尽量保持代码块完整。
                if self.should_keep_chunk(element.content):
                    chunks.append(
                        self.create_chunk(
                            document=document,
                            content=element.content,
                            chunk_index=chunk_index,
                            strategy=ChunkStrategy.CODE_AWARE,
                            extra_metadata={
                                "chunk_content_type": "code",
                                "element_id": element.element_id,
                                "language": element.metadata.get("language"),
                            },
                        )
                    )
                    chunk_index += 1

                # 代码元素已处理，继续检查下一个元素。
                continue

            # 非代码元素暂存为普通文本。
            text_buffer.append(element.content)

            # 普通文本达到目标长度后，保存为一个切片。
            if len("\n\n".join(text_buffer)) >= self.config.chunk_size:
                flush_text_buffer()

        # 循环结束后，保存剩余的普通文本。
        flush_text_buffer()

        return ChunkResult(
            document_id=document.document_id,
            title=document.title,
            total_chunks=len(chunks),
            strategy=ChunkStrategy.CODE_AWARE,
            chunks=chunks,
        )
    

