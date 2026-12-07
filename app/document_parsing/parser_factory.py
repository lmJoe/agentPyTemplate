from pathlib import Path

from app.document_parsing.parsers import (
    BaseDocumentParser,
    DocxDocumentParser,
    HtmlDocumentParser,
    MarkdownDocumentParser,
    PdfDocumentParser,
    TxtDocumentParser,
)


class DocumentParserFactory:
    """根据文件扩展名选择对应文档解析器的工厂类。"""

    def __init__(self):
        # 建立“文件扩展名 → 解析器实例”的映射表。
        self.parsers: dict[str, BaseDocumentParser] = {
            ".txt": TxtDocumentParser(),
            ".md": MarkdownDocumentParser(),
            ".markdown": MarkdownDocumentParser(),
            ".html": HtmlDocumentParser(),
            ".htm": HtmlDocumentParser(),
            ".docx": DocxDocumentParser(),
            ".pdf": PdfDocumentParser(),
        }

    def get_parser(
        self,
        file_path: str | Path,
    ) -> BaseDocumentParser:
        """根据文件扩展名返回对应的解析器。

        如果扩展名不在映射表中，则抛出 ValueError。
        """

        # 提取扩展名并转换为小写，以兼容大写扩展名。
        suffix = Path(file_path).suffix.lower()

        # 从映射表中查找对应的解析器实例。
        parser = self.parsers.get(suffix)

        # 没有找到对应解析器时，报告不支持的文件类型。
        if not parser:
            raise ValueError(
                f"暂不支持该文件类型：{suffix}"
            )

        return parser