"""Check the running Compose stack from the host, without real accounts."""

import json
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = 'http://127.0.0.1:9000'


def read(path):
    with urlopen(BASE + path, timeout=5) as response:
        return response.read()


def main():
    for attempt in range(30):
        try:
            html = read('/').decode()
            break
        except URLError:
            if attempt == 29:
                raise
            time.sleep(2)

    assert 'Kittygram' in html
    script = re.search(r'src="(/static/js/[^"]+\.js)"', html)
    assert script and len(read(script[1])) > 1000
    assert b'csrfmiddlewaretoken' in read('/admin/login/')
    assert b'body' in read('/static/admin/css/base.css')
    assert read('/cats/123') == html.encode()
    request = Request(
        BASE + '/api/users/',
        data=b'{"username":"smoke","password":""}',
        headers={'Content-Type': 'application/json'},
    )
    try:
        urlopen(request, timeout=5)
    except HTTPError as error:
        assert error.code == 400 and 'password' in json.load(error)
    else:
        raise AssertionError('The API accepted an empty password')
    print('OK: React, JS, SPA routing, Django admin, CSS, API')


if __name__ == '__main__':
    main()
