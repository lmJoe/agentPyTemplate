from app.advanced_retrieval.schemas import HybridSearchResult

# 这个类的作用是在“向量检索 + 关键词检索”完成后，再依据简单业务规则调整结果顺序。
# 整体逻辑：
# 初步检索结果
#    ↓
# 提取问题中的业务关键词
#    ↓
# 文本包含关键词：每个关键词加 0.2 分
# 文档为最新版：加 0.1 分
# 文档类型匹配：加 0.1 分
#    ↓
# 更新 final_score
#    ↓
# 重新排序并返回 Top K

class SimpleRuleReranker:
    """
    基于规则的简化重排序器（Reranker）。

    它会在初步检索完成后，根据业务关键词、文档是否为最新版本、
    文档类型等规则，为候选结果增加额外分数并重新排序。

    生产环境可替换为更精确的语义重排序模型，例如：
    1. Cross Encoder Reranker
    2. Cohere Rerank
    3. BGE Reranker
    4. VoyageAI Rerank
    """

    def rerank(
        self,
        query: str,
        candidates: list[HybridSearchResult],
        top_k: int,
    ) -> list[HybridSearchResult]:
        """
        对候选检索结果进行规则加分和重新排序。

        Args:
            query: 用户的查询文本。
            candidates: 初步检索得到的候选结果。
            top_k: 最终返回的结果数量。

        Returns:
            根据新 final_score 排序后的前 top_k 条结果。
        """
        # 从用户问题中提取预定义的业务关键词。
        query_keywords = self._extract_business_keywords(query)

        reranked: list[HybridSearchResult] = []

        for item in candidates:
            # 每条候选结果的额外加分。
            bonus = 0.0

            # 当前候选文本内容。
            content = item.content

            # 若候选文本包含用户问题中的业务关键词，则加分。
            # 每匹配一个关键词，加 0.2 分。
            for keyword in query_keywords:
                if keyword in content:
                    bonus += 0.2

            # 如果该文档是最新版本，额外加 0.1 分。
            if item.metadata.get("is_latest") is True:
                bonus += 0.1

            # 如果文档类型出现在用户查询中，额外加 0.1 分。
            #
            # 例如 metadata["doc_type"] 为 "invoice"，
            # 且 query 中也包含 "invoice" 时可命中。
            if (
                item.metadata.get("doc_type")
                and item.metadata.get("doc_type") in query
            ):
                bonus += 0.1

            # 在已有的混合检索得分基础上叠加规则分。
            item.final_score = item.final_score + bonus

            # 保存处理后的结果。
            reranked.append(item)

        # 按更新后的综合得分从高到低排序。
        reranked.sort(
            key=lambda item: item.final_score,
            reverse=True,
        )

        # 返回前 top_k 条结果。
        return reranked[:top_k]

    def _extract_business_keywords(
        self,
        query: str,
    ) -> list[str]:
        """
        从用户查询中提取预定义的业务关键词。

        除了直接匹配外，也会处理一些口语化表达，
        例如将“退钱”“不想要”扩展为“退款”“未发货”。
        """
        keywords = []

        # 直接识别的业务关键词。
        for keyword in [
            "退款",
            "未发货",
            "退货",
            "物流",
            "快递",
            "发票",
            "年假",
            "报销",
            "合同",
            "付款",
        ]:
            if keyword in query:
                keywords.append(keyword)

        # 处理退款场景中的常见口语表达。
        if "退钱" in query or "不想要" in query:
            keywords.extend(["退款", "未发货"])

        # dict.fromkeys() 可去重并保持原有顺序。
        return list(dict.fromkeys(keywords))