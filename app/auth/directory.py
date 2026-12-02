"""Active Directory client (ldap3) for sign-in and directory synchronisation.

Security rules enforced here:
* Empty passwords are rejected before any network traffic (AD would treat them as anonymous).
* Credentials are only sent on a connection whose TLS was verified against LDAP_CA_CERT with the
  exact name LDAP_TLS_SERVER_NAME (dc01.cryptiq.internal). This is checked on the SAME socket
  immediately before the bind, not on a separate preliminary connection.
* There is no fallback to unencrypted LDAP, NTLM or development login.
"""
import logging
import re
import ssl
import uuid
from dataclasses import dataclass, field

from ldap3 import BASE, SIMPLE, SUBTREE, Connection
from ldap3.core.exceptions import LDAPException
from ldap3.utils.conv import escape_filter_chars

from ..config import Settings
from .ldap_tls import ldap_server

log = logging.getLogger("sdl.directory")

USER_ATTRIBUTES = ["objectGUID", "sAMAccountName", "userPrincipalName", "displayName", "mail",
                   "department", "title", "userAccountControl", "distinguishedName"]
UAC_ACCOUNTDISABLE = 0x2
IN_CHAIN = "1.2.840.113556.1.4.1941"  # LDAP_MATCHING_RULE_IN_CHAIN (nested group membership)
_SAM = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_AD_SUBCODE = re.compile(r"data ([0-9a-fA-F]{3,4})")

# AD "data xxx" sub-codes on invalidCredentials (49)
_SUBCODES = {
    "525": "bad_credentials",        # user not found
    "52e": "bad_credentials",        # wrong password
    "530": "logon_hours",
    "531": "workstation_restricted",
    "532": "password_expired",
    "533": "account_disabled",
    "701": "account_expired",
    "773": "must_change_password",
    "775": "account_locked",
}


class DirectoryError(Exception):
    def __init__(self, category: str, message: str = ""):
        super().__init__(message or category)
        self.category = category


class DirectoryUnavailable(DirectoryError):
    """Network, timeout or TLS problem. Never a reason to try a weaker method."""


class AuthenticationFailed(DirectoryError):
    """The directory refused the credentials (category says why, for the audit log only)."""


@dataclass
class DirectoryAccount:
    object_guid: uuid.UUID
    username: str
    upn: str | None
    display_name: str
    email: str | None
    department: str | None
    title: str | None
    distinguished_name: str
    enabled: bool
    groups: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class LoginName:
    bind_name: str
    search_filter: str
    username_for_audit: str


def parse_login_name(raw: str, settings: Settings) -> LoginName:
    """Accepts ali.khan, ali.khan@cryptiq.internal or CRYPTIQ\\ali.khan."""
    value = (raw or "").strip()
    domain = settings.ldap_domain.lower()
    if "\\" in value:
        netbios, _, value = value.partition("\\")
        if netbios.upper() != settings.ldap_netbios_domain:
            raise AuthenticationFailed("wrong_domain")
    if "@" in value:
        local, _, suffix = value.partition("@")
        if not _SAM.match(local) or not re.fullmatch(r"[A-Za-z0-9.-]{1,253}", suffix):
            raise AuthenticationFailed("invalid_username")
        upn = f"{local}@{suffix}".lower()
        flt = f"(userPrincipalName={escape_filter_chars(upn)})"
        if suffix.lower() == domain:
            flt = f"(|{flt}(sAMAccountName={escape_filter_chars(local)}))"
        return LoginName(upn, f"(&(objectCategory=person)(objectClass=user){flt})", upn)
    if not _SAM.match(value):
        raise AuthenticationFailed("invalid_username")
    return LoginName(f"{value}@{domain}",
                     f"(&(objectCategory=person)(objectClass=user)(sAMAccountName={escape_filter_chars(value)}))",
                     value.lower())


def _require_verified_tls(conn: Connection, settings: Settings) -> None:
    """Refuse to send credentials unless this socket is TLS-verified for the expected DC name."""
    if settings.ldap_tls_mode == "none":
        if settings.is_production:
            raise DirectoryUnavailable("tls_required", "LDAP without TLS is not allowed in production")
        return
    sock = conn.socket
    if not isinstance(sock, ssl.SSLSocket):
        raise DirectoryUnavailable("tls_required", "LDAP connection is not encrypted")
    if sock.server_hostname != settings.ldap_tls_server_name or sock.context.verify_mode != ssl.CERT_REQUIRED \
            or not sock.context.check_hostname or not sock.getpeercert():
        raise DirectoryUnavailable("tls_required", "LDAP TLS session is not verified for the expected server")


