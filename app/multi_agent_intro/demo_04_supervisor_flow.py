from app.multi_agent_intro.supervisor import MultiAgentSupervisor
from app.multi_agent_intro.schemas import MultiAgentRunRequest

# Supervisor Flow

def main():
    supervisor = MultiAgentSupervisor()

    result = supervisor.run(
        MultiAgentRunRequest(
            user_goal="帮我解释 Multi-Agent 为什么出现，并生成一份结构化说明。",
            enable_review=False,
        )
    )

    print("final_answer:")
    print(result.final_answer)

    print("=" * 100)
    print("trace:")
    for item in result.trace:
        print("-", item)


if __name__ == "__main__":
    main()