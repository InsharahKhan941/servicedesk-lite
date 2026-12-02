"""SIMULATED Blob Storage: the real app code and Azure SDK against Azurite (Microsoft's official
storage emulator) over HTTPS with bearer-token (Entra ID style) authentication.

What this proves: the SDK calls, token-based auth (no keys), overwrite protection, private container,
error mapping, the full upload/download path through the web routes, and `check storage`.
What it does NOT prove: your storage account stsdlprod01, the App Service managed identity, or its
role assignment. Those are checked with `python -m app.cli check storage` in the App Service SSH console.

Start Azurite (see docs/TESTING.md):
  azurite-blob --blobHost 127.0.0.1 --blobPort 10000 --cert server.crt --key server.key --oauth basic
"""
import base64
import json
import time
import urllib.error
import urllib.request
import uuid

import pytest
from tests.conftest import AZURITE_CA, AZURITE_URL, RUN, csrf_from
from tests.test_attachments import PDF, PNG, rows
from tests.test_tickets import raise_ticket

pytestmark = pytest.mark.needs_blob


class FakeEntraToken:
    """Stands in for ManagedIdentityCredential: hands the SDK an Entra-style JWT for storage.azure.com.
    Azurite (--oauth basic) checks the token's audience, issuer and lifetime."""

    def __init__(self, audience="https://storage.azure.com"):
        self.audience, self.calls = audience, 0

    def get_token(self, *scopes, **kwargs):
        from azure.core.credentials import AccessToken

        self.calls += 1
        now = int(time.time())

        def b64(d):
            return base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()

        claims = {"aud": self.audience, "iss": "https://sts.windows.net/00000000-0000-0000-0000-000000000000/",
                  "nbf": now - 60, "iat": now - 60, "exp": now + 3600,
                  "oid": "11111111-1111-1111-1111-111111111111", "tid": "00000000-0000-0000-0000-000000000000"}
        return AccessToken(f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(claims)}.sig", now + 3600)


@pytest.fixture
def azurite(fresh_settings, monkeypatch):
    """Points the app at Azurite with a fresh private container; removes it afterwards."""
    from azure.storage.blob import ContainerClient

    from app import storage

    container = f"attachments-{RUN}-{uuid.uuid4().hex[:6]}"
    monkeypatch.setenv("REQUESTS_CA_BUNDLE", AZURITE_CA)  # trust the TEST CA that signed Azurite's certificate
    credential = FakeEntraToken()
    monkeypatch.setattr(storage, "_credential", lambda: credential)
    fresh_settings(STORAGE_ACCOUNT_URL=AZURITE_URL, STORAGE_CONTAINER=container)
    admin = ContainerClient(AZURITE_URL, container, credential=credential)
    admin.create_container()  # public access: none (private), like the real 'attachments' container
    storage.set_store(None)
    yield {"container": container, "client": admin, "credential": credential}
    admin.delete_container()
    storage.set_store(None)


def test_round_trip_uses_tokens_not_keys(azurite):
    from app.storage import AzureBlobStore, BlobMissing

    store = AzureBlobStore()
    store.upload("tickets/INC1/a/report.pdf", PDF, "application/pdf", "Quarterly report.pdf")
    props = azurite["client"].get_blob_client("tickets/INC1/a/report.pdf").get_blob_properties()
    assert props.size == len(PDF) and props.content_settings.content_type == "application/pdf"
    assert props.content_settings.content_disposition == "attachment; filename*=UTF-8''Quarterly%20report.pdf"
    size, chunks = store.open("tickets/INC1/a/report.pdf")
    assert size == len(PDF) and b"".join(chunks) == PDF
    assert [b.name for b in store.list("tickets/")] == ["tickets/INC1/a/report.pdf"]
    store.delete("tickets/INC1/a/report.pdf")
    store.delete("tickets/INC1/a/report.pdf")  # deleting twice is harmless
    with pytest.raises(BlobMissing):
        store.open("tickets/INC1/a/report.pdf")
    assert azurite["credential"].calls >= 1  # every request was authorised with a bearer token


def test_existing_blob_is_never_overwritten(azurite):
    from app.storage import AzureBlobStore, StorageUnavailable

    store = AzureBlobStore()
    store.upload("tickets/INC1/b/x.png", PNG, "image/png", "x.png")
    with pytest.raises(StorageUnavailable, match="already exists"):
        store.upload("tickets/INC1/b/x.png", b"\x89PNG\r\n\x1a\nOTHER", "image/png", "x.png")
    assert b"".join(store.open("tickets/INC1/b/x.png")[1]) == PNG


