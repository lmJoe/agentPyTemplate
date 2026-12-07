from app.document_chunking.demo_utils import print_chunk_result
from app.document_chunking.schemas import ChunkConfig, ChunkStrategy
from app.document_chunking.service import document_chunking_service
from app.document_parsing.service import document_parsing_service

# 固定长度切分


def main():
    """解析示例文本文件，按固定长度切分并打印结果。"""

    # 先调用文档解析服务，读取并解析示例文件。
    parsed_document = document_parsing_service.parse_file(
        "data/sample_docs/after_sales.txt",
        tenant_id="tenant_001",
        created_by="u_10001",
    )

    # 使用固定长度策略切分解析后的文档。
    result = document_chunking_service.split_document(
        parsed_document,
        config=ChunkConfig(
            strategy=ChunkStrategy.FIXED_SIZE,  # 按固定长度切分
            chunk_size=60,                      # 每块目标长度为 60 个字符
            chunk_overlap=10,                   # 相邻切片重叠 10 个字符
            min_chunk_size=10,                  # 丢弃少于 10 个字符的切片
        ),
    )

    # 输出切分结果，具体展示格式由 print_chunk_result 定义。
    print_chunk_result(result)


# 只有直接运行此脚本时才执行 main()；
# 被其他模块导入时不会自动解析或切分文件。
if __name__ == "__main__":
    main()