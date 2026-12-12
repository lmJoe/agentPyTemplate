from dataclasses import asdict
# 将 dataclass 对象转换为普通字典，便于打印查看

from app.document_chunking.schemas import ChunkStrategy
from app.enterprise_kb.schemas import (
    FeedbackRating,         # 用户评价枚举，例如 GOOD、BAD
    KnowledgeChatRequest,   # 知识库问答请求模型
)
from app.enterprise_kb.service import enterprise_kb_service


def main():
    """
    演示知识库文档入库、问答和用户反馈的完整流程。
    """

    # 1. 将售后文档导入知识库并建立索引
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

    # 2. 基于已建立的索引发起知识库问答
    response = enterprise_kb_service.chat(
        KnowledgeChatRequest(
            # 用户提出的问题
            question="没发货可以退钱吗？",

            # 限制只查询当前租户的知识库内容
            tenant_id="tenant_001",

            # 当前提问用户
            user_id="u_10001",

            # 最多检索 3 个相关文本块
            top_k=3,
        )
    )

    # 3. 根据本次问答的 query_id 提交用户反馈
    feedback = enterprise_kb_service.submit_feedback(
        # 关联刚刚完成的问答记录
        query_id=response.query_id,

        # 当前租户和用户信息
        tenant_id="tenant_001",
        user_id="u_10001",

        # 用户给出“好评”
        rating=FeedbackRating.GOOD,

        # 用户填写的文字评价
        comment="回答准确，有来源。",
    )

    # 输出问答结果
    print("query_id:", response.query_id)
    print("answer:", response.answer)

    # 输出反馈记录
    print("=" * 80)
    print("feedback:")
    print(asdict(feedback))


# 仅在直接运行当前文件时执行 main()
if __name__ == "__main__":
    main()