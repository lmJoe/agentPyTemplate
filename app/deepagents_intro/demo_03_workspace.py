# 从 workspace 模块导入简单文件工作区类
from app.deepagents_intro.workspace import SimpleWorkspace


# 代码演示了 SimpleWorkspace 的基本文件管理功能：
# - SimpleWorkspace(...)：创建或使用指定目录作为工作区。
# - write_file(...)：写入文件内容；通常会覆盖同名旧文件。
# - append_file(...)：在已有文件末尾追加新内容。
# - list_files()：列出工作区中的文件。
# - read_file(...)：读取指定文件的完整内容。


def main():
    # 创建一个工作区对象。
    # 该目录用于保存 Agent 执行过程中产生的中间文件和结果文件。
    workspace = SimpleWorkspace(
        "data/deep_agent_workspace_demo"
    )

    # 写入 research_notes.md 文件。
    # 如果文件不存在，通常会自动创建；
    # 如果文件已存在，原有内容通常会被覆盖。
    workspace.write_file(
        "research_notes.md",
        "# 研究笔记\n\n这里保存调研过程中的资料。",
    )

    # 继续向同一个文件追加内容，而不覆盖已有内容。
    workspace.append_file(
        "research_notes.md",
        "\n\n## 新增资料\n\nAI Agent 平台通常包含 RAG、工具调用、工作流编排和评估能力。",
    )

    # 列出当前工作区内的所有文件
    print("files:", workspace.list_files())

    # 输出分隔线，便于查看结果
    print("=" * 80)

    # 读取并打印 research_notes.md 的完整内容
    print(workspace.read_file("research_notes.md"))


# 仅在直接运行当前文件时执行 main()。
# 若该文件被其他 Python 模块导入，则不会自动运行。
if __name__ == "__main__":
    main()