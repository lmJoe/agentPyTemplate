from dataclasses import dataclass, field
from enum import Enum
from typing import Any

# 整体关系可以理解为：
# 用户请求
#   → AgentTask（任务目标与待办列表）
#   → TodoItem（逐项执行）
#   → ToolResult / SubAgentResult（记录执行过程）
#   → DeepAgentRunResult（汇总最终结果）
# TodoItem 用来表示任务计划。
# AgentTask 表示用户给 Deep Agent 的复杂任务。
# ToolResult 表示工具调用结果。
# SubAgentResult 表示子 Agent 返回结果。
# DeepAgentRunResult 表示最终运行结果。

class TodoStatus(str, Enum):
    """待办事项的执行状态。"""

    TODO = "todo"      # 尚未开始
    DOING = "doing"    # 正在执行
    DONE = "done"      # 已完成
    FAILED = "failed"  # 执行失败


@dataclass
class TodoItem:
    """智能体任务中的单个待办事项。"""

    todo_id: str                       # 待办事项唯一 ID
    title: str                         # 待办事项描述
    status: TodoStatus = TodoStatus.TODO
    # 默认状态为“未开始”

    result: str | None = None
    # 执行完成后保存结果；尚未完成时为 None


@dataclass
class AgentTask:
    """一个由智能体执行的完整任务。"""

    task_id: str                        # 任务唯一 ID
    goal: str                           # 总体目标
    user_request: str                   # 用户原始请求

    todos: list[TodoItem] = field(default_factory=list)
    # 任务拆分出的待办列表；default_factory 确保每个实例拥有独立列表

    workspace_dir: str = "data/deep_agent_workspace"
    # 智能体执行任务时使用的工作目录

    metadata: dict[str, Any] = field(default_factory=dict)
    # 扩展信息，例如创建时间、优先级、模型配置、执行参数等


@dataclass
class ToolResult:
    """记录一次工具调用的结果。"""

    tool_name: str                      # 调用的工具名称
    input: str                          # 传给工具的输入内容
    output: str                         # 工具返回的输出内容
    success: bool = True                # 工具调用是否成功


@dataclass
class SubAgentResult:
    """记录一个子智能体执行子任务后的结果。"""

    agent_name: str                     # 子智能体名称
    task: str                           # 分配给子智能体的任务
    result: str                         # 子智能体返回的结果
    success: bool = True                # 子任务是否成功


@dataclass
class DeepAgentRunResult:
    """记录一次完整 Deep Agent 任务运行后的最终结果。"""

    task_id: str                        # 对应的主任务 ID
    goal: str                           # 任务目标

    todos: list[TodoItem]
    # 所有待办事项及其最终状态

    workspace_files: list[str]
    # 执行期间创建、读取或修改过的工作区文件

    final_answer: str
    # 最终返回给用户的回答

    trace: list[str] = field(default_factory=list)
    # 执行轨迹，例如任务拆分、工具调用、重试和子代理协作记录