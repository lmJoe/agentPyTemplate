from app.document_chunking.demo_utils import print_chunk_result
from app.document_chunking.schemas import ChunkConfig, ChunkStrategy
from app.document_chunking.service import document_chunking_service
from app.document_parsing.service import document_parsing_service


# 按 ParsedElement 切分

def main():
    """解析帮助中心 HTML 文件，按文档元素切分并打印结果。"""

    # 先调用文档解析服务，读取并解析 HTML 文件。
    parsed_document = document_parsing_service.parse_file(
        "data/sample_docs/help_center.html",
        tenant_id="tenant_001",
        created_by="u_10001",
    )

    # 使用元素策略切分文档。
    result = document_chunking_service.split_document(
        parsed_document,
        config=ChunkConfig(
            strategy=ChunkStrategy.ELEMENT,  # 每个解析元素单独作为候选切片
            chunk_size=500,                  # 该策略当前不会用此值拆分长元素
            chunk_overlap=0,                 # 该策略当前不使用重叠
            min_chunk_size=5,                # 跳过短于 5 个字符的元素
        ),
    )

    # 输出切分结果，展示格式由该函数定义。
    print_chunk_result(result)


# 只有直接运行此脚本时才执行 main()；
# 被其他模块导入时不会自动解析或切分文件。
if __name__ == "__main__":
    main()