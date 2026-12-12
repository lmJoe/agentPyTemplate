"""
Ragas RAG Evaluation 示例。

说明：
1. 展示生产环境中使用 Ragas 评估 RAG 系统的基本思路。
2. 文件导入时不会自动运行，只有调用函数后才会开始评测。
3. 需要安装 ragas、datasets，并配置对应的 LLM 和 Embedding 模型。
"""

# Ragas 适合做 RAG 指标化评估。
# 它提供了 Faithfulness、Response Relevancy、Context Precision、Context Recall 等指标。

# 四个指标的作用：
# - faithfulness：回答是否有检索上下文作为依据，可用于发现“幻觉”。
# - answer_relevancy：回答是否真正回应了用户的问题。
# - context_precision：检索到的上下文是否足够相关，避免塞入大量无关资料。
# - context_recall：检索上下文是否覆盖了标准答案中的关键信息。



def demo_ragas_metrics():
    """
    构造一个最小 RAG 评测数据集，并使用 Ragas 计算指标。

    返回：
    - Ragas 的评测结果，通常包含每项指标的聚合分数。
    """

    # Dataset 用于构建 Hugging Face 格式的数据集
    from datasets import Dataset

    # Ragas 的评测入口
    from ragas import evaluate

    # 导入需要计算的 RAG 指标
    from ragas.metrics import (
        answer_relevancy,
        context_precision,
        context_recall,
        faithfulness,
    )

    # 构造评测数据集。
    # Dataset.from_dict 中每个字段都应是列表，
    # 列表中同一索引位置的数据共同构成一条评测样本。
    dataset = Dataset.from_dict({
        # 用户提出的问题
        "question": [
            "订单未发货可以退款吗？"
        ],

        # RAG 系统生成的最终回答
        "answer": [
            "订单未发货时可以申请取消订单并退款。"
        ],

        # RAG 检索到并提供给模型的上下文。
        # 外层列表代表多条样本，内层列表代表该样本命中的多个知识片段。
        "contexts": [
            [
                "订单未发货时，用户可以申请取消订单并退款。"
            ]
        ],

        # 标准答案或人工参考答案，
        # 主要用于判断上下文和回答是否覆盖正确信息。
        "ground_truth": [
            "订单未发货时，可以申请取消订单并退款。"
        ],
    })

    # 调用 Ragas 对整个数据集进行评测
    result = evaluate(
        dataset,
        metrics=[
            # 回答是否能够被检索上下文支持，主要用于发现幻觉
            faithfulness,

            # 回答是否与用户问题相关
            answer_relevancy,

            # 检索上下文中有多少内容是有用、相关的
            context_precision,

            # 检索上下文是否覆盖了标准答案需要的信息
            context_recall,
        ],
    )

    return result