from app.enterprise_kb.service import enterprise_kb_service
# 导入企业知识库服务实例


def main():
    """
    运行 RAG 评测，并打印评测报告中的主要指标。
    """

    # 调用知识库服务中的评测方法。
    # 该方法内部会执行 rag_evaluation_service.run_full_report()，
    # 并返回一个包含各类指标的字典。
    report = enterprise_kb_service.run_evaluation()

    # 输出评测报告的名称和测试样本总数
    print("name:", report["name"])
    print("total_cases:", report["total_cases"])

    # 输出分隔线
    print("=" * 80)

    # 输出检索阶段指标，例如 Recall、Precision、MRR、命中率等
    print("retrieval_metrics:")
    for key, value in report["retrieval_metrics"].items():
        # 保留四位小数，便于阅读
        print(key, "=", round(value, 4))

    # 输出分隔线
    print("=" * 80)

    # 输出生成阶段指标，例如答案正确率、引用准确率、兜底率等
    print("generation_metrics:")
    for key, value in report["generation_metrics"].items():
        print(key, "=", round(value, 4))


# 仅在直接运行当前脚本时执行评测
if __name__ == "__main__":
    main()