def test_container_is_private(azurite):
    from azure.core.exceptions import HttpResponseError
    from azure.storage.blob import ContainerClient

    from app.storage import AzureBlobStore

    AzureBlobStore().upload("tickets/INC1/c/secret.pdf", PDF, "application/pdf", "secret.pdf")
    anonymous = ContainerClient(AZURITE_URL, azurite["container"], retry_total=0)
    with pytest.raises(HttpResponseError):
        list(anonymous.list_blobs())
    import ssl

    ctx = ssl.create_default_context(cafile=AZURITE_CA)
    with pytest.raises(urllib.error.HTTPError) as err:  # a direct link to the blob does not work either
        urllib.request.urlopen(f"{AZURITE_URL}/{azurite['container']}/tickets/INC1/c/secret.pdf", context=ctx)
    assert err.value.code in (401, 403, 404)


def test_wrong_token_audience_is_refused(azurite, monkeypatch):
    from app import storage
    from app.storage import AzureBlobStore, StorageUnavailable

    bad = FakeEntraToken(audience="https://management.azure.com")
    monkeypatch.setattr(storage, "_credential", lambda: bad)
    with pytest.raises(StorageUnavailable):
        AzureBlobStore(retries=0).upload("tickets/INC1/d/x.png", PNG, "image/png", "x.png")
    assert list(azurite["client"].list_blobs()) == []


def test_missing_container_and_unreachable_storage(azurite, fresh_settings):
    from app.storage import AzureBlobStore, StorageUnavailable

    fresh_settings(STORAGE_CONTAINER="no-such-container")
    with pytest.raises(StorageUnavailable):
        AzureBlobStore(retries=0).upload("tickets/x.png", PNG, "image/png", "x.png")
    with pytest.raises(StorageUnavailable):
        AzureBlobStore(retries=0).open("tickets/x.png")
    fresh_settings(STORAGE_ACCOUNT_URL="https://127.0.0.1:1/devstoreaccount1")
    started = time.monotonic()
    with pytest.raises(StorageUnavailable):
        AzureBlobStore(retries=0).upload("tickets/x.png", PNG, "image/png", "x.png")
    assert time.monotonic() - started < 10


@pytest.mark.needs_db
def test_web_upload_and_download_through_azurite(azurite, login_dev):
    ali, sara, bilal = login_dev("ali"), login_dev("sara"), login_dev("bilal")
    number = raise_ticket(ali, title="Azurite end-to-end")
    token = csrf_from(ali, f"/portal/tickets/{number}")
    r = ali.post(f"/portal/tickets/{number}/attachments", data={"csrf_token": token},
                 files=[("files", ("error.png", PNG, "image/png"))], follow_redirects=False)
    assert r.status_code == 303
    att = rows(number)[0]
    stored = azurite["client"].download_blob(att.blob_name).readall()
    assert stored == PNG and att.blob_name.startswith(f"tickets/{number}/")
    assert ali.get(f"/attachments/{att.id}").content == PNG
    assert bilal.get(f"/attachments/{att.id}").content == PNG
    assert sara.get(f"/attachments/{att.id}").status_code == 404


@pytest.mark.needs_db
def test_web_upload_with_storage_down_saves_nothing(azurite, login_dev, fresh_settings):
    ali = login_dev("ali")
    number = raise_ticket(ali, title="Storage outage")
    fresh_settings(STORAGE_ACCOUNT_URL="https://127.0.0.1:1/devstoreaccount1")
    token = csrf_from(ali, f"/portal/tickets/{number}")
    r = ali.post(f"/portal/tickets/{number}/attachments", data={"csrf_token": token},
                 files=[("files", ("error.png", PNG, "image/png"))], follow_redirects=True)
    assert "File storage is not responding" in r.text
    assert rows(number) == []


def test_check_storage_diagnostics(azurite):
    from app.config import get_settings
    from app.services.diagnostics import check_storage

    results = {c.name: c for c in check_storage(get_settings())}
    assert results["Blob write/read/delete"].status == "pass", results["Blob write/read/delete"].detail
    assert results["Container is private"].status == "pass", results["Container is private"].detail
    assert list(azurite["client"].list_blobs()) == []  # the probe blob was removed
