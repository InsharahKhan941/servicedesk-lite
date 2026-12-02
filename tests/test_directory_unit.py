"""Directory client unit tests (no AD needed)."""
import socket
from dataclasses import replace
from types import SimpleNamespace

import pytest

from app.auth import directory
from app.auth.directory import AuthenticationFailed, DirectoryUnavailable, parse_login_name
from app.config import get_settings


@pytest.fixture
def s():
    return replace(get_settings(), ldap_domain="cryptiq.internal", ldap_netbios_domain="CRYPTIQ")


@pytest.mark.parametrize("raw,bind", [
    ("ali.khan", "ali.khan@cryptiq.internal"),
    ("  ali.khan ", "ali.khan@cryptiq.internal"),
    ("Ali.Khan@CRYPTIQ.internal", "ali.khan@cryptiq.internal"),
    ("CRYPTIQ\\ali.khan", "ali.khan@cryptiq.internal"),
    ("cryptiq\\ali.khan", "ali.khan@cryptiq.internal"),
])
def test_login_name_forms(s, raw, bind):
    assert parse_login_name(raw, s).bind_name == bind


@pytest.mark.parametrize("raw", ["", "ali.khan)(objectClass=*", "ali*", "a b", "OTHER\\ali.khan", "ali@", "@x", "ali\x00"])
def test_login_name_rejected(s, raw):
    with pytest.raises(AuthenticationFailed):
        parse_login_name(raw, s)


def test_special_characters_are_escaped_in_filters(s):
    name = parse_login_name("o.brien-x", s)
    assert "(sAMAccountName=o.brien-x)" in name.search_filter


@pytest.mark.parametrize("message,category", [
    ("80090308: LdapErr: DSID-0C09042A, comment: AcceptSecurityContext error, data 52e, v3839", "bad_credentials"),
    ("... data 533, v893", "account_disabled"),
    ("... data 775, v893", "account_locked"),
    ("... data 773, v893", "must_change_password"),
    ("... data 532, v893", "password_expired"),
    ("AcceptSecurityContext error", "bad_credentials"),
])
def test_ad_bind_error_codes(message, category):
    conn = SimpleNamespace(bind=lambda: False, unbind=lambda: None,
                           result={"description": "invalidCredentials", "message": message})
    with pytest.raises(AuthenticationFailed) as info:
        directory._bind(conn)
    assert info.value.category == category


def test_stronger_auth_required_is_never_retried_weaker():
    conn = SimpleNamespace(bind=lambda: False, unbind=lambda: None,
                           result={"description": "strongerAuthRequired", "message": "Transport encryption required."})
    with pytest.raises(DirectoryUnavailable) as info:
        directory._bind(conn)
    assert info.value.category == "tls_required"


def test_plain_socket_is_refused_before_bind(s):
    a, b = socket.socketpair()
    try:
        conn = SimpleNamespace(socket=a)
        with pytest.raises(DirectoryUnavailable, match="not encrypted"):
            directory._require_verified_tls(conn, replace(s, ldap_tls_mode="ldaps"))
        with pytest.raises(DirectoryUnavailable, match="not allowed in production"):
            directory._require_verified_tls(conn, replace(s, ldap_tls_mode="none", environment="production"))
    finally:
        a.close()
        b.close()


def test_empty_password_rejected_without_network(s, monkeypatch):
    monkeypatch.setattr(directory, "_open", lambda *a, **k: pytest.fail("must not connect"))
    for pw in ("", None):
        with pytest.raises(AuthenticationFailed, match="empty_password"):
            directory.authenticate("ali.khan", pw, s, set())