def _open(settings: Settings, user: str, password: str) -> Connection:
    conn = Connection(ldap_server(settings), user=user, password=password, authentication=SIMPLE,
                      receive_timeout=settings.ldap_timeout, raise_exceptions=False, read_only=True,
                      auto_referrals=False, auto_bind=False)
    try:
        conn.open()
        if settings.ldap_tls_mode == "starttls" and not conn.start_tls():
            raise DirectoryUnavailable("tls_error", f"StartTLS refused: {conn.result.get('description')}")
        _require_verified_tls(conn, settings)
    except DirectoryError:
        conn.unbind()
        raise
    except (LDAPException, OSError) as exc:
        conn.unbind()
        text = str(exc)
        category = "tls_error" if ("CERTIFICATE_VERIFY_FAILED" in text or "SSL" in text) else "unreachable"
        log.error("Directory connection failed (%s): %s", category, text[:300])
        raise DirectoryUnavailable(category, text) from None
    return conn


def _bind(conn: Connection) -> None:
    try:
        ok = conn.bind()
    except (LDAPException, OSError) as exc:
        conn.unbind()
        raise DirectoryUnavailable("unreachable", str(exc)) from None
    if ok:
        return
    result = conn.result or {}
    description, message = result.get("description", ""), result.get("message", "") or ""
    conn.unbind()
    if description == "invalidCredentials":
        match = _AD_SUBCODE.search(message)
        raise AuthenticationFailed(_SUBCODES.get(match.group(1).lower(), "bad_credentials") if match
                                   else "bad_credentials")
    if description == "strongerAuthRequired":
        raise DirectoryUnavailable("tls_required", "directory requires transport encryption")
    raise DirectoryUnavailable("bind_error", description or "bind failed")


def _entry_to_account(conn: Connection, entry, settings: Settings, group_names: set[str],
                      groups: set[str] | None = None) -> DirectoryAccount:
    """groups: already known (directory sync collects them per group); otherwise looked up for this user."""
    raw_guid = entry.entry_raw_attributes.get("objectGUID", [b""])[0]
    if len(raw_guid) != 16:
        raise DirectoryUnavailable("directory_data", "objectGUID missing")
    attrs = entry.entry_attributes_as_dict

    def first(name):
        values = attrs.get(name) or []
        return str(values[0]) if values else None

    uac = int(first("userAccountControl") or 0)
    dn = first("distinguishedName") or entry.entry_dn
    return DirectoryAccount(
        object_guid=uuid.UUID(bytes_le=raw_guid),
        username=first("sAMAccountName") or "",
        upn=(first("userPrincipalName") or "").lower() or None,
        display_name=first("displayName") or first("sAMAccountName") or "",
        email=first("mail"),
        department=first("department"),
        title=first("title"),
        distinguished_name=dn,
        enabled=not (uac & UAC_ACCOUNTDISABLE),
        groups=set(groups) if groups is not None else _groups(conn, dn, settings, group_names),
    )


def _groups(conn: Connection, user_dn: str, settings: Settings, group_names: set[str]) -> set[str]:
    """Names of the mapped groups the user belongs to, including through nested groups."""
    if not group_names:
        return set()
    names = "".join(f"(cn={escape_filter_chars(n)})(sAMAccountName={escape_filter_chars(n)})" for n in sorted(group_names))
    flt = f"(&(objectClass=group)(member:{IN_CHAIN}:={escape_filter_chars(user_dn)})(|{names}))"
    if not conn.search(settings.ldap_base_dn, flt, SUBTREE, attributes=["cn", "sAMAccountName"]):
        if conn.result.get("description") not in ("success", "noSuchObject"):
            raise DirectoryUnavailable("search_error", conn.result.get("description", ""))
        return set()
    wanted = {n.lower(): n for n in group_names}
    found = set()
    for e in conn.entries:
        for attr in ("cn", "sAMAccountName"):
            value = getattr(e, attr).value if attr in e.entry_attributes else None
            if value and value.lower() in wanted:
                found.add(wanted[value.lower()])
    return found


def authenticate(raw_username: str, password: str, settings: Settings, group_names: set[str]) -> DirectoryAccount:
    if password is None or password == "":
        raise AuthenticationFailed("empty_password")
    if len(password) > 512 or "\x00" in password:
        raise AuthenticationFailed("invalid_password")
    name = parse_login_name(raw_username, settings)
    conn = _open(settings, name.bind_name, password)
    _bind(conn)
    try:
        if not conn.search(settings.ldap_base_dn, name.search_filter, SUBTREE, attributes=USER_ATTRIBUTES, size_limit=2):
            raise AuthenticationFailed("not_found")
        if len(conn.entries) != 1:
            raise AuthenticationFailed("ambiguous_account")
        return _entry_to_account(conn, conn.entries[0], settings, group_names)
    except (LDAPException, OSError) as exc:
        raise DirectoryUnavailable("search_error", str(exc)) from None
    finally:
        conn.unbind()


