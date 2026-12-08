from app.document_chunking.schemas import ChunkDocument, ChunkStrategy
from app.vector_knowledge.schemas import VectorSearchRequest
from app.vector_knowledge.service import VectorKnowledgeService

# 向量库写入和检索

def build_mock_chunks() -> list[ChunkDocument]:
    """创建用于演示向量索引和检索的模拟文档分块。"""
    return [
        ChunkDocument(
            chunk_id="chunk_after_sales_001",  # 分块的唯一标识
            document_id="doc_after_sales",  # 所属文档的标识
            title="电商售后规则",
            content="订单未发货时，用户可以申请取消订单并退款。",
            chunk_index=0,  # 该分块在文档中的序号
            strategy=ChunkStrategy.PARAGRAPH,  # 采用段落切分策略
            metadata={
                "tenant_id": "tenant_001",  # 所属租户
                "doc_type": "after_sales",  # 文档类型
                "source_path": "after_sales.txt",  # 模拟的来源文件路径
            },
        ),
        ChunkDocument(
            chunk_id="chunk_logistics_001",
            document_id="doc_logistics",
            title="物流说明",
            content="物流超过 7 天没有更新，建议联系客服协助核查。",
            chunk_index=0,
            strategy=ChunkStrategy.PARAGRAPH,
            metadata={
                "tenant_id": "tenant_001",
                "doc_type": "logistics",
                "source_path": "logistics.txt",
            },
        ),
        ChunkDocument(
            chunk_id="chunk_invoice_001",
            document_id="doc_invoice",
            title="发票规则",
            content="企业发票需要填写公司名称和纳税人识别号。",
            chunk_index=0,
            strategy=ChunkStrategy.PARAGRAPH,
            metadata={
                "tenant_id": "tenant_001",
                "doc_type": "invoice",
                "source_path": "invoice.txt",
            },
        ),
    ]


def main():
    """演示构建索引，并查询与退款相关的内容。"""
    service = VectorKnowledgeService()  # 创建知识库服务

    chunks = build_mock_chunks()  # 准备模拟分块数据

    # 将分块向量化并写入向量存储
    index_result = service.index_chunks(chunks)

    print("index_result:")
    print(index_result)  # 打印索引构建统计信息
    print("=" * 80)

    # 搜索与查询文本最相似的 3 个分块
    response = service.search(
        VectorSearchRequest(
            query="没发货可以退款吗？",
            top_k=3,
        )
    )

    print("search response:")
    for result in response.results:
        print("chunk_id:", result.chunk_id)
        print("score:", round(result.score, 4))  # 相似度分数保留 4 位小数
        print("content:", result.content)
        print("metadata:", result.metadata)
        print("-" * 80)


# 直接运行此文件时才执行演示入口
if __name__ == "__main__":
    main()