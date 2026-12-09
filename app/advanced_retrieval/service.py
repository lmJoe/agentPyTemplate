from app.advanced_retrieval.context_builder import RAGContextBuilder
from app.advanced_retrieval.hybrid_search import HybridRetriever
from app.advanced_retrieval.keyword_search import SimpleKeywordSearchEngine
from app.advanced_retrieval.mmr import MMRSelector
from app.advanced_retrieval.query_rewrite import (
    RuleBasedMultiQueryExpander,
    RuleBasedQueryRewriter,
)
from app.advanced_retrieval.reranker import SimpleRuleReranker
from app.advanced_retrieval.schemas import (
    AdvancedRetrievalRequest,
    AdvancedRetrievalResponse,
    HybridSearchResult,
    RetrievalConfig,
)
from app.document_chunking.schemas import ChunkDocument, ChunkStrategy
from app.vector_knowledge.service import VectorKnowledgeService


# 用户问题
#   ↓
# 查询改写与意图识别
#   ↓
# 多查询扩展
#   ↓
# 向量检索 + 关键词检索
#   ↓
# 结果合并、排序、去重
#   ↓
# MMR：减少相似内容重复
#   ↓
# Rerank：根据业务规则再次排序
#   ↓
# 判断最低分数阈值
#   ↓
# 构建 RAG 上下文、来源信息或返回兜底原因



