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

    @pytest.mark.parametrize('pretty', ['none', 'format'])
    def test_output_file_non_colour_pretty_allowed_on_windows(
            self, tmp_path, httpbin, pretty):
        env = MockEnvironment(is_windows=True)
        output_file = tmp_path / f'test_output_file_{pretty}_allowed_on_windows'
        r = http('--output', str(output_file),
                 f'--pretty={pretty}', 'GET', httpbin + '/get',
                 env=env)
        assert r.exit_status == 0
        assert 'Only terminal output can be colorized on Windows' not in r.stderr
        assert output_file.exists()
