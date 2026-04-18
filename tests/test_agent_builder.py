"""Tests for Monika Builder mode tools."""

from pathlib import Path

from monika.agent_builder import WorkspaceTools, _extract_actions_from_text


def test_workspace_tools_read_write_append(tmp_path: Path) -> None:
    tools = WorkspaceTools(tmp_path)

    wrote = tools.write_file("src/app.py", "print('hi')\n")
    assert "WROTE " in wrote and "app.py" in wrote

    read_back = tools.read_file("src/app.py")
    assert "print('hi')" in read_back

    appended = tools.append_file("src/app.py", "print('bye')\n")
    assert "APPENDED " in appended and "app.py" in appended
    assert "print('bye')" in tools.read_file("src/app.py")


def test_workspace_tools_prevent_path_escape(tmp_path: Path) -> None:
    tools = WorkspaceTools(tmp_path)
    assert "ERROR: path escapes workspace" in tools.read_file("..\\outside.txt")
    entries = tools.list_files("..")
    assert entries and "ERROR: path escapes workspace" in entries[0]


def test_workspace_tools_allow_leading_slash_as_workspace_relative(tmp_path: Path) -> None:
    tools = WorkspaceTools(tmp_path)
    wrote = tools.write_file("/nested/hello.txt", "ok")
    assert "hello.txt" in wrote
    assert tools.read_file("/nested/hello.txt") == "ok"


def test_workspace_tools_run_command(tmp_path: Path) -> None:
    tools = WorkspaceTools(tmp_path)
    result = tools.run_command('python -c "print(123)"', timeout_seconds=30)
    assert result["exit_code"] == 0
    assert "123" in result["stdout"]


def test_extract_actions_from_text_supports_single_and_batch() -> None:
    text = """
    Here are actions:
    {"name":"make_directory","parameters":{"path":"app"}}
    {"actions":[{"name":"write_file","parameters":{"path":"app/main.py","content":"print(1)"}}]}
    """
    actions = _extract_actions_from_text(text)
    assert len(actions) == 2
    assert actions[0]["name"] == "make_directory"
    assert actions[1]["name"] == "write_file"
