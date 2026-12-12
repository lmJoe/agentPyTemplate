from dataclasses import asdict
# 将 dataclass 对象转换为普通字典，便于打印查看

from app.document_chunking.schemas import ChunkStrategy
from app.enterprise_kb.service import enterprise_kb_service


def main():
    """
    执行一次知识库文档入库操作。
    """

    # 调用知识库服务，将指定文件解析、切分并建立索引
    result = enterprise_kb_service.index_file(
        # 待入库的文件路径；相对路径基于当前运行目录
        file_path="data/sample_docs/after_sales.txt",

        # 租户 ID，用于实现不同租户之间的数据隔离
        tenant_id="tenant_001",

        # 上传或创建该文档的用户 ID
        created_by="u_10001",

        # 文档分类，可用于后续检索过滤
        doc_type="after_sales",

        # 文档所属部门，可用于权限控制或检索筛选
        department="customer_service",

        # 文档版本号
        version="2026-08",

        # 使用“按段落”策略切分文档
        chunk_strategy=ChunkStrategy.PARAGRAPH,

        # 每个文本块的最大长度
        chunk_size=120,

        # 相邻文本块之间保留 20 个字符的重叠内容，
        # 避免语义在切分边界处丢失
        chunk_overlap=20,
    )

    # 输出本次入库操作的结果说明
    print("message:", result.message)

    # 输出实际生成的文本块数量
    print("chunk_count:", result.chunk_count)

    # 输出文档记录的完整信息
    print("document:")
    print(asdict(result.document))


# 仅当直接运行当前 Python 文件时执行 main()；
# 若该文件被其他模块导入，则不会自动执行入库操作。
if __name__ == "__main__":
    main()