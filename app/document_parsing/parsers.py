import hashlib
from abc import ABC, abstractmethod
from pathlib import Path
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
import fitz

from app.document_parsing.cleaner import TextCleaner
from app.document_parsing.schemas import (
    ParsedDocument,
    ParsedElement,
    ParsedElementType,
    ParseStatus,
)

# build_document_id() 根据文件名、大小和修改时间生成文档标识。
# BaseDocumentParser 定义解析器的通用接口，并提供文本清理器和通用元数据构造方法。
# TxtDocumentParser 实现纯文本文件解析：优先按 UTF-8 读取，失败时尝试 GBK，清理文本后生成 ParsedDocument。
# 若清理后的文本为空，结果状态会设为 FAILED，并记录“文本内容为空”。


def build_document_id(
    file_path: str | Path,
) -> str:
    """根据文件名、大小和修改时间生成文档 ID。"""

    path = Path(file_path)

    # 将文件名、文件大小和最后修改时间组合成待哈希字符串。
    # 文件属性变化时，生成的 ID 通常也会变化。
    raw = f"{path.name}:{path.stat().st_size}:{path.stat().st_mtime}"

    # 使用 MD5 生成固定长度的十六进制字符串，作为文档标识。
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


class BaseDocumentParser(ABC):
    """文档解析器的抽象基类，提供通用工具和解析接口。"""

    def __init__(self):
        # 创建文本清理器，供具体解析器复用。
        self.cleaner = TextCleaner()

    @abstractmethod
    def parse(
        self,
        file_path: str | Path,
        tenant_id: str = "tenant_001",
        created_by: str = "system",
    ) -> ParsedDocument:
        """解析文件并返回标准化的文档结果。

        子类必须实现此方法。
        """
        raise NotImplementedError

    def build_base_metadata(
        self,
        file_path: str | Path,
        tenant_id: str,
        created_by: str,
    ) -> dict:
        """构造各类解析器通用的文档元数据。"""

        path = Path(file_path)

        return {
            "tenant_id": tenant_id,                  # 所属租户
            "created_by": created_by,                # 发起解析的用户或服务
            "file_name": path.name,                  # 文件名
            "file_size": path.stat().st_size,        # 文件大小，单位为字节
            "source_path": str(path),                # 文件路径
        }


class TxtDocumentParser(BaseDocumentParser):
    """纯文本文件解析器。"""

    def parse(
        self,
        file_path: str | Path,
        tenant_id: str = "tenant_001",
        created_by: str = "system",
    ) -> ParsedDocument:
        """读取并解析文本文件，返回统一的文档对象。"""

        path = Path(file_path)

        # 优先用 UTF-8 解码；失败时尝试用 GBK 解码，
        # 并忽略无法解码的字符。
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = path.read_text(
                encoding="gbk",
                errors="ignore",
            )

        # 清理多余空格、空行和首尾空白。
        text = self.cleaner.clean_text(text)

        # 将全文作为一个段落元素保存。
        element = ParsedElement(
            element_id=f"{path.stem}_txt_0",         # 生成元素标识
            type=ParsedElementType.PARAGRAPH,        # 元素类型为段落
            content=text,                            # 段落内容
            order_index=0,                           # 文档中的第一个元素
            metadata={
                "parser": "TxtDocumentParser",       # 记录使用的解析器
            },
        )

        # 将解析内容及文件信息整理成统一的结果对象。
        return ParsedDocument(
            document_id=build_document_id(path),     # 生成文档标识
            title=path.stem,                         # 使用不含扩展名的文件名作为标题
            source_path=str(path),                   # 原始文件路径
            file_name=path.name,                     # 文件名
            file_type=path.suffix.lower(),           # 小写形式的扩展名
            text=text,                               # 清理后的全文
            elements=[element] if text else [],      # 有文本时保存段落元素
            status=ParseStatus.SUCCESS if text else ParseStatus.FAILED,
            metadata=self.build_base_metadata(
                path,
                tenant_id,
                created_by,
            ),                                       # 附加通用元数据
            errors=[] if text else ["文本内容为空"],  # 空文本时记录错误提示
        )