class ServiceDirectory:
    """Read-only lookups with the service account (directory sync and session revalidation)."""

    def __init__(self, settings: Settings, group_names: set[str]):
        if not settings.directory_sync_enabled:
            raise DirectoryError("not_configured", "LDAP_BIND_USER / LDAP_BIND_PASSWORD are not set")
        self.settings, self.group_names = settings, group_names
        self.conn = _open(settings, settings.ldap_bind_user, settings.ldap_bind_password)
        try:
            _bind(self.conn)
        except AuthenticationFailed as exc:
            raise DirectoryUnavailable("service_account_" + exc.category, "service account sign-in failed") from None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.conn.unbind()

    def by_guid(self, guid: uuid.UUID) -> DirectoryAccount | None:
        escaped = "".join(f"\\{b:02x}" for b in guid.bytes_le)
        try:
            ok = self.conn.search(self.settings.ldap_base_dn, f"(&(objectClass=user)(objectGUID={escaped}))",
                                  SUBTREE, attributes=USER_ATTRIBUTES, size_limit=2)
        except (LDAPException, OSError) as exc:
            raise DirectoryUnavailable("search_error", str(exc)) from None
        if not ok or not self.conn.entries:
            if self.conn.result.get("description") not in ("success", "noSuchObject", "sizeLimitExceeded"):
                raise DirectoryUnavailable("search_error", self.conn.result.get("description", ""))
            return None
        return _entry_to_account(self.conn, self.conn.entries[0], self.settings, self.group_names)

    # --- V2-3 discovery -------------------------------------------------------------------------
    def group_dn(self, name: str) -> str:
        """DN of a mapped SDL group (by cn or sAMAccountName). A missing or ambiguous group is an
        error: the scan would be incomplete, and an incomplete scan must never disable anyone."""
        flt = f"(&(objectClass=group)(|(cn={escape_filter_chars(name)})(sAMAccountName={escape_filter_chars(name)})))"
        try:
            ok = self.conn.search(self.settings.ldap_base_dn, flt, SUBTREE, attributes=["distinguishedName"],
                                  size_limit=2)
        except (LDAPException, OSError) as exc:
            raise DirectoryUnavailable("search_error", str(exc)) from None
        description = self.conn.result.get("description")
        if description not in ("success", "noSuchObject", "sizeLimitExceeded"):
            raise DirectoryUnavailable("search_error", description or "group search failed")
        if not ok or len(self.conn.entries) != 1:
            raise DirectoryUnavailable("group_not_found", f"AD group '{name}' was not found exactly once "
                                                          f"under {self.settings.ldap_base_dn}")
        return self.conn.entries[0].entry_dn

    def member_entries(self, group_dn: str, page_size: int):
        """Every user that is a member of the group, directly or through nested groups (the same
        LDAP_MATCHING_RULE_IN_CHAIN rule sign-in uses), read in pages. Yields (entry, page_number).
        Any error, including a page that does not arrive, raises DirectoryUnavailable."""
        flt = (f"(&(objectCategory=person)(objectClass=user)"
               f"(memberOf:{IN_CHAIN}:={escape_filter_chars(group_dn)}))")
        cookie, page = None, 0
        self.last_pages = 0
        while True:
            page += 1
            self.last_pages = page
            try:
                self.conn.search(self.settings.ldap_base_dn, flt, SUBTREE, attributes=USER_ATTRIBUTES,
                                 paged_size=page_size, paged_cookie=cookie)
            except (LDAPException, OSError) as exc:
                raise DirectoryUnavailable("search_error", f"page {page}: {exc}") from None
            result = self.conn.result or {}
            if result.get("description") not in ("success", "noSuchObject"):
                raise DirectoryUnavailable("search_error", f"page {page}: {result.get('description') or 'failed'}")
            for entry in self.conn.entries:
                yield entry, page
            control = (result.get("controls") or {}).get("1.2.840.113556.1.4.319")
            if control is None:
                if page_size and len(self.conn.entries) >= page_size:
                    raise DirectoryUnavailable("paging_unsupported", "the directory did not return a paging cookie")
                return
            cookie = control["value"]["cookie"]
            if not cookie:
                return

    def account_from_entry(self, entry, groups: set[str]) -> DirectoryAccount:
        return _entry_to_account(self.conn, entry, self.settings, self.group_names, groups=groups)

    def base_reachable(self) -> bool:
        return self.conn.search(self.settings.ldap_base_dn, "(objectClass=*)", BASE, attributes=["objectClass"])
