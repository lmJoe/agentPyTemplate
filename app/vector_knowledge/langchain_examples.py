"""
LangChain VectorStore 示例。

说明：
1. 需要安装 langchain-core。
2. 使用 InMemoryVectorStore 演示向量存储和检索。
3. 实际项目中可以根据需要换成 Chroma、PGVector、Qdrant 或 Milvus。
"""


def demo_langchain_in_memory_vector_store():
    """创建示例文档，添加到内存向量库并执行一次过滤搜索。"""
    from langchain_core.documents import Document
    from langchain_core.embeddings import Embeddings
    from langchain_core.vectorstores import InMemoryVectorStore

    class SimpleEmbeddings(Embeddings):
        """根据少量关键词生成三维示例向量，不用于真实语义检索。"""

        def embed_documents(self, texts: list[str]) -> list[list[float]]:
            """批量向量化文档；逐条复用查询向量化逻辑。"""
            return [
                self.embed_query(text)
                for text in texts
            ]

        def embed_query(self, text: str) -> list[float]:
            """根据文本中的关键词设置对应维度。"""
            vector = [0.0, 0.0, 0.0]

            # 第 0 维代表售后、退款相关内容
            if "退款" in text or "未发货" in text:
                vector[0] = 1.0

            # 第 1 维代表物流相关内容
            if "物流" in text or "快递" in text:
                vector[1] = 1.0

            # 第 2 维代表发票相关内容
            if "发票" in text:
                vector[2] = 1.0

            return vector

    # 创建 LangChain Document；正文用于向量化，metadata 用于筛选和追踪来源
    documents = [
        Document(
            page_content="订单未发货时，可以申请取消订单并退款。",
            metadata={
                "source": "after_sales",
                "doc_type": "after_sales",
            },
        ),
        Document(
            page_content="物流超过 7 天没有更新，建议联系客服。",
            metadata={
                "source": "logistics",
                "doc_type": "logistics",
            },
        ),
        Document(
            page_content="企业发票需要填写公司名称和纳税人识别号。",
            metadata={
                "source": "invoice",
                "doc_type": "invoice",
            },
        ),
    ]

    # 创建使用 SimpleEmbeddings 的内存向量库
    vector_store = InMemoryVectorStore(
        embedding=SimpleEmbeddings()
    )

    # 将文档向量化并添加到向量库
    vector_store.add_documents(documents)

    # 搜索与问题相似的前 2 条结果，并只保留售后类型文档
    results = vector_store.similarity_search(
        "没发货可以退款吗？",
        k=2,
        filter={
            "doc_type": "after_sales",
        },
    )

    # 输出命中文档的正文和元数据
    for doc in results:
        print(doc.page_content, doc.metadata)


def main():
    """运行 LangChain 内存向量库演示。"""
    demo_langchain_in_memory_vector_store()


# 直接运行此文件时才执行演示入口
if __name__ == "__main__":
    main()