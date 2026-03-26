"""tests/test_orchestrator.py"""
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from symphony.orchestrator import Orchestrator
from symphony.config import WorkflowConfig
from symphony.tracker import Issue
from symphony.state import OrchestratorState, IssueState


@pytest.fixture
def config():
    return WorkflowConfig(
        max_concurrent=2,
        max_turns=3,
        prompt_template="Fix #{{ issue.number }}: {{ issue.title }}",
    )


@pytest.fixture
def orchestrator(config, tmp_path):
    return Orchestrator(
        config=config,
        project_root=str(tmp_path),
        state_path=str(tmp_path / ".symphony" / "state.json"),
    )


def _make_issue(number=42, title="Fix bug", state="open"):
    return Issue(
        number=number, title=title, state=state,
        body="Fix it", url="", labels=["agent"],
    )


@pytest.mark.asyncio
async def test_should_dispatch_eligible(orchestrator):
    issue = _make_issue(42)
    assert orchestrator._should_dispatch(issue) is True


@pytest.mark.asyncio
async def test_should_not_dispatch_claimed(orchestrator):
    issue = _make_issue(42)
    orchestrator.state.claim(42)
    assert orchestrator._should_dispatch(issue) is False


@pytest.mark.asyncio
async def test_should_not_dispatch_no_slots(orchestrator):
    orchestrator.state.max_concurrent = 0
    issue = _make_issue(42)
    assert orchestrator._should_dispatch(issue) is False


@pytest.mark.asyncio
async def test_dispatch_creates_worker(orchestrator):
    issue = _make_issue(42)
    with patch.object(orchestrator, "_run_worker", new_callable=AsyncMock):
        await orchestrator._dispatch(issue)
        assert orchestrator.state.is_claimed(42)
        assert 42 in orchestrator.state.running


@pytest.mark.asyncio
async def test_reconcile_terminal_issue(orchestrator):
    orchestrator.state.add_running(42, IssueState(
        issue_number=42, identifier="42", title="Fix",
        state="open", turn=1, max_turns=3,
    ))
    with patch.object(orchestrator.tracker, "fetch_issue_states", new_callable=AsyncMock, return_value={42: "closed"}):
        with patch.object(orchestrator.workspace, "cleanup_worktree", new_callable=AsyncMock):
            await orchestrator._reconcile()
            assert 42 not in orchestrator.state.running
