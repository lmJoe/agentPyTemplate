from app.vector_knowledge.schemas import (
    EmbeddedChunk,
    VectorSearchResult,
)
from app.vector_knowledge.similarity import cosine_similarity

# 这个 InMemoryVectorStore 模拟真实向量库
# 支持：
# add
# delete
# delete_by_document_id
# similarity_search
# metadata_filter
# 真实项目里换成 Chroma、pgvector、Qdrant、Milvus，本质也是这些能力。

class InMemoryVectorStore:
    """
    教学版向量存储。

    特点：
    1. 不依赖外部数据库。
    2. 支持添加、删除和搜索。
    3. 支持按元数据筛选。
    4. 数据仅保存在进程内存中，适合教学和测试。
    """

    def __init__(self):
        """初始化存储，以分块 ID 为键保存向量数据。"""
        self.items: dict[str, EmbeddedChunk] = {}

    def add(
        self,
        embedded_chunk: EmbeddedChunk,
    ) -> None:
        """添加一个带向量的分块；若 ID 已存在，则覆盖原记录。"""
        self.items[embedded_chunk.chunk_id] = embedded_chunk

    def add_many(
        self,
        embedded_chunks: list[EmbeddedChunk],
    ) -> None:
        """批量添加分块，逐条调用 add。"""
        for item in embedded_chunks:
            self.add(item)

    def delete(
        self,
        chunk_id: str,
    ) -> None:
        """按分块 ID 删除记录；若 ID 不存在则不做处理。"""
        self.items.pop(
            chunk_id,
            None,
        )

    def delete_by_document_id(
        self,
        document_id: str,
    ) -> int:
        """删除指定文档的所有分块，并返回实际删除的数量。"""
        # 先收集待删除的 ID，避免遍历字典时直接修改字典
        chunk_ids = [
            chunk_id
            for chunk_id, item in self.items.items()
            if item.document_id == document_id
        ]

        for chunk_id in chunk_ids:
            self.delete(chunk_id)

        return len(chunk_ids)

    def clear(self) -> None:
        """清空所有已保存的向量记录。"""
        self.items.clear()

    def count(self) -> int:
        """返回当前存储的分块数量。"""
        return len(self.items)

    def similarity_search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        metadata_filter: dict | None = None,
    ) -> list[VectorSearchResult]:
        """按查询向量的余弦相似度搜索，并返回分数最高的前 top_k 条结果。"""
        candidates = list(self.items.values())  # 初始候选集为全部记录

        # 如果提供了元数据筛选条件，先过滤候选集，再计算相似度
        if metadata_filter:
            candidates = [
                item for item in candidates
                if self._match_metadata_filter(
                    item.metadata,
                    metadata_filter,
                )
            ]

        results: list[VectorSearchResult] = []

        for item in candidates:
            score = cosine_similarity(
                query_embedding,
                item.embedding,
            )

            # 将分块信息和相似度分数封装为检索结果
            results.append(
                VectorSearchResult(
                    chunk_id=item.chunk_id,
                    document_id=item.document_id,
                    content=item.content,
                    score=score,
                    metadata=item.metadata,
                )
            )

        # 分数从高到低排序，优先返回最相似的分块
        results.sort(
            key=lambda item: item.score,
            reverse=True,
        )

        return results[:top_k]

    def _match_metadata_filter(
        self,
        metadata: dict,
        metadata_filter: dict,
    ) -> bool:
        """检查一条记录的元数据是否满足所有筛选条件。

        条件值为列表时，实际值只需属于列表即可；
        否则要求实际值与条件值相等。
        """
        for key, expected_value in metadata_filter.items():
            actual_value = metadata.get(key)

            if isinstance(expected_value, list):
                if actual_value not in expected_value:
                    return False
            else:
                if actual_value != expected_value:
                    return False

        return True