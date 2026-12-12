from app.enterprise_kb.schemas import (
    KnowledgeDocumentRecord,  # 知识库文档的数据模型
    KnowledgeFeedback,        # 用户反馈的数据模型
    KnowledgeQueryLog,        # 问答日志的数据模型
)
# 码实现了一个“内存版知识库仓储层（Repository）”，负责保存和查询文档、问答日志、用户反馈。程序结束后数据会丢失，适合教学、测试和本地开发。
# 主要作用：
# - documents：保存上传的知识库文档及其索引状态。
# - query_logs：保存每次用户提问及系统回答，便于审计和分析。
# - feedbacks：保存用户对回答的好评、差评和评论。
# - tenant_id：实现多租户隔离，避免不同组织的数据混在一起。
# - save_* 方法：按 ID 保存数据；相同 ID 会覆盖旧记录。
# - list_*、count_* 方法：按租户查询和统计数据。


class InMemoryKnowledgeRepository:
    """
    基于内存的知识库数据仓储。

    说明：
    1. 使用 Python 字典临时保存数据，无需数据库即可运行。
    2. 重启程序后，所有保存的数据都会丢失。
    3. 生产环境通常应替换为 PostgreSQL、MySQL 等持久化数据库。
    """

    def __init__(self):
        # 键为 document_id，值为对应的文档记录
        self.documents: dict[str, KnowledgeDocumentRecord] = {}

        # 键为 query_id，值为对应的一次问答日志
        self.query_logs: dict[str, KnowledgeQueryLog] = {}

        # 键为 feedback_id，值为对应的一条用户反馈
        self.feedbacks: dict[str, KnowledgeFeedback] = {}

    def save_document(
        self,
        document: KnowledgeDocumentRecord,
    ) -> None:
        """保存或覆盖一条文档记录。"""

        self.documents[document.document_id] = document

    def get_document(
        self,
        document_id: str,
    ) -> KnowledgeDocumentRecord | None:
        """根据文档 ID 获取文档；不存在时返回 None。"""

        return self.documents.get(document_id)

    def list_documents(
        self,
        tenant_id: str,
    ) -> list[KnowledgeDocumentRecord]:
        """获取指定租户下的全部文档。"""

        return [
            document
            for document in self.documents.values()
            if document.tenant_id == tenant_id
        ]

    def save_query_log(
        self,
        query_log: KnowledgeQueryLog,
    ) -> None:
        """保存或覆盖一条问答日志。"""

        self.query_logs[query_log.query_id] = query_log

    def get_query_log(
        self,
        query_id: str,
    ) -> KnowledgeQueryLog | None:
        """根据查询 ID 获取问答日志；不存在时返回 None。"""

        return self.query_logs.get(query_id)

    def list_query_logs(
        self,
        tenant_id: str,
        limit: int = 20,
    ) -> list[KnowledgeQueryLog]:
        """获取指定租户最近保存的若干条问答日志。"""

        # 先筛选出属于当前租户的日志
        logs = [
            log
            for log in self.query_logs.values()
            if log.tenant_id == tenant_id
        ]

        # 返回最后 limit 条记录
        return logs[-limit:]

    def save_feedback(
        self,
        feedback: KnowledgeFeedback,
    ) -> None:
        """保存或覆盖一条用户反馈。"""

        self.feedbacks[feedback.feedback_id] = feedback

    def list_feedbacks(
        self,
        tenant_id: str,
        limit: int = 20,
    ) -> list[KnowledgeFeedback]:
        """获取指定租户最近保存的若干条反馈。"""

        # 先按租户筛选反馈
        items = [
            feedback
            for feedback in self.feedbacks.values()
            if feedback.tenant_id == tenant_id
        ]

        # 返回最后 limit 条反馈
        return items[-limit:]

    def count_documents(
        self,
        tenant_id: str,
    ) -> int:
        """统计指定租户的文档总数。"""

        return len(self.list_documents(tenant_id))

    def count_indexed_documents(
        self,
        tenant_id: str,
    ) -> int:
        """统计指定租户中已完成索引的文档数。"""

        return len([
            document
            for document in self.documents.values()
            if document.tenant_id == tenant_id
            and document.status.value == "indexed"
        ])

    def count_query_logs(
        self,
        tenant_id: str,
    ) -> int:
        """统计指定租户的问答次数。"""

        return len([
            log
            for log in self.query_logs.values()
            if log.tenant_id == tenant_id
        ])

    def count_feedbacks(
        self,
        tenant_id: str,
    ) -> int:
        """统计指定租户的反馈总数。"""

        return len([
            feedback
            for feedback in self.feedbacks.values()
            if feedback.tenant_id == tenant_id
        ])


# 创建一个可供其他模块直接导入和使用的全局仓储实例
knowledge_repository = InMemoryKnowledgeRepository()