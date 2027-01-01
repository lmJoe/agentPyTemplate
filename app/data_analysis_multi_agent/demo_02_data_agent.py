from app.data_analysis_multi_agent.agents import DataAgent

# 单独演示 DataAgent：加载示例销售数据，然后打印执行状态、数据质量报告和第一条销售记录。


def main():
    """运行数据智能体的示例。"""

    # 创建数据智能体实例
    agent = DataAgent()

    # 未提供 CSV 文本，并启用示例数据
    result = agent.run(
        csv_text=None,
        use_sample_data=True,
    )

    # 打印执行状态和步骤摘要
    print("status:", result.status)
    print("summary:", result.summary)

    # output 中包含销售记录和数据质量报告
    output = result.output

    # 打印数据质量报告
    print("quality:", output["quality"])

    # 打印成功解析的第一条销售记录
    print("first_record:", output["records"][0])


# 只有直接运行此文件时才执行 main()；
# 被其他模块导入时不会自动执行。
if __name__ == "__main__":
    main()