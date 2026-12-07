from app.document_chunking.demo_utils import print_chunk_result
from app.document_chunking.schemas import ChunkConfig, ChunkStrategy
from app.document_chunking.service import document_chunking_service
from app.document_parsing.service import document_parsing_service

# 按标题结构切分


def main():
    """解析员工手册 Markdown 文件，按标题组织内容并打印切分结果。"""

    # 先调用文档解析服务，读取并解析 Markdown 文件。
    parsed_document = document_parsing_service.parse_file(
        "data/sample_docs/employee_handbook.md",
        tenant_id="tenant_001",
        created_by="u_10001",
    )

    # 使用标题策略切分文档。
    result = document_chunking_service.split_document(
        parsed_document,
        config=ChunkConfig(
            strategy=ChunkStrategy.HEADING,  # 按标题组织内容
            chunk_size=180,                  # 切片的目标字符长度
            chunk_overlap=20,                # 是否为后续切片保留标题上下文
            min_chunk_size=10,               # 跳过短于 10 个字符的切片
        ),
    )

    # 输出切分结果，展示格式由该函数定义。
    print_chunk_result(result)


# 只有直接运行此脚本时才执行 main()；
# 被其他模块导入时不会自动解析或切分文件。
if __name__ == "__main__":
    main()