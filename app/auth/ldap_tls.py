"""TLS settings for Active Directory. Used by login, directory sync and diagnostics.

Validation is always on: the DC certificate must chain to LDAP_CA_CERT (CRYPTIQ-Root-CA)
and its name must match LDAP_TLS_SERVER_NAME (dc01.cryptiq.internal).
"""
import socket
import ssl
from dataclasses import dataclass
from datetime import datetime, timezone

from ldap3 import Server, Tls

from ..config import Settings


class StrictTls(Tls):
    """ldap3 TLS with Python's own certificate checks.

    ldap3 disables SSLContext.check_hostname and runs its own check, which accepts the
    certificate if it matches the connected host OR any of `valid_names`. Here the
    handshake itself must prove the chain to the CRYPTIQ CA and the exact server name.
    """

    def __init__(self, context: ssl.SSLContext, server_name: str) -> None:
        super().__init__(validate=ssl.CERT_REQUIRED, version=ssl.PROTOCOL_TLS_CLIENT)
        self._context = context
        self._server_name = server_name

    def wrap_socket(self, connection, do_handshake=False):
        connection.socket = self._context.wrap_socket(
            connection.socket, server_side=False, do_handshake_on_connect=do_handshake,
            server_hostname=self._server_name)


def tls_config(settings: Settings) -> Tls | None:
    if settings.ldap_tls_mode == "none":
        return None
    return StrictTls(ssl_context(settings), settings.ldap_tls_server_name)


def ldap_server(settings: Settings) -> Server:
    return Server(
        settings.ldap_host,
        port=settings.ldap_port,
        use_ssl=settings.ldap_tls_mode == "ldaps",
        tls=tls_config(settings),
        connect_timeout=settings.ldap_timeout,
        get_info=None,
    )


def ssl_context(settings: Settings) -> ssl.SSLContext:
    ctx = ssl.create_default_context(purpose=ssl.Purpose.SERVER_AUTH, cadata=settings.ldap_ca.pem)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    return ctx


@dataclass
class PeerCertificate:
    tls_version: str
    subject: str
    issuer: str
    not_after: datetime
    dns_names: list[str]


def _name(parts) -> str:
    return ", ".join(f"{k}={v}" for rdn in parts for k, v in rdn)


def ldaps_handshake(settings: Settings) -> PeerCertificate:
    """Direct TLS handshake (LDAPS) with full chain and hostname validation. No bind is performed."""
    ctx = ssl_context(settings)
    with socket.create_connection((settings.ldap_host, settings.ldap_port), timeout=settings.ldap_timeout) as raw:
        with ctx.wrap_socket(raw, server_hostname=settings.ldap_tls_server_name) as tls:
            cert = tls.getpeercert()
            return PeerCertificate(
                tls_version=tls.version() or "?",
                subject=_name(cert.get("subject", ())),
                issuer=_name(cert.get("issuer", ())),
                not_after=datetime.fromtimestamp(ssl.cert_time_to_seconds(cert["notAfter"]), tz=timezone.utc),
                dns_names=[v for k, v in cert.get("subjectAltName", ()) if k == "DNS"],
            )
