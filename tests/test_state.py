"""tests/test_state.py"""
import json
import os
import pytest
from symphony.state import OrchestratorState, IssueState


def test_initial_state():
    state = OrchestratorState()
    assert len(state.running) == 0
    assert len(state.claimed) == 0
    assert len(state.retry_queue) == 0


def test_claim_issue():
    state = OrchestratorState()
    state.claim(42)
    assert 42 in state.claimed
    assert state.is_claimed(42)


def test_release_issue():
    state = OrchestratorState()
    state.claim(42)
    state.release(42)
    assert 42 not in state.claimed


def test_add_running():
    state = OrchestratorState()
    state.add_running(42, IssueState(
        issue_number=42,
        identifier="42",
        title="Fix bug",
        state="open",
        turn=1,
        max_turns=5,
    ))
    assert 42 in state.running
    assert state.running_count == 1


def test_available_slots():
    state = OrchestratorState(max_concurrent=2)
    assert state.available_slots == 2
    state.add_running(42, IssueState(
        issue_number=42, identifier="42", title="Fix", state="open", turn=1, max_turns=5,
    ))
    assert state.available_slots == 1


def test_persist_and_load(tmp_path):
    state = OrchestratorState()
    state.claim(42)
    state.add_running(42, IssueState(
        issue_number=42, identifier="42", title="Fix bug", state="open", turn=1, max_turns=5,
    ))
    path = str(tmp_path / "state.json")
    state.persist(path)
    assert os.path.exists(path)

    loaded = json.loads(open(path).read())
    assert loaded["running"][0]["issue_number"] == 42


def test_schedule_retry():
    state = OrchestratorState()
    state.claim(42)
    state.schedule_retry(42, attempt=1, error="test failure", delay_ms=1000)
    assert 42 in state.retry_queue
    assert state.retry_queue[42].attempt == 1
