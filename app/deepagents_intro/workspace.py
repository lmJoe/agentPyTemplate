from pathlib import Path
# Path 用于以跨平台方式处理文件和目录路径

# 实现 Workspace
# Workspace 是 DeepAgents 很重要的概念。
# 复杂任务中间结果不能都放 messages。
# 比如做一份调研报告，至少会产生：

# research_notes.md
# outline.md
# draft.md
# final_report.md

# 文件系统可以把中间结果沉淀下来，减少上下文压力。

class SimpleWorkspace:
    """
    简单的文件工作区管理器。

    主要功能：
    1. 自动创建工作目录。
    2. 写入、读取和追加文本文件。
    3. 递归列出工作区中的所有文件。
    """

    def __init__(
        self,
        root_dir: str = "data/deep_agent_workspace",
    ):
        # 将字符串路径转换为 Path 对象
        self.root_dir = Path(root_dir)

        # 创建工作目录：
        # parents=True 表示父目录不存在时一并创建；
        # exist_ok=True 表示目录已存在时不报错。
        self.root_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

    def write_file(
        self,
        file_name: str,
        content: str,
    ) -> str:
        """
        向工作区写入文件。

        如果文件已存在，会直接覆盖原有内容。
        返回最终写入的完整文件路径。
        """

        # 拼接工作区根目录和文件名
        path = self.root_dir / file_name

        # 支持写入子目录中的文件，例如 reports/result.md
        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        # 使用 UTF-8 编码写入文本
        path.write_text(
            content,
            encoding="utf-8",
        )

        return str(path)

    def read_file(
        self,
        file_name: str,
    ) -> str:
        """
        读取工作区中的文本文件内容。

        文件不存在时抛出 FileNotFoundError。
        """

        path = self.root_dir / file_name

        # 先检查文件是否存在，便于返回清晰错误信息
        if not path.exists():
            raise FileNotFoundError(
                f"文件不存在：{path}"
            )

        # 使用 UTF-8 编码读取并返回完整文本内容
        return path.read_text(
            encoding="utf-8",
        )

    def list_files(self) -> list[str]:
        """
        递归列出工作区中的全部文件。

        返回相对于工作区根目录的路径，例如：
        ["notes.txt", "reports/result.md"]
        """

        return [
            str(path.relative_to(self.root_dir))
            for path in self.root_dir.rglob("*")
            # rglob("*") 会递归查找根目录下的所有路径
            if path.is_file()
        ]

    def append_file(
        self,
        file_name: str,
        content: str,
    ) -> str:
        """
        在文件末尾追加内容。

        文件不存在时，会自动创建新文件。
        返回最终文件路径。
        """

        old_content = ""
        path = self.root_dir / file_name

        # 如果文件已存在，先读取已有内容
        if path.exists():
            old_content = path.read_text(
                encoding="utf-8",
            )

        # 将旧内容和新增内容拼接
        new_content = old_content + content

        # 复用 write_file() 写回文件
        return self.write_file(
            file_name=file_name,
            content=new_content,
        )