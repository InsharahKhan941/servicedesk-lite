"""LDAPS certificate validation against a local TLS server that impersonates DC01.

Uses throwaway certificates generated in the test. Proves that the chain AND the exact
server name are enforced both by the diagnostic handshake and by ldap3 (used for login).
"""
import datetime as dt
import socket
import ssl
import threading
from dataclasses import replace

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from ldap3 import Connection

from app.auth.ldap_tls import ldap_server, ldaps_handshake
from app.pem import parse_ca_bundle


def _key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _cert(subject_cn, issuer_cn, key, issuer_key, ca=False, dns=None):
    now = dt.datetime.now(dt.timezone.utc)
    b = (x509.CertificateBuilder()
         .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, subject_cn)]))
         .issuer_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, issuer_cn)]))
         .public_key(key.public_key()).serial_number(x509.random_serial_number())
         .not_valid_before(now - dt.timedelta(minutes=5)).not_valid_after(now + dt.timedelta(days=2))
         .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True))
    if dns:
        b = b.add_extension(x509.SubjectAlternativeName([x509.DNSName(d) for d in dns]), critical=False)
    return b.sign(issuer_key, hashes.SHA256())


def _pem(cert) -> str:
    return cert.public_bytes(serialization.Encoding.PEM).decode()


@pytest.fixture(scope="module")
def fake_dc(tmp_path_factory):
    d = tmp_path_factory.mktemp("dc")
    ca_key, other_key, dc_key = _key(), _key(), _key()
    ca = _cert("Test-Root-CA", "Test-Root-CA", ca_key, ca_key, ca=True)
    other_ca = _cert("Other-Root-CA", "Other-Root-CA", other_key, other_key, ca=True)
    dc = _cert("dc01.cryptiq.internal", "Test-Root-CA", dc_key, ca_key, dns=["dc01.cryptiq.internal"])
    (d / "dc.pem").write_text(_pem(dc))
    (d / "dc.key").write_bytes(dc_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                    serialization.NoEncryption()))
    server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_ctx.load_cert_chain(d / "dc.pem", d / "dc.key")
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(20)
    port = listener.getsockname()[1]
    stop = threading.Event()

    def serve():
        listener.settimeout(0.2)
        while not stop.is_set():
            try:
                conn, _ = listener.accept()
            except OSError:
                continue
            try:
                with server_ctx.wrap_socket(conn, server_side=True) as tls:
                    tls.settimeout(1)
                    try:
                        tls.recv(1)
                    except Exception:
                        pass
            except Exception:
                conn.close()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    yield {"port": port, "ca": _pem(ca), "other_ca": _pem(other_ca)}
    stop.set()
    thread.join(2)
    listener.close()


def settings_for(fake_dc, ca_pem, server_name="dc01.cryptiq.internal", host="127.0.0.1"):
    from app.config import get_settings

    return replace(get_settings(), ldap_host=host, ldap_port=fake_dc["port"], ldap_tls_mode="ldaps",
                   ldap_tls_server_name=server_name, ldap_ca=parse_ca_bundle(ca_pem), ldap_timeout=3)


def ldap3_open(settings):
    conn = Connection(ldap_server(settings), receive_timeout=3)
    try:
        conn.open()
    finally:
        conn.unbind()


def test_valid_chain_and_name(fake_dc):
    s = settings_for(fake_dc, fake_dc["ca"])
    cert = ldaps_handshake(s)
    assert "dc01.cryptiq.internal" in cert.dns_names
    ldap3_open(s)


def test_untrusted_ca_rejected(fake_dc):
    s = settings_for(fake_dc, fake_dc["other_ca"])
    with pytest.raises(ssl.SSLCertVerificationError):
        ldaps_handshake(s)
    with pytest.raises(Exception, match="CERTIFICATE_VERIFY_FAILED"):
        ldap3_open(s)


def test_wrong_server_name_rejected(fake_dc):
    s = settings_for(fake_dc, fake_dc["ca"], server_name="dc02.cryptiq.internal")
    with pytest.raises(ssl.SSLCertVerificationError, match="Hostname mismatch"):
        ldaps_handshake(s)
    with pytest.raises(Exception, match="Hostname mismatch"):
        ldap3_open(s)
