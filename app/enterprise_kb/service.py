import uuid
from dataclasses import asdict
from pathlib import Path

# 高级检索模块：请求模型、检索配置和检索模式
from app.advanced_retrieval.schemas import (
    AdvancedRetrievalRequest,
    RetrievalConfig,
    RetrievalMode,
)
from app.advanced_retrieval.service import AdvancedRetrievalService

# 文档切分模块：切分配置和切分策略
from app.document_chunking.schemas import (
    ChunkConfig,
    ChunkStrategy,
)
from app.document_chunking.service import document_chunking_service

# 文档解析模块：负责读取 PDF、Word、Markdown 等文件内容
from app.document_parsing.service import document_parsing_service

# RAG 回答生成模块
from app.enterprise_kb.answer_generator import EnterpriseRAGAnswerGenerator

# 内存版数据仓储
from app.enterprise_kb.repository import knowledge_repository

# 知识库相关数据模型
from app.enterprise_kb.schemas import (
    FeedbackRating,
    IndexFileResult,
    KnowledgeBaseStats,
    KnowledgeChatRequest,
    KnowledgeChatResponse,
    KnowledgeDocumentRecord,
    KnowledgeDocumentStatus,
    KnowledgeFeedback,
    KnowledgeQueryLog,
    KnowledgeSource,
)

# RAG 评测模块
from app.rag_evaluation.service import rag_evaluation_service

# 整体链路如下：
# 文件上传
#   → 文件解析
#   → 文本切分
#   → 补充元数据
#   → 向量化并建立索引
#   → 用户提问
#   → 混合检索与重排
#   → 基于上下文生成回答
#   → 保存问答日志与用户反馈

