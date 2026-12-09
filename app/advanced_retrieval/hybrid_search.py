from app.advanced_retrieval.keyword_search import SimpleKeywordSearchEngine
from app.advanced_retrieval.schemas import (
    HybridSearchResult,
    RetrievalConfig,
)
from app.vector_knowledge.schemas import (
    VectorSearchRequest,
)
from app.vector_knowledge.service import VectorKnowledgeService


# 关键是合并分数。

# 作用是把两种检索方式合并：

# 用户问题
#    ├── 向量检索：理解语义相近的内容
#    └── 关键词检索：匹配明确出现的词语
#              ↓
# 按 chunk_id 合并相同文本块
#              ↓
# final_score = vector_score × vector_weight
#             + keyword_score × keyword_weight
#              ↓
# 排序并返回候选结果


class HybridRetriever:
    """
    混合检索器。

    将向量检索和关键词检索的结果合并，
    并根据配置中的权重计算最终排序分数。
    """

    def __init__(
        self,
        vector_service: VectorKnowledgeService,
        keyword_engine: SimpleKeywordSearchEngine,
    ):
        # 向量知识库服务，负责语义相似度检索。
        self.vector_service = vector_service

        # 关键词检索引擎，负责基于词语匹配进行检索。
        self.keyword_engine = keyword_engine

    def retrieve(
        self,
        query: str,
        config: RetrievalConfig,
    ) -> list[HybridSearchResult]:
        """
        根据配置执行向量检索、关键词检索或混合检索。

        Args:
            query: 用于检索的查询文本。
            config: 检索配置，包含检索模式、候选数、权重和元数据过滤条件。

        Returns:
            按最终综合得分从高到低排序的候选结果。
        """
        # 以 chunk_id 为键保存合并后的结果。
        # 同一个文本块如果同时被两种方式命中，只保留一条结果。
        merged: dict[str, HybridSearchResult] = {}

        # mode 为 vector 或 hybrid 时，执行向量检索。
        if config.mode.value in ["vector", "hybrid"]:
            vector_response = self.vector_service.search(
                VectorSearchRequest(
                    query=query,

                    # 初步召回 candidate_k 条，后续可以继续重排或筛选。
                    top_k=config.candidate_k,

                    # 将文档类型等元数据过滤条件传递给向量检索服务。
                    metadata_filter=config.metadata_filter,
                )
            )

            # 将向量检索结果转换为统一的 HybridSearchResult。
            for item in vector_response.results:
                merged[item.chunk_id] = HybridSearchResult(
                    chunk_id=item.chunk_id,
                    document_id=item.document_id,
                    content=item.content,

                    # 保存原始向量相似度分数。
                    vector_score=item.score,

                    # 此时尚未执行关键词检索，因此关键词分数为 0。
                    keyword_score=0.0,

                    # 当前最终分数为向量分数乘以向量权重。
                    final_score=item.score * config.vector_weight,

                    metadata=item.metadata,

                    # 记录该结果由向量检索命中。
                    matched_by=["vector"],
                )

        # mode 为 keyword 或 hybrid 时，执行关键词检索。
        if config.mode.value in ["keyword", "hybrid"]:
            keyword_results = self.keyword_engine.search(
                query=query,
                top_k=config.candidate_k,
                metadata_filter=config.metadata_filter,
            )

            for item in keyword_results:
                # 检查该文本块是否已经被向量检索命中。
                existing = merged.get(item.chunk_id)

                if existing:
                    # 同一文本块被向量和关键词检索同时命中。
                    existing.keyword_score = item.score

                    # 在已有向量加权分数上，加上关键词加权分数。
                    existing.final_score += (
                        item.score * config.keyword_weight
                    )

                    # 标记该结果同时来自关键词检索。
                    if "keyword" not in existing.matched_by:
                        existing.matched_by.append("keyword")

                else:
                    # 当前文本块只被关键词检索命中，创建新的统一结果。
                    merged[item.chunk_id] = HybridSearchResult(
                        chunk_id=item.chunk_id,
                        document_id=item.document_id,
                        content=item.content,

                        # 没有被向量检索命中，向量分数为 0。
                        vector_score=0.0,

                        keyword_score=item.score,

                        # 当前最终分数仅由关键词得分决定。
                        final_score=item.score * config.keyword_weight,

                        metadata=item.metadata,

                        # 记录该结果由关键词检索命中。
                        matched_by=["keyword"],
                    )

        # 将按 chunk_id 合并的字典转换为列表。
        results = list(merged.values())

        # 按综合得分从高到低排序。
        results.sort(
            key=lambda item: item.final_score,
            reverse=True,
        )

        # 返回候选结果，数量不超过 candidate_k。
        return results[:config.candidate_k]