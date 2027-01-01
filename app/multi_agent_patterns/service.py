# asdict 用于将 dataclass 实例递归转换为字典
from dataclasses import asdict

# 导入已经实现的六种协作模式执行器
from app.multi_agent_patterns.patterns import (
    BlackboardPatternRunner,
    DebatePatternRunner,
    HandoffPatternRunner,
    ParallelWorkersPatternRunner,
    PipelinePatternRunner,
    SupervisorPatternRunner,
)

# 导入协作模式推荐器
from app.multi_agent_patterns.recommender import MultiAgentPatternRecommender

# 导入协作模式枚举
from app.multi_agent_patterns.schemas import CollaborationPattern

# 提供了一个多智能体协作的服务入口。它把前面定义的模式推荐器和六个 Runner 组织在一起，供调用方获取推荐、运行指定模式，或对比所有已实现的模式
# 服务提供三个方法。
# | 方法 | 作用 |
# |---|---|
# | `recommend(user_goal)` | 根据目标推荐一种模式，并返回推荐原因和提示 |
# | `run_pattern(pattern, user_goal)` | 运行指定模式，并返回执行结果 |
# | `compare_all(user_goal)` | 依次运行六种模式，返回以模式名称为键的结果字典 |

class MultiAgentPatternsService:
    """多智能体协作服务，提供模式推荐、执行和对比功能。"""

    def __init__(self):
        # 创建推荐器，供 recommend() 方法使用
        self.recommender = MultiAgentPatternRecommender()

        # 建立“协作模式枚举 -> Runner 实例”的映射
        # 后续根据用户指定的模式查找对应执行器
        self.runners = {
            CollaborationPattern.SUPERVISOR: SupervisorPatternRunner(),
            CollaborationPattern.PIPELINE: PipelinePatternRunner(),
            CollaborationPattern.PARALLEL: ParallelWorkersPatternRunner(),
            CollaborationPattern.BLACKBOARD: BlackboardPatternRunner(),
            CollaborationPattern.DEBATE: DebatePatternRunner(),
            CollaborationPattern.HANDOFF: HandoffPatternRunner(),
        }

    def recommend(
        self,
        user_goal: str,  # 用户的任务目标
    ) -> dict:
        """根据用户目标推荐协作模式，并以字典形式返回结果。"""

        # 推荐器返回 PatternRecommendation 数据类实例
        # asdict() 将其转换为字典
        return asdict(
            self.recommender.recommend(user_goal)
        )

    def run_pattern(
        self,
        pattern: str,   # 协作模式字符串，例如 "pipeline"
        user_goal: str,  # 用户的任务目标
    ) -> dict:
        """执行指定的协作模式，并以字典形式返回结果。"""

        # 将字符串转换为 CollaborationPattern 枚举成员
        # 如果字符串不属于该枚举，会在这里抛出 ValueError
        pattern_enum = CollaborationPattern(pattern)

        # 根据枚举成员查找对应的执行器
        runner = self.runners.get(pattern_enum)

        # 如果枚举中有该模式，但服务中没有注册执行器，则报错
        if not runner:
            raise ValueError(
                f"教学版暂未实现该模式：{pattern}"
            )

        # 使用指定执行器完成任务
        result = runner.run(user_goal)

        # 将 PatternRunResult 数据类实例转换为字典
        return asdict(result)

    def compare_all(
        self,
        user_goal: str,
    ) -> dict:
        """依次运行六种已注册的示例模式，返回各自的结果。"""

        # 保存不同模式的执行结果
        results = {}

        # 按列表顺序逐个执行六种模式
        for pattern in [
            CollaborationPattern.SUPERVISOR,
            CollaborationPattern.PIPELINE,
            CollaborationPattern.PARALLEL,
            CollaborationPattern.BLACKBOARD,
            CollaborationPattern.DEBATE,
            CollaborationPattern.HANDOFF,
        ]:
            # 使用模式字符串作为结果字典的键
            results[pattern.value] = self.run_pattern(
                pattern=pattern.value,
                user_goal=user_goal,
            )

        return results


# 模块加载时创建一个服务实例，其他模块可以直接导入使用
multi_agent_patterns_service = MultiAgentPatternsService()