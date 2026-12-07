from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Literal

# 这段代码为文档解析系统提供了一组基础类型。
# ParsedElement 表示解析出的单个内容块，
# ParsedDocument 保存一份文档的完整解析结果，
# ParseRequest 和 ParseDirectoryResult 分别描述解析请求与批量解析汇总。
# 两个枚举类用于统一元素类型和解析状态；SUPPORTED_FILE_TYPES 列出支持的扩展名；get_file_type() 用于提取并规范化文件扩展名。



class ParsedElementType(str, Enum):
    """解析后文档元素的类型。"""

    TITLE = "title"          # 标题
    PARAGRAPH = "paragraph"  # 普通段落
    TABLE = "table"          # 表格
    LIST = "list"            # 列表
    CODE = "code"            # 代码块
    PAGE_TEXT = "page_text"  # 页面级文本
    UNKNOWN = "unknown"      # 无法识别的元素类型


class ParseStatus(str, Enum):
    """文档解析任务的执行状态。"""

    SUCCESS = "success"                  # 解析成功
    PARTIAL_SUCCESS = "partial_success"  # 部分内容解析成功
    FAILED = "failed"                    # 解析失败
    NEED_OCR = "need_ocr"                # 需要 OCR 识别，例如扫描版 PDF
    UNSUPPORTED = "unsupported"          # 文件类型不受支持


@dataclass
class ParsedElement:
    """文档中的一个解析元素，例如标题、段落或表格。"""

    element_id: str                         # 元素唯一标识
    type: ParsedElementType                 # 元素类型
    content: str                            # 元素的文本内容
    page_number: int | None = None          # 所在页码；没有页码信息时为 None
    order_index: int = 0                    # 元素在文档中的顺序索引
    metadata: dict[str, Any] = field(
        default_factory=dict
    )                                        # 额外信息；每个实例使用独立字典


@dataclass
class ParsedDocument:
    """一次文档解析得到的完整结果。"""

    document_id: str                        # 文档唯一标识
    title: str                              # 文档标题
    source_path: str                        # 原始文件路径
    file_name: str                           # 文件名
    file_type: str                           # 文件类型或扩展名
    text: str                               # 提取出的全文文本
    elements: list[ParsedElement]           # 按顺序排列的文档元素
    status: ParseStatus                     # 本次解析的状态
    metadata: dict[str, Any] = field(
        default_factory=dict
    )                                        # 文档级额外信息
    errors: list[str] = field(
        default_factory=list
    )                                        # 解析过程中遇到的错误或提示


@dataclass
class ParseRequest:
    """提交给解析流程的单个文件请求。"""

    file_path: str                           # 待解析文件的路径
    tenant_id: str = "tenant_001"           # 租户标识，默认为 tenant_001
    created_by: str = "system"              # 请求发起者，默认为 system


@dataclass
class ParseDirectoryResult:
    """批量解析目录后的汇总结果。"""

    total: int                               # 文件总数
    success: int                             # 成功解析的文件数
    failed: int                              # 解析失败的文件数
    documents: list[ParsedDocument]          # 各文件的解析结果


# 当前解析器支持的文件扩展名集合
SUPPORTED_FILE_TYPES: set[str] = {
    ".txt",
    ".md",
    ".markdown",
    ".html",
    ".htm",
    ".docx",
    ".pdf",
}


def get_file_type(file_path: str | Path) -> str:
    """获取文件扩展名，并统一转换为小写。

    例如：
        "report.PDF" -> ".pdf"
    """
    path = Path(file_path)
    return path.suffix.lower()