"""
这个文件演示如何使用预构建的 Supervisor 创建多 Agent 工作流。

使用前需要：
1. 安装 langgraph-supervisor。
2. 配置并传入真实的模型。
3. 学习时建议先掌握手写 StateGraph，再使用预构建方式。
"""

# create_agent 用于创建可执行任务的 Agent。
from langchain.agents import create_agent

# create_supervisor 用于创建负责协调多个 Agent 的 Supervisor。
from langgraph_supervisor import create_supervisor


def build_prebuilt_supervisor(model):
    """创建并编译一个负责协调订单和退款 Agent 的 Supervisor。"""

    # 创建订单 Agent，职责限定为订单相关问题。
    # tools=[] 表示当前没有为它配置可调用工具。
    order_agent = create_agent(
        model=model,
        tools=[],
        system_prompt=(
            "你是 OrderAgent，只负责订单相关问题。"
            "不要处理退款政策，不要处理数据分析。"
        ),
    )

    # 创建退款 Agent，职责限定为退款规则和建议。
    refund_agent = create_agent(
        model=model,
        tools=[],
        system_prompt=(
            "你是 RefundAgent，只负责退款规则和退款建议。"
            "不要处理订单查询，不要处理数据分析。"
        ),
    )

    # 创建 Supervisor，并将两个 Agent 交给它协调。
    supervisor = create_supervisor(
        agents=[
            order_agent,
            refund_agent,
        ],
        model=model,
        prompt=(
            "你是 Supervisor。"
            "根据用户问题，把任务交给最合适的 Agent。"
            "如果是订单状态，交给 OrderAgent。"
            "如果是退款规则，交给 RefundAgent。"
        ),
    )

    # 编译后返回可调用的工作流应用。
    return supervisor.compile()


def main():
    """打印示例说明；此函数本身不会创建或运行模型。"""
    print("这是预构建 supervisor 风格示例，需要真实 model 才能运行。")
    print("课程项目中建议先使用手写 StateGraph 掌握原理。")


# 直接运行本文件时打印说明；作为模块导入时不自动执行。
if __name__ == "__main__":
    main()