from app.document_chunking.demo_utils import print_chunk_result
from app.document_chunking.schemas import ChunkConfig, ChunkStrategy
from app.document_chunking.service import document_chunking_service
from app.document_parsing.demo_04_parse_docx import create_sample_docx
from app.document_parsing.service import document_parsing_service

# 表格感知切分

def main():
    """创建并解析示例 DOCX 文件，再按表格感知策略切分。"""

    # 创建包含标题、段落和表格的示例 Word 文档。
    file_path = create_sample_docx()

    # 调用文档解析服务，提取文档中的段落和表格内容。
    parsed_document = document_parsing_service.parse_file(
        file_path,
        tenant_id="tenant_001",
        created_by="u_10001",
    )

    # 使用表格感知策略切分解析结果。
    result = document_chunking_service.split_document(
        parsed_document,
        config=ChunkConfig(
            strategy=ChunkStrategy.TABLE_AWARE,  # 表格单独成块，其他内容作为文本块
            chunk_size=180,                      # 普通文本切片的目标字符长度
            chunk_overlap=20,                    # 当前策略没有使用此参数
            min_chunk_size=5,                    # 跳过短于 5 个字符的内容
        ),
    )

    # 输出切分结果，展示格式由该函数定义。
    print_chunk_result(result)


# 只有直接运行此脚本时才执行 main()；
# 被其他模块导入时不会自动创建、解析或切分文档。
if __name__ == "__main__":
    main()