from app.document_chunking.schemas import ChunkStrategy
from app.vector_knowledge.schemas import VectorSearchRequest
from app.vector_knowledge.service import VectorKnowledgeService

# 重建索引


def main():
    """演示索引、检索、清空索引，再用新参数重新索引。"""
    service = VectorKnowledgeService()

    # 第一次索引：按段落切分，目标长度为 120，重叠长度为 20
    service.index_file(
        file_path="data/sample_docs/after_sales.txt",
        tenant_id="tenant_001",
        created_by="u_10001",
        chunk_strategy=ChunkStrategy.PARAGRAPH,
        chunk_size=120,
        chunk_overlap=20,
    )

    print("first count:", service.count())  # 输出第一次索引的分块数量

    # 查询第一次索引的内容
    response = service.search(
        VectorSearchRequest(
            query="退款规则是什么？",
            top_k=3,
        )
    )

    print("first search:")
    for item in response.results:
        print(item.chunk_id, round(item.score, 4), item.content)

    print("=" * 80)

    # 清空当前向量存储中的所有分块
    service.clear_index()

    print("after clear count:", service.count())  # 清空后通常应为 0

    # 第二次索引：减小分块长度和重叠长度
    service.index_file(
        file_path="data/sample_docs/after_sales.txt",
        tenant_id="tenant_001",
        created_by="u_10001",
        chunk_strategy=ChunkStrategy.PARAGRAPH,
        chunk_size=80,
        chunk_overlap=10,
    )

    print("second count:", service.count())  # 输出重新索引后的分块数量

    # 使用同一查询查看第二次索引的检索结果
    response = service.search(
        VectorSearchRequest(
            query="退款规则是什么？",
            top_k=3,
        )
    )

    print("second search:")
    for item in response.results:
        print(item.chunk_id, round(item.score, 4), item.content)


# 直接运行此文件时才执行演示入口
if __name__ == "__main__":
    main()