"""Tests for receipt_csv. Run from the project folder: py -3 -m unittest discover -s tests -t .

Every request a test makes must go to loopback. This keeps the offline tests from reaching any remote service.
"""

import urllib.request
from urllib.parse import urlsplit

_LOOPBACK = ("127.0.0.1", "localhost")
_real_open = urllib.request.OpenerDirector.open


def _loopback_only_open(self, fullurl, *args, **kwargs):
    url = fullurl if isinstance(fullurl, str) else fullurl.full_url
    host = urlsplit(url).hostname
    if host not in _LOOPBACK:
        raise AssertionError(f"a test tried to reach {host}; tests may only use loopback")
    return _real_open(self, fullurl, *args, **kwargs)


urllib.request.OpenerDirector.open = _loopback_only_open
