from app.document_chunking.demo_utils import print_chunk_result
from app.document_chunking.schemas import ChunkConfig, ChunkStrategy
from app.document_chunking.service import document_chunking_service
from app.document_parsing.service import document_parsing_service

# 代码感知切分


def main():
    """解析员工手册 Markdown 文件，使用代码感知策略切分并打印结果。"""

    # 调用文档解析服务，读取并解析 Markdown 文件。
    parsed_document = document_parsing_service.parse_file(
        "data/sample_docs/employee_handbook.md",
        tenant_id="tenant_001",
        created_by="u_10001",
    )

    # 使用代码感知策略切分解析后的文档。
    result = document_chunking_service.split_document(
        parsed_document,
        config=ChunkConfig(
            strategy=ChunkStrategy.CODE_AWARE,  # 代码元素单独成块
            chunk_size=150,                      # 普通文本切片的目标字符长度
            chunk_overlap=20,                    # 当前策略没有使用此参数
            min_chunk_size=5,                    # 跳过短于 5 个字符的内容
        ),
    )

    # 输出切分结果，展示格式由该函数定义。
    print_chunk_result(result)


# 只有直接运行此脚本时才执行 main()；
# 被其他模块导入时不会自动解析或切分文件。
if __name__ == "__main__":
    main()