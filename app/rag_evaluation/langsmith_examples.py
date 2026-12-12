"""
LangSmith RAG Evaluation 示例。

说明：
1. 展示生产环境中接入 LangSmith 评测平台的基本思路。
2. 文件被导入时不会自动运行；只有主动调用函数才会执行评测。
3. 运行前通常需要配置 LANGSMITH_API_KEY 等 LangSmith 环境变量。
"""

# LangSmith 可以把评估集、实验结果、trace 和 evaluator 管起来。
# 官方 RAG Evaluation 教程也展示了如何用 LangSmith 对 RAG 应用做评估；LangSmith 的 evaluate 支持传入目标应用、数据集和 evaluators。


def demo_langsmith_evaluate():
    """
    运行一次 LangSmith RAG 评测实验，并返回评测结果。

    数据集名称、待测 RAG 应用和评测器都在此函数中定义，
    便于作为独立示例运行。
    """

    # 在函数内部导入，避免未安装 langsmith 时仅导入该模块就报错
    from langsmith import evaluate

    def rag_app(inputs: dict) -> dict:
        """
        被 LangSmith 调用的待评估 RAG 应用。

        inputs 通常来自 LangSmith 数据集中的输入字段，
        例如：{"question": "没发货可以退钱吗？"}。
        """
        question = inputs["question"]

        # 真实项目中，这里应调用实际 RAG 链路：
        # 检索 -> 构造上下文 -> 调用 LLM -> 返回答案与引用来源。
        return {
            "answer": f"这里返回问题 {question} 的 RAG 回答",
            "sources": [],
        }

    def answer_contains_expected(
        outputs: dict,
        reference_outputs: dict,
    ) -> bool:
        """
        自定义评测器：检查回答是否包含所有期望关键词。

        参数：
        - outputs：rag_app 实际返回的结果。
        - reference_outputs：数据集中保存的标准输出或参考答案。

        返回：
        - True：回答包含全部期望关键词；
        - False：至少缺少一个关键词。
        """
        # 从数据集参考输出中读取期望关键词
        expected_keywords = reference_outputs.get("expected_keywords", [])

        # 从 RAG 应用输出中读取最终回答
        answer = outputs.get("answer", "")

        # all(...) 表示所有关键词都必须出现在回答中
        return all(
            keyword in answer
            for keyword in expected_keywords
        )

    # 执行 LangSmith 评测实验
    results = evaluate(
        rag_app,  # 被测 RAG 应用
        data="enterprise-rag-golden-dataset",  # LangSmith 中的数据集名称
        evaluators=[answer_contains_expected],  # 自定义评测规则
        experiment_prefix="rag-eval-demo",  # 实验名称前缀
    )

    return results