"""Ticket attachments: validation, upload to Blob Storage, metadata in PostgreSQL.

Order of operations (no broken records):
  1. validate the file in memory (size, allowed type, content matches the type);
  2. upload the blob (overwrite=False) - if this fails, nothing is written to the database;
  3. insert the metadata row (status 'active'), the ticket history row and any notification,
     then commit - if the commit fails, the blob from step 2 is deleted again.
So a metadata row only ever exists for a blob that was stored. The one gap: the commit fails
AND the compensating delete fails too (storage went down in that second). That leaves a private,
unreferenced blob - never a broken row - and `python -m app.cli attachments` lists it.
"""
import hashlib
import logging
import re
import unicodedata
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Ticket, TicketAttachment
from ..security import permissions as perm
from ..security.session import Principal
from ..storage import StorageUnavailable, get_store
from .tickets import _history, _notify

log = logging.getLogger("sdl.attachments")

MAX_FILES_PER_UPLOAD = 5
# extension -> (content type served on download, short description for messages)
ALLOWED_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".pdf": "application/pdf",
    ".txt": "text/plain; charset=utf-8",
    ".log": "text/plain; charset=utf-8",
    ".csv": "text/csv; charset=utf-8",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}
ALLOWED_LABEL = "PNG, JPG, GIF, PDF, TXT, LOG, CSV, DOCX, XLSX"
_MAGIC = {
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".gif": (b"GIF87a", b"GIF89a"),
    ".pdf": (b"%PDF-",),
    ".docx": (b"PK\x03\x04",),
    ".xlsx": (b"PK\x03\x04",),
}
_TEXT = {".txt", ".log", ".csv"}
_UTF16_BOMS = (b"\xff\xfe", b"\xfe\xff")


class AttachmentError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


@dataclass
class Incoming:
    filename: str  # cleaned name shown to users
    data: bytes
    content_type: str
    sha256: str

    @property
    def size(self) -> int:
        return len(self.data)


def max_bytes() -> int:
    return get_settings().max_upload_mb * 1024 * 1024


def request_limit_bytes() -> int:
    """Largest multipart request accepted: the per-file limit x files per upload, plus form fields."""
    return max_bytes() * MAX_FILES_PER_UPLOAD + 256 * 1024


def human_size(n: int | None) -> str:
    n = n or 0
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.1f} MB"


def clean_filename(raw: str | None) -> str:
    """The name users see: no folders, no control characters, at most 255 characters, extension kept."""
    name = unicodedata.normalize("NFC", raw or "").replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(ch for ch in name if unicodedata.category(ch)[0] != "C").strip().strip(".")
    stem, dot, ext = name.rpartition(".")
    if dot and len(name) > 255:
        name = stem[: 255 - len(ext) - 1] + "." + ext
    return name[:255]


