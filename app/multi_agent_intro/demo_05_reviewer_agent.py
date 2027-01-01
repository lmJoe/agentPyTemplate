# 将 dataclass 对象转换为字典，方便查看审核结果
from dataclasses import asdict

# 导入审核智能体
from app.multi_agent_intro.agents import ReviewerAgent


def main():
    """创建报告草稿，交给审核智能体检查并输出结果。"""

    # 使用三引号定义多行字符串，模拟一份待审核的报告。
    draft = """
# 报告草稿

Multi-Agent 的价值在于分工。
单 Agent 在复杂任务中容易遇到上下文污染和工具选择问题。
Trace 可以帮助系统排查执行过程。
"""

    # 创建审核智能体实例。
    reviewer = ReviewerAgent()

    # 调用 review() 审核草稿。
    # 返回值是 schemas.py 中定义的 ReviewResult 对象。
    review = reviewer.review(draft)

    # 将 ReviewResult 转换为字典并打印。
    print(asdict(review))


# 直接运行本文件时执行 main()。
# 如果文件被其他模块导入，则不会自动执行 main()。
if __name__ == "__main__":
    main()