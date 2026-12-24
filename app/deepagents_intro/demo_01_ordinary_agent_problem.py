# 从项目的 app.deepagents_intro.ordinary_agent 模块中
# 导入 OrdinaryAgent 类，用于创建 Agent 实例
from app.deepagents_intro.ordinary_agent import OrdinaryAgent


def main():
    """程序的主函数：创建 Agent、执行任务并输出结果。"""

    # 创建一个 OrdinaryAgent 实例
    # 模型、工具等配置是否在此初始化，取决于该类的具体实现
    agent = OrdinaryAgent()

    # 调用 Agent 的 run 方法，提交自然语言任务
    # 将方法返回的结果保存到 result 变量中
    result = agent.run(
        "帮我调研一下 AI Agent 平台竞品，并输出一份结构化报告。"
    )

    # 将返回结果打印到控制台
    print(result)


# 当这个 Python 文件被直接运行时，执行 main()
# 当它被其他模块 import 时，不自动执行 main()
if __name__ == "__main__":
    main()