class EnterpriseKnowledgeBaseService:
    """
    企业知识库的核心业务服务。

    主要职责：
    1. 文档解析、切分、向量化和索引。
    2. 根据用户问题检索知识库并生成回答。
    3. 保存问答日志和用户反馈。
    4. 提供知识库统计和 RAG 效果评测。
    """

    def __init__(self):
        # 数据存储仓储：当前为内存版实现
        self.repository = knowledge_repository

        # 高级检索服务：负责向量检索、关键词检索、重排等
        self.retrieval_service = AdvancedRetrievalService()

        # 回答生成器：根据检索结果生成最终回答
        self.answer_generator = EnterpriseRAGAnswerGenerator()

    def index_file(
        self,
        file_path: str,
        tenant_id: str = "tenant_001",
        created_by: str = "system",
        doc_type: str | None = None,
        department: str | None = None,
        version: str = "v1",
        chunk_strategy: ChunkStrategy = ChunkStrategy.HEADING,
        chunk_size: int = 500,
        chunk_overlap: int = 80,
    ) -> IndexFileResult:
        """
        将文件导入知识库。

        流程：
        文件校验 → 解析 → 切分 → 添加元数据 → 向量化/索引 → 更新状态。
        """

        path = Path(file_path)

        # 校验文件路径是否存在
        if not path.exists():
            raise FileNotFoundError(
                f"文件不存在：{file_path}"
            )

        # 为本次入库文档生成唯一 ID
        document_id = f"kb_doc_{uuid.uuid4().hex[:12]}"

        # 创建初始文档记录，状态为“已上传”
        record = KnowledgeDocumentRecord(
            document_id=document_id,
            tenant_id=tenant_id,
            title=path.stem,                 # 不带扩展名的文件名
            file_name=path.name,             # 完整文件名
            file_path=str(path),
            file_type=path.suffix.lower(),   # 文件扩展名，例如 .pdf
            status=KnowledgeDocumentStatus.UPLOADED,
            metadata={
                "tenant_id": tenant_id,
                "created_by": created_by,
                "doc_type": doc_type,
                "department": department,
                "version": version,
                "is_latest": True,
            },
        )

        # 保存初始文档记录
        self.repository.save_document(record)

        try:
            # 更新状态：开始解析文件
            record.status = KnowledgeDocumentStatus.PARSING
            self.repository.save_document(record)

            # 调用文件解析服务，提取文本和文档结构
            parsed_document = document_parsing_service.parse_file(
                file_path=file_path,
                tenant_id=tenant_id,
                created_by=created_by,
            )

            # 统一 document_id，确保文档、切片和检索索引之间关联一致
            parsed_document.document_id = document_id

            # 补充后续检索时需要使用的元数据
            parsed_document.metadata.update({
                "tenant_id": tenant_id,
                "created_by": created_by,
                "doc_type": doc_type,
                "department": department,
                "version": version,
                "is_latest": True,
            })

            # 文件解析失败、不支持或需要 OCR 时，不再继续入库
            if parsed_document.status.value in [
                "failed",
                "unsupported",
                "need_ocr",
            ]:
                record.status = KnowledgeDocumentStatus.FAILED
                record.error_message = "; ".join(parsed_document.errors)
                self.repository.save_document(record)

                return IndexFileResult(
                    document=record,
                    chunk_count=0,
                    message="文档解析失败，未进入索引。",
                )

            # 更新状态：开始切分文档
            record.status = KnowledgeDocumentStatus.CHUNKING
            self.repository.save_document(record)

            # 将解析后的文档切分为多个可检索的文本块
            chunk_result = document_chunking_service.split_document(
                document=parsed_document,
                config=ChunkConfig(
                    strategy=chunk_strategy,
                    chunk_size=chunk_size,
                    chunk_overlap=chunk_overlap,
                    min_chunk_size=10,
                ),
            )

            # 为每个文本块补充检索过滤和来源展示所需的元数据
            for chunk in chunk_result.chunks:
                chunk.metadata.update({
                    "tenant_id": tenant_id,
                    "doc_type": doc_type,
                    "department": department,
                    "version": version,
                    "is_latest": True,
                    "document_id": document_id,
                    "document_title": parsed_document.title,
                    "source_path": str(path),
                })

            # 更新状态：准备生成向量并建立索引
            record.status = KnowledgeDocumentStatus.EMBEDDING
            self.repository.save_document(record)

            # 将文本块写入检索索引
            self.retrieval_service.index_chunks(
                chunk_result.chunks
            )

            # 索引成功后，更新文档最终状态和切片数量
            record.status = KnowledgeDocumentStatus.INDEXED
            record.chunk_count = len(chunk_result.chunks)
            record.title = parsed_document.title
            self.repository.save_document(record)

            return IndexFileResult(
                document=record,
                chunk_count=len(chunk_result.chunks),
                message="文档已完成解析、切分、向量化和索引。",
            )

        except Exception as exc:
            # 任意步骤出错时，更新文档状态并保留错误信息
            record.status = KnowledgeDocumentStatus.FAILED
            record.error_message = str(exc)
            self.repository.save_document(record)

            return IndexFileResult(
                document=record,
                chunk_count=0,
                message=f"文档入库失败：{exc}",
            )

    def chat(
        self,
        request: KnowledgeChatRequest,
    ) -> KnowledgeChatResponse:
        """
        执行一次知识库问答。

        流程：
        构造过滤条件 → 混合检索 → 生成答案 → 整理来源 → 保存问答日志。
        """

        # 为本次问答生成唯一查询 ID
        query_id = f"kb_query_{uuid.uuid4().hex[:12]}"

        # 默认按租户过滤，防止不同租户的数据混合检索
        metadata_filter = {
            "tenant_id": request.tenant_id,
        }

        # 合并调用方额外传入的筛选条件，例如部门、文档类型、版本等
        if request.metadata_filter:
            metadata_filter.update(request.metadata_filter)

        # 调用混合检索：向量检索 + 关键词检索 + 重排
        retrieval_response = self.retrieval_service.retrieve(
            AdvancedRetrievalRequest(
                query=request.question,
                config=RetrievalConfig(
                    mode=RetrievalMode.HYBRID,
                    top_k=request.top_k,
                    candidate_k=10,
                    vector_weight=0.7,
                    keyword_weight=0.3,
                    use_query_rewrite=True,
                    use_multi_query=True,
                    use_mmr=True,
                    use_rerank=True,
                    min_score=0.01,
                    max_context_chars=1600,
                    metadata_filter=metadata_filter,
                ),
            )
        )

        # 根据检索到的上下文生成最终答案
        answer = self.answer_generator.generate(
            question=request.question,
            retrieval_response=retrieval_response,
        )

        # 将检索结果转换为对外返回的来源信息
        sources = [
            KnowledgeSource(
                chunk_id=item.chunk_id,
                document_id=item.document_id,
                source_path=item.metadata.get("source_path"),
                heading=item.metadata.get("heading"),
                page_number=item.metadata.get("page_number"),
                score=item.final_score,
                matched_by=item.matched_by,
            )
            for item in retrieval_response.results
        ]

        # 组装问答响应
        response = KnowledgeChatResponse(
            query_id=query_id,
            question=request.question,
            answer=answer,
            sources=sources,
            context=retrieval_response.context,
            fallback_reason=retrieval_response.fallback_reason,
            debug=retrieval_response.debug,
        )

        # 保存问答日志，便于审计、统计和后续评测
        self.repository.save_query_log(
            KnowledgeQueryLog(
                query_id=query_id,
                tenant_id=request.tenant_id,
                user_id=request.user_id,
                question=request.question,
                answer=answer,
                retrieved_chunk_ids=[
                    source.chunk_id
                    for source in sources
                ],
                retrieved_scores=[
                    source.score
                    for source in sources
                ],
                sources=[
                    asdict(source)  # 将 dataclass 转为普通字典
                    for source in sources
                ],
                fallback_reason=retrieval_response.fallback_reason,
                metadata_filter=metadata_filter,
            )
        )

        return response

    def submit_feedback(
        self,
        query_id: str,
        tenant_id: str,
        user_id: str,
        rating: FeedbackRating,
        comment: str = "",
    ) -> KnowledgeFeedback:
        """为某次知识库问答提交用户反馈。"""

        # 确认该问答记录存在
        query_log = self.repository.get_query_log(query_id)

        if not query_log:
            raise ValueError(
                f"query_id 不存在：{query_id}"
            )

        # 创建反馈记录
        feedback = KnowledgeFeedback(
            feedback_id=f"kb_feedback_{uuid.uuid4().hex[:12]}",
            query_id=query_id,
            tenant_id=tenant_id,
            user_id=user_id,
            rating=rating,
            comment=comment,
        )

        # 保存反馈记录
        self.repository.save_feedback(feedback)

        return feedback

    def list_documents(
        self,
        tenant_id: str,
    ) -> list[KnowledgeDocumentRecord]:
        """获取指定租户的全部文档。"""

        return self.repository.list_documents(
            tenant_id=tenant_id
        )

    def list_query_logs(
        self,
        tenant_id: str,
        limit: int = 20,
    ) -> list[KnowledgeQueryLog]:
        """获取指定租户最近的问答日志。"""

        return self.repository.list_query_logs(
            tenant_id=tenant_id,
            limit=limit,
        )

    def list_feedbacks(
        self,
        tenant_id: str,
        limit: int = 20,
    ) -> list[KnowledgeFeedback]:
        """获取指定租户最近的用户反馈。"""

        return self.repository.list_feedbacks(
            tenant_id=tenant_id,
            limit=limit,
        )

    def get_stats(
        self,
        tenant_id: str,
    ) -> KnowledgeBaseStats:
        """统计指定租户的知识库运行数据。"""

        return KnowledgeBaseStats(
            document_count=self.repository.count_documents(tenant_id),
            indexed_document_count=self.repository.count_indexed_documents(tenant_id),
            query_count=self.repository.count_query_logs(tenant_id),
            feedback_count=self.repository.count_feedbacks(tenant_id),
        )

    def run_evaluation(self) -> dict:
        """运行完整的 RAG 效果评测，并返回评测报告。"""

        return rag_evaluation_service.run_full_report()


# 创建全局服务实例，供 API 路由或其他业务模块直接调用
enterprise_kb_service = EnterpriseKnowledgeBaseService()