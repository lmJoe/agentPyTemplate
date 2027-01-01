from app.multi_agent_patterns.service import multi_agent_patterns_service

# Blackboard


def main():
    result = multi_agent_patterns_service.run_pattern(
        pattern="blackboard",
        user_goal="这是一个长任务，需要多个 Agent 把中间产物写入工作区。",
    )

    print(result["final_answer"])
    print("=" * 100)
    print("blackboard_items:")
    for item in result["blackboard_items"]:
        print(item["key"], item["author"])


if __name__ == "__main__":
    main()