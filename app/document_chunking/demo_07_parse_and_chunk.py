from app.document_chunking.demo_utils import print_chunk_result
from app.document_chunking.schemas import ChunkConfig, ChunkStrategy
from app.document_chunking.service import document_chunking_service
from app.document_parsing.service import document_parsing_service

# 解析 + 切分完整流程


def run_case(
    file_path: str,
    strategy: ChunkStrategy,
):
    """解析一个文件，按指定策略切分，并打印处理结果。"""

    print("文件:", file_path)
    print("策略:", strategy)
    print("=" * 80)

    # 解析文件，生成标准化的文档对象。
    parsed_document = document_parsing_service.parse_file(
        file_path,
        tenant_id="tenant_001",
        created_by="u_10001",
    )

    # 根据传入策略和切分参数处理文档。
    result = document_chunking_service.split_document(
        parsed_document,
        config=ChunkConfig(
            strategy=strategy,
            chunk_size=180,       # 切片目标长度
            chunk_overlap=30,    # 切片间重叠配置
            min_chunk_size=10,   # 最小切片长度
        ),
    )

    # 打印当前文件的切分结果。
    print_chunk_result(result)


def main():
    """依次运行多个文件和切分策略的示例。"""

    # 每个配置项包含文件路径及其对应的切分策略。
    cases = [
        ("data/sample_docs/after_sales.txt", ChunkStrategy.PARAGRAPH),
        ("data/sample_docs/employee_handbook.md", ChunkStrategy.HEADING),
        ("data/sample_docs/help_center.html", ChunkStrategy.ELEMENT),
    ]

    # 逐个处理示例文件，并在每个案例之间打印分隔线。
    for file_path, strategy in cases:
        run_case(file_path, strategy)
        print("=" * 120)


# 只有直接运行此脚本时才执行 main()；
# 被其他模块导入时不会自动处理这些文件。
if __name__ == "__main__":
    main()