from app.advanced_retrieval.schemas import HybridSearchResult
from app.vector_knowledge.similarity import cosine_similarity
from app.vector_knowledge.service import VectorKnowledgeService

# MMRSelector 的作用是解决“检索结果内容高度重复”的问题。


class MMRSelector:
    """
    MMR（Maximum Marginal Relevance，最大边际相关性）结果选择器。

    用于在保证检索结果与查询相关的前提下，
    尽量减少结果之间内容重复的问题。
    """

    def __init__(
        self,
        vector_service: VectorKnowledgeService,
    ):
        # 向量服务：用于将查询文本和候选文本转换为向量。
        self.vector_service = vector_service

    def select(
        self,
        query: str,
        candidates: list[HybridSearchResult],
        top_k: int,
        lambda_mult: float = 0.7,
    ) -> list[HybridSearchResult]:
        """
        使用 MMR 算法，从候选结果中选择兼顾相关性和多样性的 Top K 结果。

        Args:
            query: 用户查询文本。
            candidates: 已经过初步检索和排序的候选结果。
            top_k: 最终需要保留的结果数量。
            lambda_mult: 相关性权重，建议范围为 0 到 1。
                - 越接近 1：越重视与查询的相关性；
                - 越接近 0：越重视结果间的差异性。

        Returns:
            经 MMR 选择后的结果列表。
        """
        # 没有候选结果时，直接返回空列表。
        if not candidates:
            return []

        # 如果候选数量不超过所需数量，无须执行 MMR 筛选。
        if top_k >= len(candidates):
            return candidates

        # 将用户查询转换为向量，用于衡量候选文本与问题的相关性。
        query_embedding = self.vector_service.embedding_service.embed_text(
            query
        )

        # 预先计算每个候选文本块的向量，避免在后续循环中反复生成。
        # 使用 chunk_id 作为键，方便快速查找对应向量。
        candidate_embeddings = {
            item.chunk_id: self.vector_service.embedding_service.embed_text(
                item.content
            )
            for item in candidates
        }

        # 已选中的结果。
        selected: list[HybridSearchResult] = []

        # 还未被选中的候选结果。
        remaining = candidates[:]

        # 每次从剩余结果中选出 MMR 分数最高的一项。
        while remaining and len(selected) < top_k:
            best_item = None
            best_score = -999999.0

            for item in remaining:
                # relevance：当前候选文本与用户问题的语义相关性。
                relevance = cosine_similarity(
                    query_embedding,
                    candidate_embeddings[item.chunk_id],
                )

                if not selected:
                    # 第一个结果没有已选项可比较，不需要重复度惩罚。
                    diversity_penalty = 0.0
                else:
                    # 计算当前候选与所有已选结果的最大相似度。
                    # 越相似，说明内容越可能重复，惩罚越高。
                    diversity_penalty = max(
                        cosine_similarity(
                            candidate_embeddings[item.chunk_id],
                            candidate_embeddings[selected_item.chunk_id],
                        )
                        for selected_item in selected
                    )

                # MMR 公式：
                #
                # MMR = λ × relevance - (1 - λ) × diversity_penalty
                #
                # relevance 越高越好；
                # 与已选结果越重复，惩罚越大。
                mmr_score = (
                    lambda_mult * relevance
                    - (1 - lambda_mult) * diversity_penalty
                )

                # 保留当前轮次中 MMR 分数最高的候选结果。
                if mmr_score > best_score:
                    best_score = mmr_score
                    best_item = item

            # 理论上通常不会发生；用于防止异常情况导致死循环。
            if best_item is None:
                break

            # 将最佳结果加入最终结果列表。
            selected.append(best_item)

            # 从候选列表中移除已选结果，保证同一文本块不会重复返回。
            remaining = [
                item
                for item in remaining
                if item.chunk_id != best_item.chunk_id
            ]

        return selected