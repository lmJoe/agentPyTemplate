from app.vector_knowledge.demo_03_vector_store import build_mock_chunks
from app.vector_knowledge.schemas import VectorSearchRequest
from app.vector_knowledge.service import VectorKnowledgeService

# metadata filter

# metadata_filter 会先筛选候选分块，再对筛选结果计算相似度。因此，“只查售后规则”和“只查发票规则”分别限制了检索范围；
# 如果某个类型没有匹配的内容，结果仍可能包含该类型的分块，因为过滤条件限制的是文档类型，而不是文本是否真的回答了问题。
# metadata filter 非常重要。
# 比如用户问退款，就应该优先查：doc_type=after_sales，而不是把发票、物流、合同都一起查。
# 企业知识库里，metadata filter 还能做：租户隔离，部门隔离，权限过滤，版本过滤，文档类型过滤


def print_results(title: str, response):
    """打印检索标题，以及每条结果的分块信息、分数和文档类型。"""
    print(title)
    print("=" * 80)

    for result in response.results:
        print("chunk_id:", result.chunk_id)
        print("score:", round(result.score, 4))  # 相似度分数保留 4 位小数
        print("doc_type:", result.metadata.get("doc_type"))  # 从元数据中读取文档类型
        print("content:", result.content)
        print("-" * 80)

    print("=" * 120)


def main():
    """索引模拟数据，并比较不同元数据条件下的搜索结果。"""
    service = VectorKnowledgeService()

    # 先将模拟分块向量化并写入向量存储
    service.index_chunks(build_mock_chunks())

    # 不传元数据过滤条件，搜索所有已索引分块
    no_filter = service.search(
        VectorSearchRequest(
            query="退款规则是什么？",
            top_k=3,
        )
    )

    print_results("不加 filter", no_filter)

    # 只在 doc_type 为 after_sales 的分块中搜索
    after_sales_filter = service.search(
        VectorSearchRequest(
            query="退款规则是什么？",
            top_k=3,
            metadata_filter={
                "doc_type": "after_sales",
            },
        )
    )

    print_results("只查售后规则", after_sales_filter)

    # 只在 doc_type 为 invoice 的分块中搜索
    invoice_filter = service.search(
        VectorSearchRequest(
            query="退款规则是什么？",
            top_k=3,
            metadata_filter={
                "doc_type": "invoice",
            },
        )
    )

    print_results("只查发票规则", invoice_filter)


# 直接运行此文件时才执行演示入口
if __name__ == "__main__":
    main()