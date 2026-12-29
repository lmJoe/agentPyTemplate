from app.multi_agent_intro.service import multi_agent_intro_service

# 单 Agent 的问题

def main():
    result = multi_agent_intro_service.explain_single_agent_problem()

    print("single_agent_flow:")
    for item in result["single_agent_flow"]:
        print("-", item)

    print("=" * 100)
    print("problems:")
    for item in result["problems"]:
        print("-", item)

    print("=" * 100)
    print("multi_agent_solution:")
    for item in result["multi_agent_solution"]:
        print("-", item)


if __name__ == "__main__":
    main()