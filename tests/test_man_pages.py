import subprocess
import sys

import pytest

from httpie.output.ui import man_pages


@pytest.fixture(autouse=True)
def man_pages_enabled(monkeypatch):
    # The environment running the tests may set HTTPIE_NO_MAN_PAGES.
    monkeypatch.setattr(man_pages, 'NO_MAN_PAGES', False)


@pytest.fixture
def man_calls(monkeypatch):
    """Record the commands is_available() runs instead of running them."""
    calls = []

    def fake_run(args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args=args, returncode=0)

    monkeypatch.setattr(man_pages.subprocess, 'run', fake_run)
    return calls


def test_is_available_does_not_look_for_man_on_windows(monkeypatch, man_calls):
    # `man` does not exist on Windows, so the check must not be attempted
    # there even if something called `man` happens to be on PATH.
    monkeypatch.setattr(sys, 'platform', 'win32')

    assert man_pages.is_available('http') is False
    assert man_calls == []


def test_is_available_looks_for_man_elsewhere(monkeypatch, man_calls):
    monkeypatch.setattr(sys, 'platform', 'linux')

    assert man_pages.is_available('http') is True
    assert man_calls == [['man', '1', 'http']]


def test_is_available_honors_no_man_pages(monkeypatch, man_calls):
    monkeypatch.setattr(man_pages, 'NO_MAN_PAGES', True)

    assert man_pages.is_available('http') is False
    assert man_calls == []
