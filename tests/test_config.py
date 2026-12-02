from pathlib import Path

import pytest

from app.config import ConfigError
from app.pem import PemError, parse_ca_bundle

CRYPTIQ_PEM = (Path(__file__).parent / "data" / "cryptiq-root-ca.pem").read_text()
CRYPTIQ_SHA256 = "9A2CA9ACFFEC4317A879A120C2057A3D69989B26DB703F233556AE752E499293"

PRODUCTION = {
    "ENVIRONMENT": "production",
    "AUTH_MODE": "ldap",
    "ALLOW_DEV_LOGIN": "false",
    "DB_SSLMODE": "verify-full",
    "DB_SSLROOTCERT": "certifi",
    "LDAP_TLS_MODE": "ldaps",
    "LDAP_CA_CERT": CRYPTIQ_PEM,
    "SESSION_SECRET": "p" * 48,
}


def expect_error(fresh_settings, fragment: str, **env):
    with pytest.raises(ConfigError) as info:
        fresh_settings(**env)
    assert fragment in str(info.value)


def test_valid_production_config(fresh_settings):
    s = fresh_settings(**PRODUCTION)
    assert s.is_production and not s.dev_login_enabled
    assert s.db_sslmode == "verify-full" and s.db_sslrootcert.endswith("cacert.pem")
    assert s.ldap_port == 636 and s.ldap_tls_server_name == "dc01.cryptiq.internal"
    assert s.ldap_ca.fingerprints == (CRYPTIQ_SHA256,)
    assert s.ldap_netbios_domain == "CRYPTIQ"


def test_dev_login_is_impossible_in_production(fresh_settings):
    expect_error(fresh_settings, "AUTH_MODE=dev is not allowed", **{**PRODUCTION, "AUTH_MODE": "dev"})
    expect_error(fresh_settings, "ALLOW_DEV_LOGIN must be false", **{**PRODUCTION, "ALLOW_DEV_LOGIN": "true"})


def test_dev_login_needs_explicit_opt_in_locally(fresh_settings):
    expect_error(fresh_settings, "requires ALLOW_DEV_LOGIN=true", ALLOW_DEV_LOGIN="false")
    assert fresh_settings(ALLOW_DEV_LOGIN="true").dev_login_enabled


def test_production_requires_validated_database_tls(fresh_settings):
    expect_error(fresh_settings, "DB_SSLMODE must be verify-full", **{**PRODUCTION, "DB_SSLMODE": "require"})


def test_production_requires_ldaps(fresh_settings):
    expect_error(fresh_settings, "LDAP_TLS_MODE=none is not allowed", **{**PRODUCTION, "LDAP_TLS_MODE": "none"})
    expect_error(fresh_settings, "LDAP_CA_CERT is required", **{**PRODUCTION, "LDAP_CA_CERT": None})
    expect_error(fresh_settings, "not a valid PEM", **{**PRODUCTION, "LDAP_CA_CERT": "hello"})


def test_sslrootcert_system_needs_ca_env(fresh_settings, monkeypatch):
    monkeypatch.delenv("SSL_CERT_FILE", raising=False)
    monkeypatch.delenv("SSL_CERT_DIR", raising=False)
    expect_error(fresh_settings, "DB_SSLROOTCERT=system needs SSL_CERT_FILE", **{**PRODUCTION, "DB_SSLROOTCERT": "system"})
    monkeypatch.setenv("SSL_CERT_FILE", "/etc/ssl/certs/ca-certificates.crt")
    assert fresh_settings(**{**PRODUCTION, "DB_SSLROOTCERT": "system"}).db_sslrootcert == "system"
    expect_error(fresh_settings, "DB_SSLROOTCERT file not found", **{**PRODUCTION, "DB_SSLROOTCERT": "/nope.pem"})


def test_bind_account_needs_both_values(fresh_settings):
    expect_error(fresh_settings, "must be set together", LDAP_BIND_USER="svc-servicedesk@cryptiq.internal")


def test_missing_required_values_are_all_listed(fresh_settings):
    with pytest.raises(ConfigError) as info:
        fresh_settings(DATABASE_URL=None, SESSION_SECRET=None, LDAP_HOST=None)
    message = str(info.value)
    for name in ("DATABASE_URL", "SESSION_SECRET", "LDAP_HOST"):
        assert f"{name} is not set" in message


@pytest.mark.parametrize("variant", ["as-is", "crlf", "literal-backslash-n", "single-line-spaces", "indented"])
def test_ca_certificate_formats_from_key_vault(variant):
    pem = CRYPTIQ_PEM.strip()
    raw = {
        "as-is": pem,
        "crlf": pem.replace("\n", "\r\n"),
        "literal-backslash-n": pem.replace("\n", "\\n"),
        "single-line-spaces": pem.replace("\n", " "),
        "indented": "\n".join("    " + line for line in pem.splitlines()),
    }[variant]
    bundle = parse_ca_bundle(raw)
    assert bundle.fingerprints == (CRYPTIQ_SHA256,)
    assert bundle.pem.startswith("-----BEGIN CERTIFICATE-----\n")


def test_ca_certificate_rejects_garbage():
    with pytest.raises(PemError):
        parse_ca_bundle("-----BEGIN CERTIFICATE-----\nnot*base64\n-----END CERTIFICATE-----")
    with pytest.raises(PemError):
        parse_ca_bundle("-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----")
