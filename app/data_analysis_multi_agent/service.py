from dataclasses import asdict

# 导入示例 CSV 内容和确保示例文件存在的函数
from app.data_analysis_multi_agent.sample_data import (
    SALES_SAMPLE_CSV,
    ensure_sample_csv,
)

# 导入分析请求的数据结构
from app.data_analysis_multi_agent.schemas import (
    DataAnalysisRunRequest,
)

# 导入负责协调各智能体的总控器
from app.data_analysis_multi_agent.supervisor import (
    DataAnalysisSupervisor,
)


class DataAnalysisMultiAgentService:
    """数据分析服务：为外部调用提供统一入口。"""

    def __init__(self):
        # 创建总控器，由它协调数据、指标、洞察等智能体
        self.supervisor = DataAnalysisSupervisor()

    def get_sample_csv(self) -> dict:
        """确保示例 CSV 文件存在，并返回其路径和文本内容。"""

        # 调用示例数据模块中的函数，获取示例文件路径
        file_path = ensure_sample_csv()

        return {
            "file_path": file_path,
            "csv_text": SALES_SAMPLE_CSV,
        }

    def run(
        self,
        user_goal: str,
        csv_text: str | None = None,
        use_sample_data: bool = True,
        enable_review: bool = True,
    ) -> dict:
        """
        执行一次完整的数据分析。

        参数：
            user_goal：用户希望分析的问题。
            csv_text：可选的 CSV 数据文本。
            use_sample_data：未提供 CSV 时，是否使用示例数据。
            enable_review：是否启用报告审核。

        返回：
            包含指标、洞察、图表、报告和执行记录的字典。
        """

        # 将外部传入的参数封装为统一的请求对象，
        # 再交给总控器执行分析流程
        result = self.supervisor.run(
            DataAnalysisRunRequest(
                user_goal=user_goal,
                csv_text=csv_text,
                use_sample_data=use_sample_data,
                enable_review=enable_review,
            )
        )

        # 将结果 dataclass 及其中嵌套的 dataclass 转换为字典
        return asdict(result)


# 在模块加载时创建一个服务实例，供其他模块直接导入使用
data_analysis_multi_agent_service = DataAnalysisMultiAgentService()