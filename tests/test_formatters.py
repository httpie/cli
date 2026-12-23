import pytest

from httpie.output.formatters.headers import HeadersFormatter
from httpie.output.formatters.json import JSONFormatter
from httpie.output.formatters.xml import XMLFormatter


@pytest.mark.parametrize(
    'formatter_cls, format_options, expected_enabled',
    [
        (HeadersFormatter, {'headers': {'sort': True}}, True),
        (HeadersFormatter, {'headers': {'sort': False}}, False),
        (JSONFormatter, {'json': {'format': True}}, True),
        (JSONFormatter, {'json': {'format': False}}, False),
        (XMLFormatter, {'xml': {'format': True}}, True),
        (XMLFormatter, {'xml': {'format': False}}, False),
    ],
)
def test_formatter_enabled_from_format_options(
    formatter_cls, format_options, expected_enabled
):
    formatter = formatter_cls(format_options=format_options)
    assert formatter.enabled is expected_enabled


def test_headers_formatter_sort():
    formatter = HeadersFormatter(format_options={'headers': {'sort': True}})
    headers = 'HTTP/1.1 200 OK\r\nB: 2\r\nA: 1'
    assert formatter.format_headers(headers) == 'HTTP/1.1 200 OK\r\nA: 1\r\nB: 2'