# 解析器逐行读取 Markdown，并将内容整理成统一的 ParsedDocument 结果。
# 它会识别标题、以 -、* 或 + 开头的列表行，以及用三个反引号括起来的代码块；其他非空行作为段落。文档标题取第一个标题元素，如果没有标题则使用文件名。
class MarkdownDocumentParser(BaseDocumentParser):
    """Markdown 文件解析器。"""

    def parse(
        self,
        file_path: str | Path,
        tenant_id: str = "tenant_001",
        created_by: str = "system",
    ) -> ParsedDocument:
        """读取 Markdown 文件，并提取标题、段落、列表和代码块。"""

        path = Path(file_path)

        # 按 UTF-8 读取文件；遇到无法解码的字符时忽略它们。
        raw_text = path.read_text(
            encoding="utf-8",
            errors="ignore",
        )

        elements: list[ParsedElement] = []  # 保存解析出的文档元素
        current_code_lines: list[str] = []   # 暂存当前代码块中的行
        in_code_block = False                # 标记当前是否位于代码块中

        # 按行处理 Markdown 内容。
        lines = raw_text.splitlines()

        for index, line in enumerate(lines):
            stripped = line.strip()

            # 连续三个反引号用于标记代码块的开始或结束。
            if stripped.startswith("```"):
                if not in_code_block:
                    # 遇到开始标记，进入代码块并清空暂存内容。
                    in_code_block = True
                    current_code_lines = []
                else:
                    # 遇到结束标记，退出代码块并合并代码内容。
                    in_code_block = False
                    content = "\n".join(current_code_lines).strip()

                    # 忽略空代码块，只保存有内容的代码块。
                    if content:
                        elements.append(
                            ParsedElement(
                                element_id=f"{path.stem}_code_{index}",
                                type=ParsedElementType.CODE,
                                content=content,
                                order_index=len(elements),
                                metadata={
                                    "parser": "MarkdownDocumentParser",
                                },
                            )
                        )

                # 代码块标记本身不作为文档元素保存。
                continue

            # 在代码块内部时，只收集代码行，不按普通 Markdown 规则处理。
            if in_code_block:
                current_code_lines.append(line)
                continue

            # 普通内容中的空行不生成元素。
            if not stripped:
                continue

            # 以 # 开头的行识别为标题，并去掉开头的井号。
            if stripped.startswith("#"):
                content = stripped.lstrip("#").strip()
                element_type = ParsedElementType.TITLE

            # 以短横线、星号或加号开头的行识别为列表项。
            elif stripped.startswith(("-", "*", "+")):
                content = stripped
                element_type = ParsedElementType.LIST

            # 其他非空行作为普通段落处理。
            else:
                content = stripped
                element_type = ParsedElementType.PARAGRAPH

            # 保存当前解析出的标题、列表项或段落。
            elements.append(
                ParsedElement(
                    element_id=f"{path.stem}_md_{index}",
                    type=element_type,
                    content=content,
                    order_index=len(elements),
                    metadata={
                        "parser": "MarkdownDocumentParser",
                    },
                )
            )

        # 将所有元素内容合并为全文，并进行文本清理。
        text = self.cleaner.clean_text(
            "\n\n".join(
                element.content
                for element in elements
            )
        )

        # 默认使用文件名作为标题。
        title = path.stem

        # 如果文档中存在标题元素，则取第一个标题作为文档标题。
        for element in elements:
            if element.type == ParsedElementType.TITLE:
                title = element.content
                break

        # 将解析结果整理为统一的 ParsedDocument 对象。
        return ParsedDocument(
            document_id=build_document_id(path),  # 根据文件信息生成文档 ID
            title=title,                          # 文档标题
            source_path=str(path),                # 原始文件路径
            file_name=path.name,                  # 文件名
            file_type=path.suffix.lower(),        # 小写形式的扩展名
            text=text,                            # 提取并清理后的全文
            elements=elements,                    # 标题、段落、列表和代码块
            status=ParseStatus.SUCCESS if elements else ParseStatus.FAILED,
            metadata=self.build_base_metadata(
                path,
                tenant_id,
                created_by,
            ),                                    # 添加通用文件元数据
            errors=[] if elements else ["Markdown 内容为空"],
        )


