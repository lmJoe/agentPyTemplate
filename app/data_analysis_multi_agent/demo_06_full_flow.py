from app.data_analysis_multi_agent.service import (
    data_analysis_multi_agent_service,
)

# 演示如何通过服务层运行一次完整的多智能体数据分析，并依次打印指标、业务洞察、图表清单、审核结果、执行轨迹和分析报告。

def main():
    """使用示例数据运行完整的数据分析流程。"""

    # 通过服务层启动分析任务
    result = data_analysis_multi_agent_service.run(
        # 设置用户希望分析的问题
        user_goal=(
            "帮我分析最近 3 个月销售数据，找出收入下降原因，"
            "并给出下个月增长建议。"
        ),

        # 未传入 CSV 文本，使用内置示例数据
        use_sample_data=True,

        # 启用报告审核步骤
        enable_review=True,
    )

    # 打印指标汇总，例如总收入、订单数和转化率
    print("metrics:")
    print(result["metrics"])

    print("=" * 100)
    print("insights:")

    # 逐条打印业务洞察
    for insight in result["insights"]:
        print(insight)

    print("=" * 100)
    print("charts:")

    # 逐个打印图表标识和标题
    # 这里只展示图表清单，不渲染实际图表
    for chart in result["charts"]:
        print(chart["chart_id"], chart["title"])

    print("=" * 100)
    print("review:")

    # 打印审核结果，包括评分、是否通过、问题和建议
    print(result["review"])

    print("=" * 100)
    print("trace:")

    # 按顺序打印总控器记录的执行轨迹
    for item in result["trace"]:
        print("-", item)

    print("=" * 100)
    print("report:")

    # 打印最终生成的 Markdown 分析报告
    print(result["report_markdown"])


# 直接运行此文件时执行 main()；
# 被其他模块导入时不会自动执行。
if __name__ == "__main__":
    main()