from dataclasses import asdict
# 将 dataclass 对象转换为普通字典，便于打印日志详情

from app.document_chunking.schemas import ChunkStrategy
from app.enterprise_kb.schemas import KnowledgeChatRequest
from app.enterprise_kb.service import enterprise_kb_service


def main():
    """
    演示知识库问答日志的保存与查询。
    """

    # 1. 导入售后文档，并建立知识库索引
    enterprise_kb_service.index_file(
        file_path="data/sample_docs/after_sales.txt",
        tenant_id="tenant_001",
        created_by="u_10001",
        doc_type="after_sales",
        department="customer_service",
        version="2026-08",
        chunk_strategy=ChunkStrategy.PARAGRAPH,
        chunk_size=120,
        chunk_overlap=20,
    )

    # 2. 发起第一条问答请求。
    # chat() 内部会自动生成 query_id，并保存问答日志。
    enterprise_kb_service.chat(
        KnowledgeChatRequest(
            question="没发货可以退款吗？",
            tenant_id="tenant_001",
            user_id="u_10001",
            top_k=3,
        )
    )

    # 3. 发起第二条问答请求，同样会被写入日志。
    enterprise_kb_service.chat(
        KnowledgeChatRequest(
            question="退款多久到账？",
            tenant_id="tenant_001",
            user_id="u_10001",
            top_k=3,
        )
    )

    # 4. 查询 tenant_001 最近的 10 条问答日志
    logs = enterprise_kb_service.list_query_logs(
        tenant_id="tenant_001",
        limit=10,
    )

    # 5. 逐条打印日志内容
    for log in logs:
        print(asdict(log))
        print("-" * 100)


# 仅当直接运行当前文件时执行
if __name__ == "__main__":
    main()