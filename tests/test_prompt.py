"""tests/test_prompt.py"""
import pytest
from symphony.prompt import render_prompt, PromptError
from symphony.tracker import Issue


@pytest.fixture
def issue():
    return Issue(
        number=42,
        title="Fix login redirect",
        state="open",
        body="The login page redirects to 404",
        url="https://github.com/owner/repo/issues/42",
        labels=["bug", "urgent"],
    )


def test_render_basic(issue):
    template = "Fix issue #{{ issue.number }}: {{ issue.title }}\n\n{{ issue.body }}"
    result = render_prompt(template, issue, attempt=None)
    assert "Fix issue #42" in result
    assert "Fix login redirect" in result
    assert "redirects to 404" in result


def test_render_with_attempt(issue):
    template = "{% if attempt %}Retry #{{ attempt }}{% endif %} {{ issue.title }}"
    result = render_prompt(template, issue, attempt=3)
    assert "Retry #3" in result


def test_render_no_attempt(issue):
    template = "{% if attempt %}Retry{% else %}First run{% endif %}"
    result = render_prompt(template, issue, attempt=None)
    assert "First run" in result


def test_render_labels(issue):
    template = "{% if 'bug' in issue.labels %}This is a bug{% endif %}"
    result = render_prompt(template, issue)
    assert "This is a bug" in result


def test_render_unknown_variable(issue):
    template = "{{ unknown_var }}"
    with pytest.raises(PromptError, match="template_render_error"):
        render_prompt(template, issue)


def test_render_empty_template(issue):
    result = render_prompt("", issue)
    assert result == ""
