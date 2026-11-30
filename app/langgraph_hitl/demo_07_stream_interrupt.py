# Command 用于向暂停中的 LangGraph 流程提交人工审核结果并恢复执行。
from langgraph.types import Command

# 创建退款人工审核流程，以及该流程所需的初始状态。
from app.langgraph_hitl.graph_factory import build_memory_hitl_graph
from app.langgraph_hitl.schemas import create_initial_state

# 第一次 stream 可以看到：
# 执行到哪个节点
# 哪里触发了 interrupt
# 待审批信息是什么

# 恢复后继续 stream，可以看到：
# human_review 收到决策
# execute_refund 执行
# generate_answer 生成回答

# 演示了如何用 app.stream() 观察并恢复一个因人工审核而暂停的 LangGraph 流程：
# 1. 第一次 app.stream(...) 开始处理订单退款请求。使用 stream_mode="updates" 时，每个节点产生的状态更新会作为一个 chunk 输出。高风险退款到达人工审核节点后，流程会暂停。
# 2. 第二次 app.stream(...) 传入 Command(resume=...)，提交审核人的批准决定。它使用同一个 thread_id 找回暂停的流程并继续执行，同时打印恢复过程中各节点的更新。

def main():
    # 构建使用内存检查点的退款图。
    app = build_memory_hitl_graph()

    # thread_id 用来标识这次流程。
    # 第一次运行暂停后，恢复时必须使用相同的 thread_id，
    # 这样图才能找到之前保存的状态。
    config = {
        "configurable": {
            "thread_id": "thread_lg35_stream_interrupt"
        }
    }

    print("第一次 stream，观察 interrupt:")
    print("=" * 80)

    # 以 updates 模式流式执行图，逐个输出发生状态更新的节点。
    # 10003 是示例中的高金额订单，流程预计会在人工审核节点 interrupt。
    for chunk in app.stream(
        create_initial_state("我的订单 10003 申请退款。"),
        config=config,
        stream_mode="updates",
    ):
        print(chunk)

    print("=" * 80)
    print("恢复执行:")
    print("=" * 80)

    # 提交人工批准决定，恢复之前暂停的流程。
    # stream 会继续输出恢复后各节点产生的更新。
    for chunk in app.stream(
        Command(resume={
            "type": "approve",
            "reviewer_id": "admin_001",
            "reason": "人工审核通过",
        }),
        config=config,
        stream_mode="updates",
    ):
        print(chunk)


# 只有直接运行该文件时才执行 main()。
if __name__ == "__main__":
    main()