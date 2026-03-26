"""tests/test_workspace.py"""
import os
import pytest
from unittest.mock import patch, AsyncMock
from symphony.workspace import WorkspaceManager, WorkspaceError, slugify


@pytest.fixture
def tmp_workspace(tmp_path):
    return WorkspaceManager(
        project_root=str(tmp_path / "project"),
        symphony_dir=str(tmp_path / "project" / ".symphony"),
    )


def test_slugify_basic():
    assert slugify("Fix login redirect") == "fix-login-redirect"


def test_slugify_special_chars():
    assert slugify("Add localStorage (persistence)!") == "add-localstorage-persistence"


def test_slugify_truncation():
    long = "a very long issue title that goes on and on and keeps going forever"
    result = slugify(long, max_len=30)
    assert len(result) <= 30
    assert not result.endswith("-")


def test_branch_name(tmp_workspace):
    assert tmp_workspace.branch_name(42, "Fix login redirect") == "baton/fix-login-redirect-42"


def test_branch_name_empty_title(tmp_workspace):
    assert tmp_workspace.branch_name(42, "") == "baton/issue-42"


@pytest.mark.asyncio
async def test_worktree_path(tmp_workspace):
    path = tmp_workspace.worktree_path(42)
    assert path.endswith(".symphony/worktrees/42")


@pytest.mark.asyncio
async def test_worktree_path_sanitized(tmp_workspace):
    path = tmp_workspace.worktree_path(42)
    dirname = os.path.basename(path)
    assert all(c.isalnum() or c in "._-" for c in dirname)


@pytest.mark.asyncio
async def test_create_worktree_new(tmp_workspace):
    with patch("symphony.workspace.run_cmd", new_callable=AsyncMock, return_value=""):
        result = await tmp_workspace.ensure_worktree(42, title="Fix bug")
        assert result.path.endswith("42")
        assert result.created_now is True


@pytest.mark.asyncio
async def test_reuse_existing_worktree(tmp_workspace):
    wt_path = tmp_workspace.worktree_path(42)
    os.makedirs(wt_path, exist_ok=True)
    result = await tmp_workspace.ensure_worktree(42)
    assert result.created_now is False


@pytest.mark.asyncio
async def test_cleanup_worktree(tmp_workspace):
    wt_path = tmp_workspace.worktree_path(42)
    os.makedirs(wt_path, exist_ok=True)
    with patch("symphony.workspace.run_cmd", new_callable=AsyncMock, return_value=""):
        await tmp_workspace.cleanup_worktree(42)
        assert not os.path.exists(wt_path)


@pytest.mark.asyncio
async def test_worktree_path_inside_root(tmp_workspace):
    path = tmp_workspace.worktree_path(42)
    assert path.startswith(tmp_workspace.symphony_dir)
