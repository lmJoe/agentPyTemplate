from dataclasses import asdict
# 将 dataclass 对象转换为普通字典，便于输出来源信息

from app.document_chunking.schemas import ChunkStrategy
from app.enterprise_kb.schemas import KnowledgeChatRequest
from app.enterprise_kb.service import enterprise_kb_service


def prepare_index():
    """
    导入三份示例文档，并为它们建立检索索引。
    """

    # 导入售后文档：适合按段落切分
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

    # 导入员工手册：适合按 Markdown 标题切分
    enterprise_kb_service.index_file(
        file_path="data/sample_docs/employee_handbook.md",
        tenant_id="tenant_001",
        created_by="u_10001",
        doc_type="employee_handbook",
        department="hr",
        version="2026-08",
        chunk_strategy=ChunkStrategy.HEADING,
        chunk_size=180,
        chunk_overlap=30,
    )

    # 导入帮助中心页面：适合按 HTML 元素切分
    enterprise_kb_service.index_file(
        file_path="data/sample_docs/help_center.html",
        tenant_id="tenant_001",
        created_by="u_10001",
        doc_type="help_center",
        department="customer_service",
        version="2026-08",
        chunk_strategy=ChunkStrategy.ELEMENT,
        chunk_size=180,
        chunk_overlap=20,
    )


def main():
    """执行知识库索引和问答测试。"""

    # 先确保测试文档已完成解析、切分和索引
    prepare_index()

    # 准备三条测试问题：
    # 前两条通常应命中已有资料；第三条用于测试资料不足时的兜底能力。
    questions = [
        "订单还没发货，可以退款吗？",
        "入职多久可以申请年假？",
        "公司班车路线是什么？",
    ]

    # 逐个问题调用知识库问答服务
    for question in questions:
        response = enterprise_kb_service.chat(
            KnowledgeChatRequest(
                question=question,          # 用户问题
                tenant_id="tenant_001",     # 限制只检索该租户的数据
                user_id="u_10001",          # 当前提问用户
                top_k=3,                    # 最多返回 3 个相关文本块
                metadata_filter=None,        # 不额外按部门、类型等条件过滤
            )
        )

        # 输出问答基本信息
        print("question:", response.question)
        print("query_id:", response.query_id)
        print("answer:", response.answer)
        print("fallback_reason:", response.fallback_reason)

        # 输出回答引用的知识库来源
        print("sources:")
        for source in response.sources:
            print(asdict(source))

        # 分隔不同问题的输出结果
        print("=" * 120)


# 仅在直接运行当前脚本时执行
if __name__ == "__main__":
    main()