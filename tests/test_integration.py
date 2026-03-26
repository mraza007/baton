"""tests/test_integration.py — End-to-end smoke test with mocked externals."""
import json
import os
import pytest
from unittest.mock import patch, AsyncMock
from symphony.config import load_workflow
from symphony.orchestrator import Orchestrator
from symphony.tracker import Issue


@pytest.fixture
def sample_workflow(tmp_path):
    wf = tmp_path / "WORKFLOW.md"
    wf.write_text("""---
tracker:
  kind: github
  labels:
    - agent

polling:
  interval_ms: 1000

agent:
  max_concurrent: 2
  max_turns: 2
  command: echo
  permission_mode: acceptEdits
---

Fix issue #{{ issue.number }}: {{ issue.title }}

{{ issue.body }}
""")
    return str(wf)


@pytest.fixture
def mock_issue():
    return Issue(
        number=1, title="Test issue", state="open",
        body="Test body", url="", labels=["agent"],
    )


@pytest.mark.asyncio
async def test_single_tick(sample_workflow, mock_issue, tmp_path):
    config = load_workflow(sample_workflow)
    orch = Orchestrator(
        config=config,
        project_root=str(tmp_path),
        state_path=str(tmp_path / ".symphony" / "state.json"),
        workflow_path=sample_workflow,
    )

    with patch.object(orch.tracker, "fetch_candidates", new_callable=AsyncMock, return_value=[mock_issue]):
        with patch.object(orch, "_run_worker", new_callable=AsyncMock):
            await orch._tick()
            assert orch.state.is_claimed(1)
            assert 1 in orch.state.running
