import logging

import pytest

from app.logging_config import RedactingFilter, redact


@pytest.mark.parametrize("raw,secret", [
    ("login failed password=Hunter2!", "Hunter2!"),
    ("bind with {'password': 'P@ss w0rd'}", "P@ss w0rd"),
    ("url postgresql+psycopg://sdl_app:S3cr3t%40x@psql-sdl-prod-019.postgres.database.azure.com/servicedesk", "S3cr3t%40x"),
    ("Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abc.def", "eyJhbGciOiJIUzI1NiJ9"),
    ("cookie=sdl_session=abcdef123456", "abcdef123456"),
    ("blob https://x.blob.core.windows.net/a?sv=1&sig=AbCdEf123%3D", "AbCdEf123%3D"),
    ("SESSION_SECRET=verylongsecretvalue", "verylongsecretvalue"),
])
def test_secrets_are_redacted(raw, secret):
    out = redact(raw)
    assert secret not in out and "[REDACTED]" in out


def test_normal_messages_untouched():
    msg = "Ticket INC000012 assigned to Bilal IT by admin.it"
    assert redact(msg) == msg


def test_filter_redacts_formatted_args():
    record = logging.LogRecord("t", logging.INFO, __file__, 1, "LDAP bind for %s password=%s", ("ali.khan", "x9!"), None)
    RedactingFilter().filter(record)
    assert record.getMessage() == "LDAP bind for ali.khan password=[REDACTED]"
