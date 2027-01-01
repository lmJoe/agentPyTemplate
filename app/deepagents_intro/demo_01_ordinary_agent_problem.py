<<<<<<< HEAD
# 从 app.deepagents_intro.ordinary_agent 模块导入 OrdinaryAgent 类
=======
# 从项目的 app.deepagents_intro.ordinary_agent 模块中
# 导入 OrdinaryAgent 类，用于创建 Agent 实例
>>>>>>> 15bf5eb205e9e0e5d17e7aa0023b9f35cc6f62bd
from app.deepagents_intro.ordinary_agent import OrdinaryAgent


def main():
<<<<<<< HEAD
    # 创建一个普通 Agent 实例
    agent = OrdinaryAgent()

    # 调用 Agent 的 run 方法，传入任务描述并获取执行结果
=======
    """程序的主函数：创建 Agent、执行任务并输出结果。"""

    # 创建一个 OrdinaryAgent 实例
    # 模型、工具等配置是否在此初始化，取决于该类的具体实现
    agent = OrdinaryAgent()

    # 调用 Agent 的 run 方法，提交自然语言任务
    # 将方法返回的结果保存到 result 变量中
>>>>>>> 15bf5eb205e9e0e5d17e7aa0023b9f35cc6f62bd
    result = agent.run(
        "帮我调研一下 AI Agent 平台竞品，并输出一份结构化报告。"
    )

<<<<<<< HEAD
    # 将 Agent 返回的报告输出到控制台
    print(result)


# 只有直接运行当前文件时才会执行 main()
# 如果该文件被其他 Python 文件 import，则不会自动执行 main()
=======
    # 将返回结果打印到控制台
    print(result)


# 当这个 Python 文件被直接运行时，执行 main()
# 当它被其他模块 import 时，不自动执行 main()
>>>>>>> 15bf5eb205e9e0e5d17e7aa0023b9f35cc6f62bd
if __name__ == "__main__":
    main()