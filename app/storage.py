"""Blob Storage for ticket attachments.

Production (App Service): the app's system-assigned managed identity, explicitly
(ManagedIdentityCredential), which has Storage Blob Data Contributor on the `attachments`
container. Local development: DefaultAzureCredential, i.e. your `az login` account.
No storage keys, connection strings or SAS tokens anywhere. The container stays private:
every download is streamed through the app after a permission check.

The rest of the app only uses `get_store()`. Tests swap in an in-memory store with
`set_store()`; the Azure implementation is tested separately against Azurite.
"""
import logging
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from urllib.parse import quote

from azure.core.credentials import TokenCredential
from azure.core.exceptions import AzureError, ResourceExistsError, ResourceNotFoundError
from azure.storage.blob import ContainerClient, ContentSettings

from .config import get_settings

log = logging.getLogger("sdl.storage")


class StorageUnavailable(Exception):
    """Blob Storage could not be reached, refused the identity, or the container is missing."""


class BlobMissing(Exception):
    """The metadata row exists but the blob does not."""


@dataclass
class BlobInfo:
    name: str
    size: int
    last_modified: datetime


@lru_cache
def _credential() -> TokenCredential:
    if get_settings().is_production:
        from azure.identity import ManagedIdentityCredential

        return ManagedIdentityCredential()
    from azure.identity import DefaultAzureCredential

    return DefaultAzureCredential(exclude_interactive_browser_credential=True)


def credential_name() -> str:
    return type(_credential()).__name__


def container_client(retries: int = 2) -> ContainerClient:
    s = get_settings()
    return ContainerClient(
        account_url=s.storage_account_url,
        container_name=s.storage_container,
        credential=_credential(),
        connection_timeout=5,
        read_timeout=20,
        retry_total=retries,
        initial_backoff=1,
        increment_base=2,
    )


def container_exists() -> bool:
    return container_client(retries=0).exists()


def _describe(exc: Exception) -> str:
    code = getattr(exc, "error_code", None) or getattr(getattr(exc, "response", None), "status_code", None)
    return f"{type(exc).__name__}{f' ({code})' if code else ''}"


class AzureBlobStore:
    """The production store: one private container, reached with the app's Entra ID identity."""

    def __init__(self, retries: int = 2):
        self.retries = retries

    def _client(self) -> ContainerClient:
        return container_client(self.retries)

    def upload(self, name: str, data: bytes, content_type: str, filename: str) -> None:
        settings = ContentSettings(content_type=content_type,
                                   content_disposition=f"attachment; filename*=UTF-8''{quote(filename)}")
        try:
            # overwrite=False: a name collision fails instead of replacing someone else's file.
            self._client().upload_blob(name, data, overwrite=False, content_settings=settings)
        except ResourceExistsError as exc:
            raise StorageUnavailable("blob name already exists") from exc
        except AzureError as exc:
            log.error("Blob upload failed: %s", _describe(exc))
            raise StorageUnavailable(_describe(exc)) from exc

    def open(self, name: str) -> tuple[int, Iterator[bytes]]:
        """Starts the download (so errors surface before any response is sent) and returns size + chunks."""
        try:
            downloader = self._client().get_blob_client(name).download_blob(max_concurrency=1)
        except ResourceNotFoundError as exc:
            if getattr(exc, "error_code", None) == "ContainerNotFound":
                log.error("Blob container not found")
                raise StorageUnavailable("container not found") from exc
            raise BlobMissing(name) from exc
        except AzureError as exc:
            log.error("Blob download failed: %s", _describe(exc))
            raise StorageUnavailable(_describe(exc)) from exc
        return downloader.size, downloader.chunks()

    def delete(self, name: str) -> None:
        try:
            self._client().delete_blob(name)
        except ResourceNotFoundError:
            pass
        except AzureError as exc:
            raise StorageUnavailable(_describe(exc)) from exc

    def list(self, prefix: str = "") -> Iterator[BlobInfo]:
        try:
            for b in self._client().list_blobs(name_starts_with=prefix or None):
                yield BlobInfo(b.name, b.size, b.last_modified)
        except AzureError as exc:
            raise StorageUnavailable(_describe(exc)) from exc


_store = None


def get_store():
    global _store
    if _store is None:
        _store = AzureBlobStore()
    return _store


def set_store(store) -> None:
    """Tests only: replace the store (None restores the Azure store)."""
    global _store
    _store = store
