from pathlib import Path

from app.document_parsing.parser_factory import DocumentParserFactory
from app.document_parsing.schemas import (
    ParsedDocument,
    ParseDirectoryResult,
    ParseStatus,
    SUPPORTED_FILE_TYPES,
)

# `DocumentParsingService` 是解析流程的统一入口。
# parse_file() 检查文件是否存在、类型是否受支持，然后通过解析器工厂调用对应的解析器；
# parse_directory() 递归查找目录中的受支持文件，逐个解析并统计结果。模块末尾创建了一个服务实例，供其他代码直接导入使用。


class DocumentParsingService:
    """协调单个文件和整个目录解析流程的服务类。"""

    def __init__(self):
        # 创建解析器工厂，由工厂根据扩展名选择具体解析器。
        self.factory = DocumentParserFactory()

    def parse_file(
        self,
        file_path: str | Path,
        tenant_id: str = "tenant_001",
        created_by: str = "system",
    ) -> ParsedDocument:
        """解析单个文件，并返回统一格式的结果。"""

        path = Path(file_path)

        # 文件不存在时，返回失败结果，不继续调用解析器。
        if not path.exists():
            return ParsedDocument(
                document_id="",
                title=path.stem,
                source_path=str(path),
                file_name=path.name,
                file_type=path.suffix.lower(),
                text="",
                elements=[],
                status=ParseStatus.FAILED,
                metadata={
                    "tenant_id": tenant_id,
                    "created_by": created_by,
                },
                errors=[f"文件不存在：{path}"],
            )

        # 检查扩展名是否在支持列表中。
        if path.suffix.lower() not in SUPPORTED_FILE_TYPES:
            return ParsedDocument(
                document_id="",
                title=path.stem,
                source_path=str(path),
                file_name=path.name,
                file_type=path.suffix.lower(),
                text="",
                elements=[],
                status=ParseStatus.UNSUPPORTED,
                metadata={
                    "tenant_id": tenant_id,
                    "created_by": created_by,
                },
                errors=[f"暂不支持该文件类型：{path.suffix.lower()}"],
            )

        # 通过工厂获取适用于该文件类型的解析器。
        parser = self.factory.get_parser(path)

        # 将文件路径及调用方信息传递给具体解析器。
        return parser.parse(
            file_path=path,
            tenant_id=tenant_id,
            created_by=created_by,
        )

    def parse_directory(
        self,
        directory: str | Path,
        tenant_id: str = "tenant_001",
        created_by: str = "system",
    ) -> ParseDirectoryResult:
        """递归解析目录下所有受支持类型的文件，并汇总结果。"""

        directory_path = Path(directory)
        documents: list[ParsedDocument] = []

        # 目录不存在时，返回空的汇总结果。
        if not directory_path.exists():
            return ParseDirectoryResult(
                total=0,
                success=0,
                failed=0,
                documents=[],
            )

        # 递归查找目录中的文件，只保留受支持类型的文件。
        files = [
            path
            for path in directory_path.rglob("*")
            if path.is_file()
            and path.suffix.lower() in SUPPORTED_FILE_TYPES
        ]

        # 逐个解析文件，并收集解析结果。
        for file_path in files:
            documents.append(
                self.parse_file(
                    file_path=file_path,
                    tenant_id=tenant_id,
                    created_by=created_by,
                )
            )

        # 完全成功和部分成功都计入成功数量。
        success_count = sum(
            1
            for doc in documents
            if doc.status in [
                ParseStatus.SUCCESS,
                ParseStatus.PARTIAL_SUCCESS,
            ]
        )

        # 其余状态计入失败数量。
        failed_count = len(documents) - success_count

        # 返回文件总数、成功数、失败数及各文件的解析结果。
        return ParseDirectoryResult(
            total=len(documents),
            success=success_count,
            failed=failed_count,
            documents=documents,
        )


# 创建一个可供应用其他模块直接导入使用的服务实例。
document_parsing_service = DocumentParsingService()