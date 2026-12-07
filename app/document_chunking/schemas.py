from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from app.document_parsing.schemas import ParsedDocument


# 这段代码定义了文档切分模块所需的数据结构。
# ChunkStrategy 列出可选的切分方式；
# ChunkConfig 保存切分参数；
# ChunkDocument 表示单个切片；
# ChunkResult 汇总一份文档的切分结果；
# ChunkRequest 则把待切分的文档和配置组合成一次请求。


class ChunkStrategy(str, Enum):
    """文档切分策略。"""

    FIXED_SIZE = "fixed_size"  # 按固定字符数切分
    PARAGRAPH = "paragraph"    # 按段落切分
    PAGE = "page"              # 按页面切分
    ELEMENT = "element"        # 按解析出的文档元素切分
    HEADING = "heading"        # 根据标题组织内容后切分
    TABLE_AWARE = "table_aware"  # 尽量保持表格内容结构完整
    CODE_AWARE = "code_aware"    # 尽量保持代码块结构完整


@dataclass
class ChunkConfig:
    """文档切分参数配置。"""

    strategy: ChunkStrategy = ChunkStrategy.PARAGRAPH  # 默认按段落切分
    chunk_size: int = 500          # 目标切片长度
    chunk_overlap: int = 80         # 相邻切片之间的重叠长度
    min_chunk_size: int = 30        # 切片允许的最小长度
    preserve_metadata: bool = True  # 是否将来源元数据保留到切片中


@dataclass
class ChunkDocument:
    """切分后得到的单个文本块。"""

    chunk_id: str                   # 切片唯一标识
    document_id: str                # 来源文档 ID
    title: str                      # 来源文档标题
    content: str                    # 当前切片的文本内容
    chunk_index: int                # 切片在文档中的顺序索引
    strategy: ChunkStrategy         # 使用的切分策略
    metadata: dict[str, Any] = field(
        default_factory=dict
    )                               # 切片的附加信息；每个实例使用独立字典


@dataclass
class ChunkResult:
    """一份文档的切分汇总结果。"""

    document_id: str                # 来源文档 ID
    title: str                      # 来源文档标题
    total_chunks: int               # 生成的切片总数
    strategy: ChunkStrategy         # 本次使用的切分策略
    chunks: list[ChunkDocument]     # 所有切片
    warnings: list[str] = field(
        default_factory=list
    )                               # 切分过程中的提示信息


@dataclass
class ChunkRequest:
    """文档切分请求，包含解析结果和切分配置。"""

    parsed_document: ParsedDocument  # 待切分的解析结果
    config: ChunkConfig             # 本次切分使用的配置