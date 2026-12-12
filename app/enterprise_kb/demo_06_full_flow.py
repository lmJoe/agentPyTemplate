from dataclasses import asdict
# 将 dataclass 对象转换成普通字典，便于打印查看

from app.document_chunking.schemas import ChunkStrategy
from app.enterprise_kb.schemas import (
    FeedbackRating,         # 用户反馈等级，如 GOOD、BAD
    KnowledgeChatRequest,   # 知识库问答请求模型
)
from app.enterprise_kb.service import enterprise_kb_service


def main():
    """演示企业知识库从入库到评测的完整流程。"""

    # ==========================================================
    # 1. 批量索引文档
    # ==========================================================
    print("1. 索引文档")

    # 每个字典描述一份待导入的文档及其切分策略
    files = [
        {
            "file_path": "data/sample_docs/after_sales.txt",
            "doc_type": "after_sales",
            "department": "customer_service",
            "strategy": ChunkStrategy.PARAGRAPH,
        },
        {
            "file_path": "data/sample_docs/employee_handbook.md",
            "doc_type": "employee_handbook",
            "department": "hr",
            "strategy": ChunkStrategy.HEADING,
        },
        {
            "file_path": "data/sample_docs/help_center.html",
            "doc_type": "help_center",
            "department": "customer_service",
            "strategy": ChunkStrategy.ELEMENT,
        },
    ]

    # 逐份解析、切分、向量化并写入检索索引
    for item in files:
        result = enterprise_kb_service.index_file(
            file_path=item["file_path"],
            tenant_id="tenant_001",
            created_by="u_10001",
            doc_type=item["doc_type"],
            department=item["department"],
            version="2026-08",
            chunk_strategy=item["strategy"],
            chunk_size=180,
            chunk_overlap=30,
        )

        # 输出每份文档的入库结果、文件名和切片数量
        print(
            result.message,
            result.document.file_name,
            result.chunk_count,
        )

    print("=" * 120)

    # ==========================================================
    # 2. 查看知识库统计
    # ==========================================================
    print("2. 查看知识库统计")

    # 获取当前租户的文档、已索引文档、问答和反馈数量
    stats = enterprise_kb_service.get_stats(
        tenant_id="tenant_001"
    )
    print(asdict(stats))

    print("=" * 120)

    # ==========================================================
    # 3. 用户提问
    # ==========================================================
    print("3. 用户提问")

    # 发起知识库问答请求
    response = enterprise_kb_service.chat(
        KnowledgeChatRequest(
            question="订单还没发货，可以退款吗？",
            tenant_id="tenant_001",
            user_id="u_10001",
            top_k=3,  # 最多召回 3 个相关文本块
        )
    )

    # 输出问答结果
    print("query_id:", response.query_id)
    print("answer:", response.answer)

    # 输出回答引用的知识来源
    print("sources:")
    for source in response.sources:
        print(asdict(source))

    print("=" * 120)

    # ==========================================================
    # 4. 提交用户反馈
    # ==========================================================
    print("4. 提交反馈")

    # 为刚才的问答提交好评
    feedback = enterprise_kb_service.submit_feedback(
        query_id=response.query_id,
        tenant_id="tenant_001",
        user_id="u_10001",
        rating=FeedbackRating.GOOD,
        comment="回答准确，来源清楚。",
    )
    print(asdict(feedback))

    print("=" * 120)

    # ==========================================================
    # 5. 查看问答日志
    # ==========================================================
    print("5. 查看 Query Logs")

    # 读取该租户最近 10 条问答记录
    logs = enterprise_kb_service.list_query_logs(
        tenant_id="tenant_001",
        limit=10,
    )

    # 日志中通常包括问题、回答、命中文本块、分数和来源信息
    for log in logs:
        print(asdict(log))

    print("=" * 120)

    # ==========================================================
    # 6. 运行 RAG 评测
    # ==========================================================
    print("6. 运行 Evaluation")

    # 运行完整评测，并输出检索和生成阶段的指标
    report = enterprise_kb_service.run_evaluation()
    print("retrieval_metrics:", report["retrieval_metrics"])
    print("generation_metrics:", report["generation_metrics"])


# 仅当直接运行当前文件时执行主流程
if __name__ == "__main__":
    main()