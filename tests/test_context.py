import pytest

from httpie.context import LogLevel
from .utils import MockEnvironment


@pytest.mark.parametrize('stdout_isatty', [True, False], ids=['tty', 'redirected'])
def test_quiet_hides_a_warning(stdout_isatty):
    """`--quiet` sets stderr to the devnull stream, which a redirected stdout must not bypass."""
    env = MockEnvironment(stdout_isatty=stdout_isatty)
    env.quiet = 2
    env.stderr = env.devnull

    env.log_error('something the user asked not to see', level=LogLevel.WARNING)

    env._orig_stderr.seek(0)
    assert env._orig_stderr.read() == ''


def test_a_warning_prints_without_quiet():
    env = MockEnvironment()

    env.log_error('something worth saying', level=LogLevel.WARNING)

    env._orig_stderr.seek(0)
    assert 'something worth saying' in env._orig_stderr.read()
