"""File attachments: upload handling shared by the portal and agent consoles, and the one
download route. The container is private; files are streamed through here after a permission check."""
import logging
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse, StreamingResponse
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Ticket
from ..security import permissions as perm
from ..security.permissions import require_login
from ..security.session import Principal
from ..services import attachments as svc
from ..services.audit import audit_now
from ..storage import BlobMissing, StorageUnavailable, get_store
from ..templating import flash, render

log = logging.getLogger("sdl.attachments")
router = APIRouter()

STORAGE_DOWN = ("File storage is not responding right now, so the file cannot be downloaded. "
                "Please try again in a few minutes. If it keeps happening, contact the service desk.")


def upload_rules() -> dict:
    """What the upload forms tell the user (and what app.js checks before sending)."""
    return {"max_upload_mb": svc.max_bytes() // (1024 * 1024), "max_upload_bytes": svc.max_bytes(),
            "max_files": svc.MAX_FILES_PER_UPLOAD, "allowed_label": svc.ALLOWED_LABEL,
            "accept": ",".join(svc.ALLOWED_TYPES)}


def handle_upload(request: Request, db: Session, p: Principal, t: Ticket, uploads, back_url: str):
    """POST handler body for /portal|agent/tickets/{n}/attachments. Always redirects back to the ticket."""
    if not perm.can_upload(db, p, t):
        flash(request, f"{t.number} is closed, so files can no longer be added.", "error")
        return RedirectResponse(back_url, status_code=303)
    try:
        items = svc.read_uploads(uploads)
    except svc.AttachmentError as exc:
        flash(request, f"Nothing was uploaded. {exc.message}", "error")
        return RedirectResponse(back_url, status_code=303)
    if not items:
        flash(request, "Choose a file to attach first.", "info")
        return RedirectResponse(back_url, status_code=303)
    message, category = svc.describe(svc.attach_all(db, p, t, items))
    flash(request, message, category)
    return RedirectResponse(back_url, status_code=303)


def content_disposition(filename: str) -> str:
    fallback = "".join(c if c.isascii() and c.isprintable() and c not in '"\\;' else "_" for c in filename) or "file"
    return f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename, safe='')}"


@router.get("/attachments/{attachment_id}")
def download(attachment_id: str, request: Request, p: Principal = Depends(require_login),
             db: Session = Depends(get_db)):
    found = svc.for_download(db, p, attachment_id)
    if found is None:
        # 404 (not 403) so nobody can probe which attachment IDs exist; the attempt is audited.
        audit_now(db, "permission.denied", "denied", request=request, actor_id=p.id,
                  actor_username=p.user.username, target_type="attachment", target_id=attachment_id[:64],
                  detail={"action": "download"})
        raise HTTPException(status_code=404)
    att, ticket = found
    try:
        size, chunks = get_store().open(att.blob_name)
    except BlobMissing:
        log.error("Attachment %s on %s has metadata but no blob", att.id, ticket.number)
        raise HTTPException(status_code=404, detail=f"{att.original_filename} is no longer available in file "
                                                    "storage. Ask the service desk to attach it again.") from None
    except StorageUnavailable:
        return render(request, "errors/error.html", status_code=503, title="File storage unavailable",
                      message=STORAGE_DOWN)
    log.info("Attachment downloaded: ticket=%s attachment=%s", ticket.number, att.id)
    return StreamingResponse(chunks, media_type=att.content_type, headers={
        "Content-Disposition": content_disposition(att.original_filename),
        "Content-Length": str(size),
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
    })
