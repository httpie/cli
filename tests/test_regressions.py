"""Miscellaneous regression tests"""
import pytest

from httpie.compat import is_windows
from .utils.matching import assert_output_matches, Expect
from .utils import HTTP_OK, MockEnvironment, http


def test_Host_header_overwrite(httpbin):
    """
    https://github.com/httpie/cli/issues/235

    """
    host = 'pie.dev'
    url = httpbin + '/get'
    r = http('--print=hH', url, f'host:{host}')
    assert HTTP_OK in r
    assert r.lower().count('host:') == 1
    assert f'host: {host}' in r


@pytest.mark.skipif(is_windows, reason='Unix-only')
def test_output_devnull(httpbin):
    """
    https://github.com/httpie/cli/issues/252

    """
    http('--output=/dev/null', httpbin + '/get')


def test_informational_response_is_followed_by_final_response(http_server):
    """
    https://github.com/httpie/cli/issues/752

    A 102 Processing response is interim. HTTPie must print it when response
    headers are requested, then print the final response instead of exiting.
    """
    r = http('--pretty=none', '--print=hb', http_server + '/informational')
    assert 'HTTP/1.1 102 Processing' in r
    assert 'X-Interim: yes' in r
    assert 'HTTP/1.1 200 OK' in r
    assert 'hello' in r
    assert r.index('102') < r.index('200')


def test_verbose_redirected_stdout_separator(httpbin):
    """

    <https://github.com/httpie/cli/issues/1006>
    """
    r = http(
        '-v',
        httpbin + '/post',
        'a=b',
        env=MockEnvironment(stdout_isatty=False),
    )
    assert '}HTTP/' not in r
    assert_output_matches(r, [
        Expect.REQUEST_HEADERS,
        Expect.BODY,
        Expect.SEPARATOR,
        Expect.RESPONSE_HEADERS,
        Expect.BODY,
    ])