class AdvancedRetrievalService:
    """
    高级检索服务总入口。

    将以下能力串联为完整 RAG 检索流程：
    1. 文本分块向量化与索引；
    2. 查询改写；
    3. 多查询扩展；
    4. 向量与关键词混合检索；
    5. 结果去重；
    6. MMR 多样性筛选；
    7. 规则重排序；
    8. RAG 上下文与引用来源构建。
    """

    def __init__(self):
        # 向量知识库服务：负责文本向量化、向量存储和语义检索。
        self.vector_service = VectorKnowledgeService()

        # 关键词检索引擎：负责基于词语匹配的检索。
        self.keyword_engine = SimpleKeywordSearchEngine()

        # 查询改写器：识别用户意图、提取关键词、补充过滤条件。
        self.query_rewriter = RuleBasedQueryRewriter()

        # 多查询扩展器：为同一问题生成多个相近问法。
        self.multi_query_expander = RuleBasedMultiQueryExpander()

        # 混合检索器：合并向量检索和关键词检索的结果。
        self.hybrid_retriever = HybridRetriever(
            vector_service=self.vector_service,
            keyword_engine=self.keyword_engine,
        )

        # MMR 选择器：在相关性和结果多样性之间取得平衡。
        self.mmr_selector = MMRSelector(
            vector_service=self.vector_service,
        )

        # 规则重排序器：根据关键词、文档版本等规则进一步调整分数。
        self.reranker = SimpleRuleReranker()

        # 上下文构建器：将最终结果拼接为可提供给大模型的上下文。
        self.context_builder = RAGContextBuilder()

    def index_chunks(
        self,
        chunks: list[ChunkDocument],
    ) -> None:
        """
        将文档分块同时写入向量索引和关键词索引。

        Args:
            chunks: 已完成切分的文档块列表。
        """
        # 将文本块转换为带向量的 EmbeddedChunk。
        embedded_chunks = self.vector_service.embedding_service.embed_chunks(
            chunks
        )

        # 写入向量数据库，用于语义相似度检索。
        self.vector_service.vector_store.add_many(
            embedded_chunks
        )

        # 写入关键词检索引擎，用于关键词匹配检索。
        self.keyword_engine.add_many(
            embedded_chunks
        )

    def clear_index(self) -> None:
        """清空向量索引和关键词索引。"""
        self.vector_service.clear_index()
        self.keyword_engine.clear()

    def retrieve(
        self,
        request: AdvancedRetrievalRequest,
    ) -> AdvancedRetrievalResponse:
        """
        执行完整的高级检索流程。

        Args:
            request: 包含用户问题和检索配置的请求对象。

        Returns:
            AdvancedRetrievalResponse:
            包含改写问题、实际检索语句、结果、RAG 上下文、
            引用来源、兜底原因和调试信息。
        """
        query = request.query
        config = request.config

        # 默认不使用问题改写结果。
        rewrite_result = None

        # 默认直接使用用户原始问题进行检索。
        rewritten_query = query

        # 复制用户传入的元数据过滤条件，避免修改原始配置对象。
        merged_filters = dict(config.metadata_filter or {})

        # 如果启用了查询改写，识别意图并生成更适合检索的查询语句。
        if config.use_query_rewrite:
            rewrite_result = self.query_rewriter.rewrite(query)
            rewritten_query = rewrite_result.rewritten_query

            # 当用户没有手动指定元数据过滤条件时，
            # 使用意图识别推断出的文档类型过滤条件。
            if not config.metadata_filter and rewrite_result.filters:
                merged_filters.update(rewrite_result.filters)

        # 创建最终生效的检索配置。
        # 这里会把由查询改写推断出的 filters 合并进去。
        effective_config = RetrievalConfig(
            mode=config.mode,
            top_k=config.top_k,
            candidate_k=config.candidate_k,
            vector_weight=config.vector_weight,
            keyword_weight=config.keyword_weight,
            use_query_rewrite=config.use_query_rewrite,
            use_multi_query=config.use_multi_query,
            use_mmr=config.use_mmr,
            use_rerank=config.use_rerank,
            min_score=config.min_score,
            max_context_chars=config.max_context_chars,
            metadata_filter=merged_filters or None,
        )

        # 默认只检索改写后的查询。
        queries = [rewritten_query]

        # 启用多查询时，生成原问题、改写问题及意图相关扩展问法。
        if config.use_multi_query:
            expanded = self.multi_query_expander.expand(
                query=query,
                rewrite_result=rewrite_result,
            )
            queries = expanded.queries

        # 对所有查询分别执行混合检索，并汇总全部候选结果。
        candidates = self._retrieve_multi_queries(
            queries=queries,
            config=effective_config,
        )

        # 多个相似查询可能命中同一文本块，需要按 chunk_id 去重。
        candidates = self._deduplicate_results(candidates)

        # 启用 MMR 时，减少最终候选结果之间的内容重复。
        if config.use_mmr:
            candidates = self.mmr_selector.select(
                query=rewritten_query,
                candidates=candidates,

                # 选择数量不超过候选数量和 candidate_k。
                top_k=min(config.candidate_k, len(candidates)),
                lambda_mult=0.7,
            )

        # 启用重排序时，依据业务规则再次调整候选结果的排名。
        if config.use_rerank:
            final_results = self.reranker.rerank(
                query=rewritten_query,
                candidates=candidates,
                top_k=config.top_k,
            )
        else:
            # 未启用重排序时，直接保留前 top_k 条候选结果。
            final_results = candidates[:config.top_k]

        fallback_reason = None

        # 没有任何检索结果时，触发兜底。
        if not final_results:
            fallback_reason = "no_retrieval_results"

        # 第一条结果分数低于最低阈值时，认为结果不可靠。
        elif final_results[0].final_score < config.min_score:
            fallback_reason = "top_score_below_threshold"

        # 触发兜底时，不向大模型传入低质量或空的知识库上下文。
        if fallback_reason:
            context = ""
            sources = []
        else:
            # 将最终结果构造成 RAG Prompt 使用的上下文及来源信息。
            context, sources = self.context_builder.build_context(
                results=final_results,
                max_chars=config.max_context_chars,
            )

        return AdvancedRetrievalResponse(
            # 用户的原始问题。
            original_query=query,

            # 实际用于语义检索和重排序的改写问题。
            rewritten_query=rewritten_query,

            # 本次实际执行过的一个或多个查询。
            queries=queries,

            # 发生兜底时返回空结果，防止调用方误用低质量内容。
            results=[] if fallback_reason else final_results,

            # 可直接传给 LLM 的上下文文本。
            context=context,

            # 用于引用展示的结构化来源信息。
            sources=sources,

            # 兜底原因；正常检索成功时为 None。
            fallback_reason=fallback_reason,

            # 用于排查检索过程的调试信息。
            debug={
                "candidate_count": len(candidates),
                "metadata_filter": effective_config.metadata_filter,
                "use_query_rewrite": config.use_query_rewrite,
                "use_multi_query": config.use_multi_query,
                "use_mmr": config.use_mmr,
                "use_rerank": config.use_rerank,
            },
        )

    def _retrieve_multi_queries(
        self,
        queries: list[str],
        config: RetrievalConfig,
    ) -> list[HybridSearchResult]:
        """
        对多个查询语句分别执行混合检索，并合并结果。
        """
        all_results: list[HybridSearchResult] = []

        for query in queries:
            # 每个扩展问题均执行一次向量 + 关键词混合检索。
            results = self.hybrid_retriever.retrieve(
                query=query,
                config=config,
            )

            all_results.extend(results)

        # 先按综合分数排序，方便后续去重时优先保留较高分版本。
        all_results.sort(
            key=lambda item: item.final_score,
            reverse=True,
        )

        return all_results

    def _deduplicate_results(
        self,
        results: list[HybridSearchResult],
    ) -> list[HybridSearchResult]:
        """
        按 chunk_id 合并多个查询命中的重复文本块。

        对同一文本块，保留各项分数中的最大值，
        并合并其向量检索和关键词检索命中来源。
        """
        merged: dict[str, HybridSearchResult] = {}

        for item in results:
            existing = merged.get(item.chunk_id)

            # 当前文本块首次出现时直接保存。
            if not existing:
                merged[item.chunk_id] = item
                continue

            # 同一文本块多次命中时，保留最高综合分数。
            existing.final_score = max(
                existing.final_score,
                item.final_score,
            )

            # 保留最高向量得分和关键词得分。
            existing.vector_score = max(
                existing.vector_score,
                item.vector_score,
            )
            existing.keyword_score = max(
                existing.keyword_score,
                item.keyword_score,
            )

            # 合并命中来源，例如 vector 和 keyword。
            for source in item.matched_by:
                if source not in existing.matched_by:
                    existing.matched_by.append(source)

        deduped = list(merged.values())

        # 去重后重新按最终得分排序。
        deduped.sort(
            key=lambda item: item.final_score,
            reverse=True,
        )

        return deduped


