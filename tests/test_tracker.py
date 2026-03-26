"""tests/test_tracker.py"""
import json
import pytest
from unittest.mock import patch, AsyncMock
from symphony.tracker import GitHubTracker, Issue, TrackerError


@pytest.fixture
def tracker():
    return GitHubTracker(
        labels=["agent"],
        exclude_labels=["blocked"],
        assignee=None,
    )


def _make_gh_issue(number=42, title="Fix bug", state="open", labels=None, body="Issue body"):
    return {
        "number": number,
        "title": title,
        "state": state.upper(),
        "labels": [{"name": l} for l in (labels or [])],
        "body": body,
        "url": f"https://github.com/owner/repo/issues/{number}",
        "createdAt": "2026-03-16T10:00:00Z",
        "updatedAt": "2026-03-16T12:00:00Z",
        "assignees": [],
    }


@pytest.mark.asyncio
async def test_fetch_candidates(tracker):
    gh_output = json.dumps([
        _make_gh_issue(42, "Fix bug", "open", ["agent"]),
        _make_gh_issue(43, "Add feature", "open", ["agent"]),
    ])
    with patch("symphony.tracker.run_gh", new_callable=AsyncMock, return_value=gh_output):
        issues = await tracker.fetch_candidates()
        assert len(issues) == 2
        assert issues[0].number == 42
        assert issues[0].title == "Fix bug"
        assert issues[0].state == "open"


@pytest.mark.asyncio
async def test_fetch_candidates_filters_excluded(tracker):
    gh_output = json.dumps([
        _make_gh_issue(42, "Fix bug", "open", ["agent"]),
        _make_gh_issue(43, "Blocked", "open", ["agent", "blocked"]),
    ])
    with patch("symphony.tracker.run_gh", new_callable=AsyncMock, return_value=gh_output):
        issues = await tracker.fetch_candidates()
        assert len(issues) == 1
        assert issues[0].number == 42


@pytest.mark.asyncio
async def test_fetch_issue_state(tracker):
    gh_output = json.dumps({"number": 42, "state": "CLOSED"})
    with patch("symphony.tracker.run_gh", new_callable=AsyncMock, return_value=gh_output):
        state = await tracker.fetch_issue_state(42)
        assert state == "closed"


@pytest.mark.asyncio
async def test_issue_normalization():
    raw = _make_gh_issue(42, "Fix bug", "OPEN", ["agent", "Bug"], body="Fix the login")
    issue = Issue.from_gh(raw)
    assert issue.number == 42
    assert issue.title == "Fix bug"
    assert issue.state == "open"
    assert issue.labels == ["agent", "bug"]
    assert issue.body == "Fix the login"


@pytest.mark.asyncio
async def test_parse_issue_skills():
    from symphony.tracker import parse_issue_skills
    body = """## Description
Fix the login page

## Skills
- playwright
- accessibility-checker

## Acceptance Criteria
- Login works
"""
    skills = parse_issue_skills(body)
    assert skills == ["playwright", "accessibility-checker"]


@pytest.mark.asyncio
async def test_parse_issue_skills_no_section():
    from symphony.tracker import parse_issue_skills
    assert parse_issue_skills("Just a plain issue body") == []


@pytest.mark.asyncio
async def test_check_pr_exists_by_branch(tracker):
    gh_output = json.dumps([
        {"number": 4, "title": "Fix stuff", "body": "", "headRefName": "baton/fix-stuff-42"},
    ])
    with patch("symphony.tracker.run_gh", new_callable=AsyncMock, return_value=gh_output):
        assert await tracker.check_pr_exists(42) is True


@pytest.mark.asyncio
async def test_check_pr_exists_by_reference(tracker):
    gh_output = json.dumps([
        {"number": 4, "title": "Fix #42", "body": "closes #42", "headRefName": "some-branch"},
    ])
    with patch("symphony.tracker.run_gh", new_callable=AsyncMock, return_value=gh_output):
        assert await tracker.check_pr_exists(42) is True


@pytest.mark.asyncio
async def test_check_pr_not_exists(tracker):
    gh_output = json.dumps([
        {"number": 4, "title": "Unrelated PR", "body": "", "headRefName": "feature/other"},
    ])
    with patch("symphony.tracker.run_gh", new_callable=AsyncMock, return_value=gh_output):
        assert await tracker.check_pr_exists(42) is False