# HTML 解析要先去掉：
# script,style,noscript,svg
# 然后提取:h1 / h2 / h3,p,li,td / th
class HtmlDocumentParser(BaseDocumentParser):
    """HTML 文件解析器。"""

    def parse(
        self,
        file_path: str | Path,
        tenant_id: str = "tenant_001",
        created_by: str = "system",
    ) -> ParsedDocument:
        """读取 HTML 文件，并提取标题及正文元素。"""

        path = Path(file_path)

        # 按 UTF-8 读取 HTML；遇到无法解码的字符时忽略它们。
        html = path.read_text(
            encoding="utf-8",
            errors="ignore",
        )

        # 使用 lxml 解析器将 HTML 字符串转换为可查询的文档结构。
        soup = BeautifulSoup(
            html,
            "lxml",
        )

        # 删除脚本、样式、无脚本提示和 SVG 内容，
        # 避免它们混入提取的正文文本。
        for tag in soup([
            "script",
            "style",
            "noscript",
            "svg",
        ]):
            tag.decompose()

        # 默认使用文件名作为标题。
        title = path.stem

        # 如果 HTML 的 <title> 标签中有标题文本，则优先使用它。
        if soup.title and soup.title.string:
            title = soup.title.string.strip()

        elements: list[ParsedElement] = []

        # 查找常见的标题、段落、列表项和表格单元格标签。
        for index, tag in enumerate(
            soup.find_all(["h1", "h2", "h3", "p", "li", "td", "th"])
        ):
            # 提取标签内的文本，用空格分隔内部文本节点，再进行清理。
            content = self.cleaner.clean_text(
                tag.get_text(" ", strip=True)
            )

            # 忽略提取后为空的标签。
            if not content:
                continue

            # 根据 HTML 标签名称设置元素类型。
            if tag.name in ["h1", "h2", "h3"]:
                element_type = ParsedElementType.TITLE
            elif tag.name == "li":
                element_type = ParsedElementType.LIST
            elif tag.name in ["td", "th"]:
                element_type = ParsedElementType.TABLE
            else:
                element_type = ParsedElementType.PARAGRAPH

            # 保存当前标签解析出的内容及其来源信息。
            elements.append(
                ParsedElement(
                    element_id=f"{path.stem}_html_{index}",
                    type=element_type,
                    content=content,
                    order_index=len(elements),
                    metadata={
                        "parser": "HtmlDocumentParser",  # 使用的解析器
                        "tag": tag.name,                  # 原始 HTML 标签名
                    },
                )
            )

        # 将提取出的元素内容合并为全文，并清理空格和空行。
        text = self.cleaner.clean_text(
            "\n\n".join(
                element.content
                for element in elements
            )
        )

        # 返回统一格式的文档解析结果。
        return ParsedDocument(
            document_id=build_document_id(path),      # 根据文件信息生成文档 ID
            title=title,                              # 文档标题
            source_path=str(path),                    # 原始文件路径
            file_name=path.name,                      # 文件名
            file_type=path.suffix.lower(),            # 小写形式的扩展名
            text=text,                                # 提取并清理后的全文
            elements=elements,                        # 解析出的 HTML 元素
            status=ParseStatus.SUCCESS if elements else ParseStatus.FAILED,
            metadata={
                **self.build_base_metadata(
                    path,
                    tenant_id,
                    created_by,
                ),                                    # 添加通用文件元数据
                "html_title": title,                  # 保存 HTML 标题
            },
            errors=[] if elements else ["HTML 未解析出有效正文"],
        )


# Word 解析重点有两个：段落,表格
class DocxDocumentParser(BaseDocumentParser):
    """DOCX（Word）文件解析器。"""

    def parse(
        self,
        file_path: str | Path,
        tenant_id: str = "tenant_001",
        created_by: str = "system",
    ) -> ParsedDocument:
        """读取 DOCX 文件，提取段落和表格内容。"""

        path = Path(file_path)

        # 使用 python-docx 打开 Word 文档。
        doc = DocxDocument(str(path))

        elements: list[ParsedElement] = []

        # 遍历文档中的段落。
        for index, paragraph in enumerate(doc.paragraphs):
            # 清理段落文本中的多余空格和空行。
            content = self.cleaner.clean_text(paragraph.text)

            # 忽略空段落。
            if not content:
                continue

            # 获取段落样式名称，用于识别标题。
            style_name = (
                paragraph.style.name
                if paragraph.style
                else ""
            )

            # 样式名称以 Heading 开头时，将其识别为标题。
            if style_name.startswith("Heading"):
                element_type = ParsedElementType.TITLE
            else:
                element_type = ParsedElementType.PARAGRAPH

            # 将段落保存为一个文档元素。
            elements.append(
                ParsedElement(
                    element_id=f"{path.stem}_docx_p_{index}",
                    type=element_type,
                    content=content,
                    order_index=len(elements),
                    metadata={
                        "parser": "DocxDocumentParser",  # 使用的解析器
                        "style": style_name,              # Word 段落样式
                    },
                )
            )

        # 遍历文档中的表格。
        for table_index, table in enumerate(doc.tables):
            rows: list[str] = []

            for row in table.rows:
                # 提取当前行各单元格的文本，并分别清理。
                cells = [
                    self.cleaner.clean_text(cell.text)
                    for cell in row.cells
                ]

                # 用竖线分隔同一行中的单元格内容。
                rows.append(" | ".join(cells))

            # 用换行符连接表格各行。
            table_text = "\n".join(rows).strip()

            # 只保存包含文本的表格。
            if table_text:
                elements.append(
                    ParsedElement(
                        element_id=f"{path.stem}_docx_table_{table_index}",
                        type=ParsedElementType.TABLE,
                        content=table_text,
                        order_index=len(elements),
                        metadata={
                            "parser": "DocxDocumentParser",
                            "table_index": table_index,  # 表格在文档中的索引
                        },
                    )
                )

        # 按元素顺序合并正文和表格内容，生成全文。
        text = self.cleaner.clean_text(
            "\n\n".join(
                element.content
                for element in elements
            )
        )

        # 默认使用文件名作为文档标题。
        title = path.stem

        # 如果文档中有标题段落，则使用第一个标题作为文档标题。
        for element in elements:
            if element.type == ParsedElementType.TITLE:
                title = element.content
                break

        # 将解析内容和文件信息整理为统一的文档结果。
        return ParsedDocument(
            document_id=build_document_id(path),  # 根据文件信息生成文档 ID
            title=title,                          # 文档标题
            source_path=str(path),                # 原始文件路径
            file_name=path.name,                  # 文件名
            file_type=path.suffix.lower(),        # 小写形式的扩展名
            text=text,                            # 合并后的全文
            elements=elements,                    # 解析出的段落和表格
            status=ParseStatus.SUCCESS if elements else ParseStatus.FAILED,
            metadata=self.build_base_metadata(
                path,
                tenant_id,
                created_by,
            ),                                    # 添加通用文件元数据
            errors=[] if elements else ["DOCX 未解析出有效正文"],
        )




