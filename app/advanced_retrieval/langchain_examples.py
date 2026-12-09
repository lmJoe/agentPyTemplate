"""
LangChain 高级 Retrieval 示例。

说明：
1. 这些示例展示 LangChain 生态中常见的检索写法。
2. 当前项目默认运行自定义的教学版 advanced_retrieval。
3. 真实项目中可按需要逐步替换为 LangChain 内置组件。
"""


# 这四个示例分别对应前面自定义高级检索模块中的不同能力：
# LangChain 示例	对应能力	作用
# demo_vectorstore_as_mmr_retriever	MMR	减少检索结果之间的内容重复
# demo_bm25_retriever	关键词检索	基于关键词和词频进行排序
# demo_multi_query_retriever	多查询扩展	用多个相似问法提高召回率
# demo_cross_encoder_reranker	Rerank	对候选结果进行更精确的二次排序

# 整体调用关系可理解为：
# 用户问题
#   ↓
# 基础检索器召回候选文档
#   ↓
# 可选：MultiQuery 生成多个问法
#   ↓
# 可选：MMR 减少重复内容
#   ↓
# 可选：Cross Encoder 重新排序
#   ↓
# 返回最相关的文档
# Cross Encoder Reranker 通常准确度更高，但比普通向量检索更耗时；因此常见做法是“先快速召回较多候选，再对少量候选进行重排序”。

def demo_vectorstore_as_mmr_retriever(vectorstore):
    """
    使用向量库内置的 MMR 检索器。

    MMR 会在保证查询相关性的同时，
    尽量避免返回内容高度重复的文档。
    """
    retriever = vectorstore.as_retriever(
        # 指定检索策略为 MMR（最大边际相关性）。
        search_type="mmr",

        search_kwargs={
            # 最终返回 5 个文档。
            "k": 5,

            # 先从向量库召回 20 个候选文档，
            # 再通过 MMR 从中选择更有多样性的 5 个结果。
            "fetch_k": 20,

            # 控制相关性和多样性的权重。
            # 越接近 1 越重视相关性，越接近 0 越重视多样性。
            "lambda_mult": 0.5,
        },
    )

    # invoke() 执行检索，并返回相关文档列表。
    return retriever.invoke("订单未发货可以退款吗？")


def demo_bm25_retriever(documents):
    """
    使用 BM25 算法进行关键词检索。

    BM25 是经典的文本关键词排序算法，
    对明确的词语匹配场景通常很有效。
    """
    # 函数内部导入，使示例模块在未安装相关依赖时不一定立即报错。
    from langchain_community.retrievers import BM25Retriever

    # 根据 LangChain Document 列表构建 BM25 检索器。
    retriever = BM25Retriever.from_documents(
        documents
    )

    # 设置最多返回 5 条结果。
    retriever.k = 5

    # 根据“退款”和“未发货”两个关键词执行检索。
    return retriever.invoke("退款 未发货")


def demo_multi_query_retriever(llm, base_retriever):
    """
    使用大模型生成多个查询表达，再合并检索结果。

    适用于用户表达口语化、模糊或单一问法召回不足的情况。
    """
    from langchain_classic.retrievers.multi_query import MultiQueryRetriever

    # 使用 LLM 基于原始问题生成多个相近问法，
    # 并通过 base_retriever 分别检索。
    retriever = MultiQueryRetriever.from_llm(
        retriever=base_retriever,
        llm=llm,
    )

    # 例如，LLM 可能会将“没发货能退钱吗”
    # 扩展成“未发货订单退款流程”“取消订单退款规则”等问法。
    return retriever.invoke("没发货能退钱吗？")


def demo_cross_encoder_reranker(base_retriever):
    """
    使用 Cross Encoder 对初步检索结果进行二次重排序。

    初步检索器负责快速召回候选文档；
    Cross Encoder 会同时分析“问题 + 文档内容”，
    从而得到更精确的相关性排序。
    """
    from langchain_classic.retrievers.contextual_compression import (
        ContextualCompressionRetriever,
    )
    from langchain_classic.retrievers.document_compressors import (
        CrossEncoderReranker,
    )
    from langchain_community.cross_encoders import HuggingFaceCrossEncoder

    # 加载用于文本对相关性评分的重排序模型。
    cross_encoder = HuggingFaceCrossEncoder(
        model_name="BAAI/bge-reranker-v2-m3"
    )

    # 将 Cross Encoder 包装成 LangChain 重排序器。
    reranker = CrossEncoderReranker(
        model=cross_encoder,

        # 重排序后只保留相关性最高的 3 个文档。
        top_n=3,
    )

    # ContextualCompressionRetriever 的流程：
    # 1. 先由 base_retriever 召回候选文档；
    # 2. 再由 reranker 对候选文档重新评分和筛选。
    compression_retriever = ContextualCompressionRetriever(
        base_compressor=reranker,
        base_retriever=base_retriever,
    )

    # 执行“召回 + 重排序”后的检索。
    return compression_retriever.invoke("订单未发货可以退款吗？")