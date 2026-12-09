import math
import re
from collections import Counter

from app.advanced_retrieval.schemas import KeywordSearchResult
from app.vector_knowledge.schemas import EmbeddedChunk

# 该类的作用是实现一个轻量级关键词搜索流程：

# 加入文本块
#    ↓
# 分词并统计每个词出现于多少个文本块中（DF）
#    ↓
# 用户输入查询
#    ↓
# 查询分词 + 元数据过滤
#    ↓
# 计算 TF × IDF 得分
#    ↓
# 按分数排序，返回 Top K 结果
# 核心评分逻辑是：
# - TF：某个查询词在当前文本块里出现得越多，分数越高。
# - IDF：一个词越罕见，区分度越高，权重越大。
# - 文本长度归一化：避免长文本仅因为包含更多词而获得不合理的高分。
# - 元数据过滤：可将搜索范围限定到指定文档类型，例如只检索发票文档或员工手册。


class SimpleKeywordSearchEngine:
    """
    简化版关键词检索引擎。

    实现了基础的关键词匹配和 IDF（逆文档频率）加权，
    用于根据用户查询，从已加入的文本块中找出最相关的内容。

    注意：这不是完整的 BM25 算法，主要用于教学或轻量级场景。
    """

    def __init__(self):
        # 以 chunk_id 为键保存所有已索引的文本块。
        self.items: dict[str, EmbeddedChunk] = {}

        # 记录每个词出现在哪些文本块中，即文档频率（Document Frequency）。
        self.doc_freq: Counter[str] = Counter()

        # 当前索引中的文本块总数。
        self.total_docs = 0

    def add_many(
        self,
        chunks: list[EmbeddedChunk],
    ) -> None:
        """
        批量加入待检索的文本块，并重建词频索引。

        如果 chunk_id 已存在，新加入的文本块会覆盖原有文本块。
        """
        for chunk in chunks:
            self.items[chunk.chunk_id] = chunk

        # 文本块集合改变后，需要重新计算每个词的文档频率。
        self._rebuild_doc_freq()

    def clear(self) -> None:
        """清空全部文本块及其关键词索引。"""
        self.items.clear()
        self.doc_freq.clear()
        self.total_docs = 0

    def search(
        self,
        query: str,
        top_k: int = 10,
        metadata_filter: dict | None = None,
    ) -> list[KeywordSearchResult]:
        """
        根据关键词查询文本块，并返回得分最高的结果。

        Args:
            query: 用户输入的检索问题。
            top_k: 最多返回多少条结果。
            metadata_filter: 可选元数据过滤条件，例如：
                {"doc_type": "invoice"}
                {"category": ["policy", "manual"]}

        Returns:
            按相关性得分从高到低排列的关键词检索结果。
        """
        # 将查询文本拆分为可匹配的词项。
        query_terms = self._tokenize(query)

        # 默认在所有已加入的文本块中搜索。
        candidates = list(self.items.values())

        # 如果提供了元数据过滤条件，先缩小候选文本块范围。
        if metadata_filter:
            candidates = [
                item
                for item in candidates
                if self._match_metadata_filter(
                    item.metadata,
                    metadata_filter,
                )
            ]

        results: list[KeywordSearchResult] = []

        # 依次计算每个候选文本块与查询的匹配得分。
        for item in candidates:
            score = self._score(
                query_terms=query_terms,
                content=item.content,
            )

            # 分数小于等于 0，说明没有有效关键词匹配，不返回该结果。
            if score <= 0:
                continue

            results.append(
                KeywordSearchResult(
                    chunk_id=item.chunk_id,
                    document_id=item.document_id,
                    content=item.content,
                    score=score,
                    metadata=item.metadata,
                )
            )

        # 按得分从高到低排序。
        results.sort(
            key=lambda item: item.score,
            reverse=True,
        )

        # 只返回前 top_k 条。
        return results[:top_k]

    def _score(
        self,
        query_terms: list[str],
        content: str,
    ) -> float:
        """
        计算查询词与文本内容之间的相关性得分。

        使用的简化公式为：

            score += (词频 / 文本词数) × IDF

        其中：
        - 词频（TF）：某查询词在当前文本块中出现的次数；
        - IDF：词越少出现在其他文本块中，权重越高。
        """
        if not query_terms:
            return 0.0

        # 对文本块内容分词，并统计每个词出现的次数。
        content_terms = self._tokenize(content)
        term_count = Counter(content_terms)

        # 防止空文本导致除以 0。
        content_len = max(len(content_terms), 1)

        score = 0.0

        # 分别计算每个查询词对总分的贡献。
        for term in query_terms:
            tf = term_count.get(term, 0)

            # 当前文本块不包含该查询词，跳过。
            if tf == 0:
                continue

            # df 表示包含该词的文本块数量。
            df = self.doc_freq.get(term, 0)

            # 平滑后的 IDF：
            # 高频通用词的 IDF 较低，罕见词的 IDF 较高。
            idf = math.log(
                (self.total_docs + 1) / (df + 1)
            ) + 1

            # 用文本长度归一化词频，避免长文本仅因词更多而占优势。
            score += (tf / content_len) * idf

        return score

    def _rebuild_doc_freq(self) -> None:
        """
        重建文档频率索引。

        文档频率只关心“某个词是否出现在文本块中”，
        不关心它在同一文本块中出现多少次。
        """
        self.doc_freq.clear()
        self.total_docs = len(self.items)

        for item in self.items.values():
            # set() 用于去重，确保一个词在同一文本块中只计数一次。
            terms = set(
                self._tokenize(item.content)
            )

            for term in terms:
                self.doc_freq[term] += 1

    def _tokenize(
        self,
        text: str,
    ) -> list[str]:
        """
        对中英文文本进行简易分词。

        分词结果包括：
        - 英文、数字、下划线和连字符组成的连续词；
        - 每个单独的中文字符；
        - 预定义的业务词组，例如“退款”“年假”“纳税人识别号”。

        业务词组的加入可以让系统既匹配单个汉字，
        也能匹配更有业务意义的完整词语。
        """
        normalized = text.lower().strip()

        # 提取英文单词、数字、下划线和连字符组成的词。
        english_terms = re.findall(
            r"[a-zA-Z0-9_-]+",
            normalized,
        )

        # 简化中文分词：将每个汉字作为一个词项。
        chinese_terms = [
            char
            for char in normalized
            if "\u4e00" <= char <= "\u9fff"
        ]

        # 额外识别常见业务词组，提升领域关键词的匹配效果。
        business_terms = []

        for term in [
            "未发货",
            "已发货",
            "退款",
            "退货",
            "物流",
            "快递",
            "发票",
            "年假",
            "报销",
            "合同",
            "付款",
            "审批记录",
            "纳税人识别号",
        ]:
            if term in normalized:
                business_terms.append(term)

        return english_terms + chinese_terms + business_terms

    def _match_metadata_filter(
        self,
        metadata: dict,
        metadata_filter: dict,
    ) -> bool:
        """
        判断文本块元数据是否满足过滤条件。

        支持两种条件：
        - 单值匹配：{"doc_type": "invoice"}
        - 多值匹配：{"doc_type": ["invoice", "policy"]}
        """
        for key, expected_value in metadata_filter.items():
            actual_value = metadata.get(key)

            # 过滤条件为列表时，只要实际值属于列表即可通过。
            if isinstance(expected_value, list):
                if actual_value not in expected_value:
                    return False

            # 普通值时要求完全相等。
            else:
                if actual_value != expected_value:
                    return False

        # 所有条件都符合。
        return True