class PdfDocumentParser(BaseDocumentParser):
    """PDF 文件解析器。"""

    def parse(
        self,
        file_path: str | Path,
        tenant_id: str = "tenant_001",
        created_by: str = "system",
    ) -> ParsedDocument:
        """逐页提取 PDF 文本，并记录提取失败或空白页面。"""

        path = Path(file_path)
        elements: list[ParsedElement] = []  # 保存成功提取的页面文本
        errors: list[str] = []              # 保存解析过程中遇到的问题

        # 尝试打开 PDF。若文件无法打开，则直接返回失败结果。
        try:
            pdf = fitz.open(str(path))
        except Exception as exc:
            return ParsedDocument(
                document_id=build_document_id(path),
                title=path.stem,
                source_path=str(path),
                file_name=path.name,
                file_type=path.suffix.lower(),
                text="",
                elements=[],
                status=ParseStatus.FAILED,
                metadata=self.build_base_metadata(
                    path,
                    tenant_id,
                    created_by,
                ),
                errors=[f"PDF 打开失败：{exc}"],
            )

        # 按页提取文本。page_index 从 0 开始，因此页码需要加 1。
        for page_index in range(len(pdf)):
            page = pdf[page_index]

            # 提取当前页的文本；失败时记录错误并继续处理后续页面。
            try:
                page_text = page.get_text("text")
            except Exception as exc:
                errors.append(
                    f"第 {page_index + 1} 页文本提取失败：{exc}"
                )
                continue

            # 清理当前页中的空格、空行和首尾空白。
            page_text = self.cleaner.clean_text(page_text)

            # 页面没有提取到文本时，记录提示并继续处理后续页面。
            # 这类页面可能是扫描页或图片页，需要 OCR 才能识别内容。
            if not page_text:
                errors.append(
                    f"第 {page_index + 1} 页未提取到文本，可能是扫描件或图片页"
                )
                continue

            # 将当前页的文本保存为一个页面级元素。
            elements.append(
                ParsedElement(
                    element_id=f"{path.stem}_pdf_page_{page_index + 1}",
                    type=ParsedElementType.PAGE_TEXT,
                    content=page_text,
                    page_number=page_index + 1,
                    order_index=len(elements),
                    metadata={
                        "parser": "PdfDocumentParser",
                        "page_number": page_index + 1,
                    },
                )
            )

        # 按页顺序合并已提取的内容，生成全文。
        text = self.cleaner.clean_text(
            "\n\n".join(
                element.content
                for element in elements
            )
        )

        # 在通用元数据基础上，记录 PDF 总页数。
        metadata = {
            **self.build_base_metadata(
                path,
                tenant_id,
                created_by,
            ),
            "page_count": len(pdf),
        }

        # 关闭 PDF 文件，释放资源。
        pdf.close()

        # 根据提取结果和错误记录确定整体解析状态。
        if elements and errors:
            status = ParseStatus.PARTIAL_SUCCESS  # 有页面成功，也有页面失败或为空
        elif elements:
            status = ParseStatus.SUCCESS          # 页面文本均成功提取
        elif errors:
            status = ParseStatus.NEED_OCR          # 没有提取到文本，可能需要 OCR
        else:
            status = ParseStatus.FAILED            # 没有内容，也没有具体错误记录

        # 返回统一格式的文档解析结果。
        return ParsedDocument(
            document_id=build_document_id(path),
            title=path.stem,
            source_path=str(path),
            file_name=path.name,
            file_type=path.suffix.lower(),
            text=text,
            elements=elements,
            status=status,
            metadata=metadata,
            errors=errors,
        )