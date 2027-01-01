# 从 app.deepagents_intro.ordinary_agent 模块导入 OrdinaryAgent 类
from app.deepagents_intro.ordinary_agent import OrdinaryAgent


def main():
    # 创建一个普通 Agent 实例
    agent = OrdinaryAgent()

    # 调用 Agent 的 run 方法，传入任务描述并获取执行结果
    result = agent.run(
        "帮我调研一下 AI Agent 平台竞品，并输出一份结构化报告。"
    )

    # 将 Agent 返回的报告输出到控制台
    print(result)


# 只有直接运行当前文件时才会执行 main()
# 如果该文件被其他 Python 文件 import，则不会自动执行 main()
if __name__ == "__main__":
    main()