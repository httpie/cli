import http.client

from httpie.cli.dicts import HTTPHeadersDict
from requests.adapters import HTTPAdapter


def _is_skippable_interim(status):
    if status == http.client.SWITCHING_PROTOCOLS:
        return False
    return http.client.CONTINUE <= status <= 199


def _status_from_line(line):
    if not line or len(line) > http.client._MAXLINE:
        return None
    text = line.decode('iso-8859-1')
    parts = text.split(None, 2)
    if len(parts) < 2 or not parts[0].startswith('HTTP/'):
        return None
    try:
        status = int(parts[1])
    except ValueError:
        return None
    if status < 100 or status > 999:
        return None
    return status, text.rstrip('\r\n')


def _read_header_lines(fp):
    headers = []
    max_headers = http.client._MAXHEADERS
    max_line = http.client._MAXLINE + 1
    while True:
        line = fp.readline(max_line)
        if len(line) > http.client._MAXLINE:
            raise http.client.LineTooLong('header line')
        if line in (b'\r\n', b'\n', b''):
            break
        headers.append(line)
        if len(headers) > max_headers:
            raise http.client.HTTPException(
                f'got more than {max_headers} headers'
            )
    return headers


def _format_interim(status_line, header_lines):
    lines = [status_line]
    for raw in header_lines:
        lines.append(raw.decode('iso-8859-1').rstrip('\r\n'))
    return '\r\n'.join(lines)


class _PushbackReader:
    def __init__(self, fp, pending):
        self._fp = fp
        self.pending = pending

    def readline(self, limit=-1):
        if not self.pending:
            if limit is None or limit < 0:
                return self._fp.readline()
            return self._fp.readline(limit)
        if b'\n' in self.pending:
            line, self.pending = self.pending.split(b'\n', 1)
            line += b'\n'
        else:
            line = self.pending
            self.pending = b''
            if limit is None or limit < 0:
                line += self._fp.readline()
            elif len(line) < limit:
                line += self._fp.readline(limit - len(line))
        if limit is not None and limit >= 0 and len(line) > limit:
            self.pending = line[limit:] + self.pending
            line = line[:limit]
        return line

    def read(self, size=-1):
        if size is None or size < 0:
            data = self.pending + self._fp.read()
            self.pending = b''
            return data
        if len(self.pending) >= size:
            data = self.pending[:size]
            self.pending = self.pending[size:]
            return data
        data = self.pending
        self.pending = b''
        return data + self._fp.read(size - len(data))

    def __getattr__(self, name):
        return getattr(self._fp, name)


def _consume_interim_responses(response):
    fp = response.fp
    if fp is None:
        return
    limit = getattr(http.client, '_MAXINTERIMRESPONSES', 100)
    captured = []
    pending = b''
    for _ in range(limit):
        line = fp.readline(http.client._MAXLINE + 1)
        if len(line) > http.client._MAXLINE:
            pending = line
            break
        parsed = _status_from_line(line)
        if parsed is None or not _is_skippable_interim(parsed[0]):
            pending = line
            break
        status, status_line = parsed
        header_lines = _read_header_lines(fp)
        if status != http.client.CONTINUE:
            captured.append(_format_interim(status_line, header_lines))
    else:
        raise http.client.HTTPException(
            f'got more than {limit} interim responses'
        )
    if pending:
        response.fp = _PushbackReader(fp, pending)
    response._httpie_interim_responses = captured


def install_interim_response_reader():
    original_begin = http.client.HTTPResponse.begin
    if getattr(original_begin, '_httpie_interim', False):
        return

    def begin(self, *args, **kwargs):
        if self.headers is not None:
            return original_begin(self, *args, **kwargs)
        original_fp = self.fp
        _consume_interim_responses(self)
        try:
            return original_begin(self, *args, **kwargs)
        finally:
            wrapper = self.fp
            if wrapper is not original_fp and not wrapper.pending:
                self.fp = original_fp

    begin._httpie_interim = True
    http.client.HTTPResponse.begin = begin


def attach_interim_responses(response):
    raw = getattr(response, 'raw', None)
    if raw is None:
        return
    for candidate in (
        getattr(raw, '_original_response', None),
        getattr(raw, '_fp', None),
    ):
        interim = getattr(candidate, '_httpie_interim_responses', None)
        if interim:
            response._httpie_interim_responses = interim
            return


install_interim_response_reader()


class HTTPieHTTPAdapter(HTTPAdapter):

    def build_response(self, req, resp):
        """Wrap the original headers with the `HTTPHeadersDict`
        to preserve multiple headers that have the same name"""

        response = super().build_response(req, resp)
        response.headers = HTTPHeadersDict(getattr(resp, 'headers', {}))
        return response
