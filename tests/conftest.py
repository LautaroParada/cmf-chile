"""El transporte falso captura el GET final, después de preparar la petición."""

import http.client
import json
import os
import secrets
import socket
import ssl
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


def forbidden(*args, **kwargs):
    raise AssertionError("Acceso de red prohibido durante pytest")


def pytest_sessionstart(session):
    for key in ("API_CMF", "API_CMF_BEST"):
        os.environ.pop(key, None)
    for name in ("create_connection", "getaddrinfo", "gethostbyname", "gethostbyaddr"):
        setattr(socket, name, forbidden)
    for name in ("connect", "connect_ex", "sendto"):
        setattr(socket.socket, name, forbidden)
    if os.getenv("CMF_INSTALLED_ONLY"):
        import cmf

        assert Path(cmf.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())


@pytest.fixture
def keys():
    return tuple(secrets.token_urlsafe(24) + "+/=?" for _ in range(2))


class Reply:
    def __init__(self, status=200, data=None, *, body=None, headers=None):
        self.status = status
        self.headers = headers or {}
        self.body = json.dumps(data).encode() if body is None else body

    def read(self):
        if isinstance(self.body, BaseException):
            raise self.body
        return self.body

    def getheader(self, name, default=None):
        return self.headers.get(name, default)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


@pytest.fixture
def wire(monkeypatch):
    state = SimpleNamespace(sent=[], connections=[], replies=[], reply=Reply)

    class Connection:
        debuglevel = 0

        def __init__(self, host, timeout, context):
            assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
            assert context.keylog_filename is None
            self.host = host
            self.timeout = timeout
            self.closed = False
            state.connections.append(self)

        def request(self, method, target, headers):
            assert not self.closed
            state.sent.append((method, self.host, target, headers))

        def getresponse(self):
            item = state.replies.pop(0) if state.replies else Reply(data={})
            if isinstance(item, BaseException):
                raise item
            return item

        def close(self):
            self.closed = True

    monkeypatch.setattr(http.client, "HTTPSConnection", Connection)
    return state
