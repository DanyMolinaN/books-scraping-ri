import socket

import pytest


def test_una_conexion_externa_falla():
    # 192.0.2.1 está reservada para documentación: nunca se llega a contactar.
    with socket.socket() as sock, pytest.raises(RuntimeError, match="no usan la red"):
        sock.connect(("192.0.2.1", 80))
