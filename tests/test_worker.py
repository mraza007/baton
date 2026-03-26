"""tests/test_worker.py"""
import json
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from symphony.worker import Worker, WorkerResult, WorkerError
from symphony.config import WorkflowConfig
from symphony.tracker import Issue


@pytest.fixture
def config():
    return WorkflowConfig(
        agent_command="claude",
        permission_mode="acceptEdits",
        mcp_servers=[],
        skills=[],
    )


@pytest.fixture
def issue():
    return Issue(
        number=42,
        title="Fix bug",
        state="open",
        body="Fix the login",
        url="https://github.com/owner/repo/issues/42",
        labels=["bug"],
    )


def test_build_claude_args(config, issue):
    worker = Worker(config)
    args = worker._build_claude_args(
        prompt="Fix the bug",
        cwd="/path/to/worktree",
        issue_skills=[],
    )
    assert args[0] == "claude"
    assert "-p" in args
    assert "--output-format" in args
    assert "json" in args


def test_build_claude_args_with_mcp(config, issue):
    config.mcp_servers = [{"name": "playwright", "command": "npx @playwright/mcp@latest"}]
    worker = Worker(config)
    args = worker._build_claude_args(
        prompt="Fix the bug",
        cwd="/path/to/worktree",
        issue_skills=[],
    )
    # MCP config is handled via temp file in run_turn, not in args building
    assert args[0] == "claude"


@pytest.mark.asyncio
async def test_run_turn_success(config, issue):
    worker = Worker(config)
    mock_result = json.dumps({
        "result": "I fixed the bug and created a PR",
        "is_error": False,
    })
    mock_proc = AsyncMock()
    mock_proc.communicate = AsyncMock(return_value=(mock_result.encode(), b""))
    mock_proc.returncode = 0

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
        result = await worker.run_turn(
            prompt="Fix the bug",
            cwd="/path/to/worktree",
            issue_skills=[],
            timeout_ms=60000,
        )
        assert result.success is True
        assert "fixed the bug" in result.output


@pytest.mark.asyncio
async def test_run_turn_failure(config, issue):
    worker = Worker(config)
    mock_proc = AsyncMock()
    mock_proc.communicate = AsyncMock(return_value=(b"", b"Error occurred"))
    mock_proc.returncode = 1

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
        result = await worker.run_turn(
            prompt="Fix the bug",
            cwd="/path/to/worktree",
            issue_skills=[],
            timeout_ms=60000,
        )
        assert result.success is False
