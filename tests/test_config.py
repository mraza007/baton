"""tests/test_config.py"""
import os
import pytest
from symphony.config import load_workflow, WorkflowConfig, ConfigError

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def test_load_valid_workflow():
    wf = load_workflow(os.path.join(FIXTURES, "sample_workflow.md"))
    assert wf.tracker_kind == "github"
    assert wf.tracker_labels == ["agent"]
    assert wf.tracker_exclude_labels == ["blocked"]
    assert wf.tracker_assignee == "@me"
    assert wf.poll_interval_ms == 15000
    assert wf.max_concurrent == 2
    assert wf.max_turns == 3
    assert wf.agent_command == "claude"
    assert wf.permission_mode == "acceptEdits"
    assert "issue.number" in wf.prompt_template
    assert len(wf.mcp_servers) == 1
    assert wf.mcp_servers[0]["name"] == "playwright"
    assert wf.hook_after_create.strip() == "npm install"
    assert wf.hook_timeout_ms == 30000


def test_load_missing_file():
    with pytest.raises(ConfigError, match="missing_workflow_file"):
        load_workflow("/nonexistent/WORKFLOW.md")


def test_load_no_front_matter():
    """File with no YAML front matter uses all defaults."""
    import tempfile
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write("Just a prompt template with {{ issue.title }}")
        f.flush()
        wf = load_workflow(f.name)
        assert wf.tracker_kind == "github"
        assert wf.max_concurrent == 3
        assert wf.prompt_template == "Just a prompt template with {{ issue.title }}"
    os.unlink(f.name)


def test_load_invalid_yaml():
    import tempfile
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write("---\n[not: valid: yaml\n---\nPrompt")
        f.flush()
        with pytest.raises(ConfigError, match="workflow_parse_error"):
            load_workflow(f.name)
    os.unlink(f.name)


def test_load_non_map_front_matter():
    import tempfile
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write("---\n- just\n- a\n- list\n---\nPrompt")
        f.flush()
        with pytest.raises(ConfigError, match="workflow_front_matter_not_a_map"):
            load_workflow(f.name)
    os.unlink(f.name)


def test_defaults_applied():
    import tempfile
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
        f.write("---\ntracker:\n  kind: github\n---\nPrompt")
        f.flush()
        wf = load_workflow(f.name)
        assert wf.poll_interval_ms == 30000
        assert wf.max_concurrent == 3
        assert wf.max_turns == 5
        assert wf.max_retry_backoff_ms == 300000
        assert wf.agent_command == "claude"
        assert wf.permission_mode == "acceptEdits"
        assert wf.hook_timeout_ms == 60000
        assert wf.tracker_labels == []
        assert wf.tracker_exclude_labels == []
        assert wf.tracker_assignee is None
        assert wf.mcp_servers == []
        assert wf.skills == []
    os.unlink(f.name)
