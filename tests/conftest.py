"""Configuración común de las pruebas: sin conexiones a Internet."""

import socket

import pytest

_LOCALES = {"127.0.0.1", "::1", "localhost"}
_connect = socket.socket.connect


def _connect_local(sock, direccion):
    """Deja pasar solo conexiones locales; el resto falla con un mensaje claro."""
    if isinstance(direccion, tuple) and direccion[0] not in _LOCALES:
        raise RuntimeError(f"Las pruebas no usan la red (destino: {direccion[0]}). Usa un mock.")
    return _connect(sock, direccion)


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", _connect_local)
