import pytest
from httpie.context import Environment

from .utils import MockEnvironment, http
from httpie.compat import is_windows


@pytest.mark.skipif(not is_windows, reason='windows-only')
class TestWindowsOnly:

    @pytest.mark.skipif(True,
                        reason='this test for some reason kills the process')
    def test_windows_colorized_output(self, httpbin):
        # Spits out the colorized output.
        http(httpbin + '/get', env=Environment())


class TestFakeWindows:
    def test_output_file_pretty_not_allowed_on_windows(self, tmp_path, httpbin):
        env = MockEnvironment(is_windows=True)
        output_file = tmp_path / 'test_output_file_pretty_not_allowed_on_windows'
        r = http('--output', str(output_file),
                 '--pretty=all', 'GET', httpbin + '/get',
                 env=env, tolerate_error_exit_status=True)
        assert 'Only terminal output can be colorized on Windows' in r.stderr

    @pytest.mark.parametrize('stdout_isatty, expected_writer', [
        (False, 'write_stream'),
        (True, 'write_stream_with_colors_win'),
    ])
    def test_colors_on_windows_pipe_keeps_ansi_codes(
        self, httpbin, monkeypatch, stdout_isatty, expected_writer
    ):
        # Piped output must bypass colorama, which strips the ANSI codes
        # a pager like `less -r` needs (issue #799).
        calls = []
        for name in ('write_stream', 'write_stream_with_colors_win'):
            monkeypatch.setattr(
                f'httpie.output.writer.{name}',
                lambda *args, _name=name, **kwargs: calls.append(_name),
            )
        env = MockEnvironment(is_windows=True, stdout_isatty=stdout_isatty)
        http('--pretty=all', httpbin + '/get', env=env)
        assert calls
        assert set(calls) == {expected_writer}