def build_sample_chunks() -> list[ChunkDocument]:
    """
    构造用于演示和测试的示例文档块。

    内容涵盖售后、物流、发票、年假和报销等业务知识。
    """
    return [
        ChunkDocument(
            chunk_id="after_sales_001",
            document_id="doc_after_sales",
            title="电商售后规则",
            content="订单未发货时，用户可以申请取消订单并退款。退款通常会在审核通过后 1 到 3 个工作日原路返回。",
            chunk_index=0,
            strategy=ChunkStrategy.PARAGRAPH,
            metadata={
                "tenant_id": "tenant_001",
                "doc_type": "after_sales",
                "source_path": "data/sample_docs/after_sales.txt",
                "heading": "未发货退款规则",
                "is_latest": True,
            },
        ),
        ChunkDocument(
            chunk_id="after_sales_002",
            document_id="doc_after_sales",
            title="电商售后规则",
            content="订单已发货后，用户需要收到商品后再发起退货退款申请。如果商品存在质量问题，可以提交照片或视频凭证。",
            chunk_index=1,
            strategy=ChunkStrategy.PARAGRAPH,
            metadata={
                "tenant_id": "tenant_001",
                "doc_type": "after_sales",
                "source_path": "data/sample_docs/after_sales.txt",
                "heading": "已发货退货规则",
                "is_latest": True,
            },
        ),
        ChunkDocument(
            chunk_id="logistics_001",
            document_id="doc_logistics",
            title="物流说明",
            content="订单发货后，用户可以通过物流单号查询配送进度。如果物流超过 7 天没有更新，建议联系客服协助核查。",
            chunk_index=0,
            strategy=ChunkStrategy.PARAGRAPH,
            metadata={
                "tenant_id": "tenant_001",
                "doc_type": "logistics",
                "source_path": "data/sample_docs/logistics.txt",
                "heading": "物流异常处理",
                "is_latest": True,
            },
        ),
        ChunkDocument(
            chunk_id="invoice_001",
            document_id="doc_invoice",
            title="发票规则",
            content="用户可以在订单完成后申请开具电子发票。企业发票需要填写公司名称和纳税人识别号。",
            chunk_index=0,
            strategy=ChunkStrategy.PARAGRAPH,
            metadata={
                "tenant_id": "tenant_001",
                "doc_type": "invoice",
                "source_path": "data/sample_docs/invoice.txt",
                "heading": "发票申请规则",
                "is_latest": True,
            },
        ),
        ChunkDocument(
            chunk_id="employee_001",
            document_id="doc_employee_handbook",
            title="员工手册",
            content="员工入职满一年后，可以按照公司制度申请年假。年假申请需要提前提交审批。",
            chunk_index=0,
            strategy=ChunkStrategy.HEADING,
            metadata={
                "tenant_id": "tenant_001",
                "doc_type": "employee_handbook",
                "source_path": "data/sample_docs/employee_handbook.md",
                "heading": "年假制度",
                "department": "hr",
                "is_latest": True,
            },
        ),
        ChunkDocument(
            chunk_id="employee_002",
            document_id="doc_employee_handbook",
            title="员工手册",
            content="差旅报销需要提交发票、行程单和审批记录。报销申请需要按照公司流程提交。",
            chunk_index=1,
            strategy=ChunkStrategy.HEADING,
            metadata={
                "tenant_id": "tenant_001",
                "doc_type": "employee_handbook",
                "source_path": "data/sample_docs/employee_handbook.md",
                "heading": "报销制度",
                "department": "finance",
                "is_latest": True,
            },
        ),
    ]


# 创建全局服务实例，并在程序启动时写入示例知识库数据。
advanced_retrieval_service = AdvancedRetrievalService()
advanced_retrieval_service.index_chunks(build_sample_chunks())