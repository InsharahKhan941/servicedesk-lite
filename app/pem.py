"""Parse CA certificates that arrive through environment variables.

App Service Key Vault references normally keep newlines, but values pasted into
portals or .env files often arrive as one line, with literal "\\n", or with CRLF.
Every certificate block is re-encoded into canonical PEM and verified by loading
it into an SSL context, so a broken value fails at startup instead of at login.
"""
import base64
import binascii
import hashlib
import re
import ssl
import textwrap
from dataclasses import dataclass

_BLOCK = re.compile(r"-----BEGIN CERTIFICATE-----(.*?)-----END CERTIFICATE-----", re.S)


class PemError(ValueError):
    pass


@dataclass(frozen=True)
class CaBundle:
    pem: str
    fingerprints: tuple[str, ...]


def parse_ca_bundle(raw: str) -> CaBundle:
    text = (raw or "").replace("\\r", "").replace("\\n", "\n").replace("\r", "")
    blocks = _BLOCK.findall(text)
    if not blocks:
        raise PemError("no '-----BEGIN CERTIFICATE-----' block found")
    pems, prints = [], []
    for body in blocks:
        b64 = re.sub(r"\s+", "", body)
        try:
            der = base64.b64decode(b64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise PemError("certificate body is not valid base64") from exc
        wrapped = "\n".join(textwrap.wrap(base64.b64encode(der).decode(), 64))
        pems.append(f"-----BEGIN CERTIFICATE-----\n{wrapped}\n-----END CERTIFICATE-----\n")
        prints.append(hashlib.sha256(der).hexdigest().upper())
    pem = "".join(pems)
    try:
        ssl.create_default_context(cadata=pem)
    except ssl.SSLError as exc:
        raise PemError(f"certificate could not be loaded: {exc.reason or exc}") from exc
    return CaBundle(pem=pem, fingerprints=tuple(prints))