def blob_safe(name: str) -> str:
    """ASCII-only version of the name for the blob path (the real name is kept in PostgreSQL)."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    stem, dot, ext = ascii_name.rpartition(".")
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", stem if dot else ascii_name).strip("_")[:80] or "file"
    return f"{stem}.{ext.lower()}" if dot else stem


def validate(raw_name: str | None, data: bytes) -> Incoming:
    name = clean_filename(raw_name)
    shown = name or "The file"
    if not name:
        raise AttachmentError("The file has no name. Rename it and try again.")
    ext = ("." + name.rsplit(".", 1)[-1].lower()) if "." in name else ""
    if ext not in ALLOWED_TYPES:
        raise AttachmentError(f"{shown}: this file type is not allowed. Allowed types: {ALLOWED_LABEL}.")
    limit = max_bytes()
    if len(data) > limit:
        raise AttachmentError(f"{shown} is larger than {get_settings().max_upload_mb} MB.")
    if not data:
        raise AttachmentError(f"{shown} is empty.")
    if ext in _MAGIC and not data.startswith(_MAGIC[ext]):
        raise AttachmentError(f"{shown} does not look like a real {ext[1:].upper()} file. "
                              f"Check the file and try again.")
    if ext in _TEXT and not data.startswith(_UTF16_BOMS) and b"\x00" in data:
        raise AttachmentError(f"{shown} is not a plain text file.")
    return Incoming(name, data, ALLOWED_TYPES[ext], hashlib.sha256(data).hexdigest())


def read_uploads(uploads) -> list[Incoming]:
    """Reads and validates the chosen files. Raises one AttachmentError listing every problem."""
    chosen = [u for u in uploads or [] if getattr(u, "filename", None)]  # an empty file input arrives as ""
    if len(chosen) > MAX_FILES_PER_UPLOAD:
        raise AttachmentError(f"You can attach up to {MAX_FILES_PER_UPLOAD} files at a time.")
    items, problems = [], []
    for upload in chosen:
        data = upload.file.read(max_bytes() + 1)  # never more than the limit + 1 byte in memory
        try:
            items.append(validate(upload.filename, data))
        except AttachmentError as exc:
            problems.append(exc.message)
    if problems:
        raise AttachmentError(" ".join(problems))
    return items


def attach(db: Session, p: Principal, t: Ticket, item: Incoming) -> TicketAttachment:
    """Upload one validated file and commit its metadata. Commits the session."""
    if not perm.can_upload(db, p, t):
        raise AttachmentError(f"{t.number} is closed, so files can no longer be added.")
    attachment_id = uuid.uuid4()
    blob_name = f"tickets/{t.number}/{attachment_id}/{blob_safe(item.filename)}"
    store = get_store()
    store.upload(blob_name, item.data, item.content_type, item.filename)  # StorageUnavailable -> nothing saved
    try:
        att = TicketAttachment(id=attachment_id, ticket_id=t.id, blob_name=blob_name,
                               original_filename=item.filename, content_type=item.content_type,
                               size_bytes=item.size, sha256=item.sha256, status="active", uploaded_by_id=p.id)
        db.add(att)
        _history(db, t, p.user, "attachment", None, None, f"{item.filename} ({human_size(item.size)})")
        title = f"{t.number}: new attachment"
        body = f"{p.user.display_name} attached {item.filename}."
        if t.requester_id == p.id:
            _notify(db, t.assigned_to_id, t, "attachment", title, body, skip=p.id)
        else:
            _notify(db, t.requester_id, t, "attachment", title, body, skip=p.id)
        db.commit()
    except Exception:
        db.rollback()
        try:
            store.delete(blob_name)
        except StorageUnavailable:
            log.error("Metadata commit failed and the uploaded blob could not be removed: %s", blob_name)
        raise
    log.info("Attachment stored: ticket=%s attachment=%s size=%s", t.number, attachment_id, item.size)
    return att


@dataclass
class UploadResult:
    added: list[str]
    failed: list[str]
    storage_down: bool = False


def attach_all(db: Session, p: Principal, t: Ticket, items: list[Incoming]) -> UploadResult:
    """Attach each file; stops at the first storage failure (no point waiting on the rest)."""
    result = UploadResult([], [])
    for i, item in enumerate(items):
        try:
            attach(db, p, t, item)
            result.added.append(item.filename)
        except StorageUnavailable:
            result.storage_down = True
            result.failed += [x.filename for x in items[i:]]
            break
    return result


def describe(result: UploadResult) -> tuple[str, str]:
    """Flash message + category for an upload result."""
    parts = []
    if result.added:
        parts.append(f"Attached {', '.join(result.added)}.")
    if result.failed:
        parts.append(f"Not attached: {', '.join(result.failed)}. File storage is not responding, so nothing "
                     "was saved for {}. Please try again in a few minutes.".format(
                         "that file" if len(result.failed) == 1 else "those files"))
    category = "success" if not result.failed else ("warning" if result.added else "error")
    return " ".join(parts), category


def for_download(db: Session, p: Principal, attachment_id: str) -> tuple[TicketAttachment, Ticket] | None:
    """The attachment and its ticket if this user may download it, else None (caller answers 404)."""
    try:
        key = uuid.UUID(str(attachment_id))
    except ValueError:
        return None
    att = db.get(TicketAttachment, key)
    if att is None:
        return None
    ticket = db.get(Ticket, att.ticket_id)
    if ticket is None or not perm.can_download(db, p, ticket, att):
        return None
    return att, ticket


def active_for(db: Session, ticket: Ticket) -> list[TicketAttachment]:
    return list(db.scalars(select(TicketAttachment)
                           .where(TicketAttachment.ticket_id == ticket.id, TicketAttachment.status == "active")
                           .order_by(TicketAttachment.uploaded_at.desc())).unique())
