"""Phase 4 attachments through the real web routes and PostgreSQL, with Blob Storage replaced by an
in-memory store (tests/conftest.py MemoryStore). The Azure SDK path itself is tested against Azurite
in test_blob_azurite.py. Neither touches your real storage account."""
import re
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.db import session_factory
from app.models import Notification, Ticket, TicketAttachment, TicketHistory
from app.services import attachments as svc
from tests.conftest import audit_rows, csrf_from
from tests.test_tickets import agent_post, get_ticket, ids, portal_post, raise_ticket

PNG = b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 4
PDF = b"%PDF-1.7\n" + b"x" * 2000 + b"\n%%EOF"
TXT = "Error 0x80070005 at 09:14\nVPN tunnel closed\n".encode()


# --- validation (no database) --------------------------------------------------------------
@pytest.mark.parametrize("name,data", [
    ("screen.png", PNG), ("photo.JPG", b"\xff\xd8\xff\xe0" + b"j" * 50), ("anim.gif", b"GIF89a" + b"g" * 10),
    ("report.pdf", PDF), ("notes.txt", TXT), ("vpn.log", TXT), ("users.csv", b"name,dept\nali,finance\n"),
    ("form.docx", b"PK\x03\x04" + b"d" * 40), ("sheet.xlsx", b"PK\x03\x04" + b"s" * 40),
    ("windows-export.log", b"\xff\xfeE\x00r\x00r\x00"),  # UTF-16 with BOM is still text
])
def test_allowed_files_pass(name, data):
    item = svc.validate(name, data)
    assert item.filename == name and item.size == len(data) and len(item.sha256) == 64


@pytest.mark.parametrize("name,data,message", [
    ("setup.exe", b"MZ" + b"x" * 100, "file type is not allowed"),
    ("page.html", b"<html><script>alert(1)</script>", "file type is not allowed"),
    ("image.svg", b"<svg onload=alert(1)>", "file type is not allowed"),
    ("noextension", b"data", "file type is not allowed"),
    ("fake.png", b"MZ\x90\x00 this is an exe renamed", "does not look like a real PNG"),
    ("fake.pdf", PNG, "does not look like a real PDF"),
    ("binary.txt", b"abc\x00\x01\x02", "not a plain text file"),
    ("empty.png", b"", "is empty"),
    ("", PNG, "has no name"),
])
def test_bad_files_rejected(name, data, message):
    with pytest.raises(svc.AttachmentError, match=message):
        svc.validate(name, data)


def test_size_limit_follows_max_upload_mb(fresh_settings):
    fresh_settings(MAX_UPLOAD_MB="1")
    svc.validate("ok.pdf", b"%PDF-" + b"x" * (1024 * 1024 - 5))
    with pytest.raises(svc.AttachmentError, match="larger than 1 MB"):
        svc.validate("big.pdf", b"%PDF-" + b"x" * (1024 * 1024))


def test_filenames_are_cleaned():
    assert svc.clean_filename("C:\\Users\\ali\\Desktop\\..\\error.png") == "error.png"
    assert svc.clean_filename("../../etc/passwd.txt") == "passwd.txt"
    assert svc.clean_filename("bad\x00name\x1b.png") == "badname.png"
    long = svc.clean_filename("a" * 400 + ".pdf")
    assert len(long) == 255 and long.endswith(".pdf")
    assert svc.blob_safe("Résumé (final) v2.PDF") == "Resume_final_v2.pdf"
    assert svc.blob_safe("截图.png") == "file.png"


def test_too_many_files_at_once():
    class U:
        def __init__(self, n):
            self.filename = n
            import io
            self.file = io.BytesIO(PNG)

    with pytest.raises(svc.AttachmentError, match="up to 5 files"):
        svc.read_uploads([U(f"{i}.png") for i in range(6)])
    assert len(svc.read_uploads([U("a.png"), U("b.png")])) == 2


# --- helpers -------------------------------------------------------------------------------
def upload(client, path: str, *files, csrf: str | None = None):
    token = csrf if csrf is not None else csrf_from(client, path)
    r = client.post(f"{path}/attachments", data={"csrf_token": token},
                    files=[("files", f) for f in files], follow_redirects=False)
    return r


def flashes(client, path: str) -> str:
    return " ".join(m for _, m in re.findall(r'class="flash flash-(\w+)"[^>]*><span>([^<]*)', client.get(path).text))


def rows(number: str) -> list[TicketAttachment]:
    with session_factory()() as s:
        t = s.scalar(select(Ticket).where(Ticket.number == number))
        return list(s.scalars(select(TicketAttachment).where(TicketAttachment.ticket_id == t.id)).unique())


def attachment_history(number: str) -> list[str]:
    with session_factory()() as s:
        t = s.scalar(select(Ticket).where(Ticket.number == number))
        return list(s.scalars(select(TicketHistory.new_value).where(TicketHistory.ticket_id == t.id,
                                                                    TicketHistory.action == "attachment")
                              .order_by(TicketHistory.created_at, TicketHistory.id)))


# --- upload and download through the web routes -------------------------------------------
@pytest.mark.needs_db
def test_employee_upload_and_download_own_ticket(login_dev, memory_store):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="Printer error screenshot")
    agent_post(bilal, number, action="assign_me")
    page = f"/portal/tickets/{number}"

    r = upload(ali, page, ("error screen.png", PNG, "image/png"), ("vpn.log", TXT, "text/plain"))
    assert r.status_code == 303 and r.headers["location"] == page
    assert "Attached error screen.png, vpn.log." in flashes(ali, page)

    atts = sorted(rows(number), key=lambda a: a.original_filename)
    assert [(a.original_filename, a.size_bytes, a.status) for a in atts] == \
        [("error screen.png", len(PNG), "active"), ("vpn.log", len(TXT), "active")]
    png = atts[0]
    assert re.fullmatch(rf"tickets/{number}/{png.id}/error_screen\.png", png.blob_name)
    assert png.content_type == "image/png" and png.sha256 == svc.validate("x.png", PNG).sha256
    assert png.uploaded_by_id is not None
    assert memory_store.blobs[png.blob_name]["data"] == PNG  # the file itself lives only in Blob Storage

    html = ali.get(page).text  # name, size, uploader, timestamp, download link
    assert f'href="/attachments/{png.id}"' in html and "error screen.png" in html
    assert "1.0 KB" in html and "Ali Khan" in html and "Attachments (2)" in html
    assert "Attachment added: error screen.png (1.0 KB)" in html

    d = ali.get(f"/attachments/{png.id}")
    assert d.status_code == 200 and d.content == PNG
    assert d.headers["content-type"] == "image/png"
    assert d.headers["content-disposition"] == \
        "attachment; filename=\"error screen.png\"; filename*=UTF-8''error%20screen.png"
    assert d.headers["cache-control"] == "private, no-store" and d.headers["x-content-type-options"] == "nosniff"
    assert ali.get(f"/attachments/{atts[1].id}").content == TXT

    assert attachment_history(number) == ["error screen.png (1.0 KB)", f"vpn.log ({svc.human_size(len(TXT))})"]
    with session_factory()() as s:  # the assigned engineer is told
        t = get_ticket(number)
        assert s.scalar(select(func.count()).select_from(Notification).where(
            Notification.ticket_id == t.id, Notification.event_type == "attachment",
            Notification.user_id == t.assigned_to_id)) == 2


@pytest.mark.needs_db
def test_agent_upload_and_download(login_dev, memory_store):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali, title="Need the VPN guide")
    ali_upload = upload(ali, f"/portal/tickets/{number}", ("from-ali.pdf", PDF, "application/pdf"))
    assert ali_upload.status_code == 303

    r = upload(bilal, f"/agent/tickets/{number}", ("vpn-guide.pdf", PDF, "application/pdf"))
    assert r.status_code == 303 and r.headers["location"] == f"/agent/tickets/{number}"
    by_name = {a.original_filename: a for a in rows(number)}
    assert set(by_name) == {"from-ali.pdf", "vpn-guide.pdf"}

    assert bilal.get(f"/attachments/{by_name['from-ali.pdf'].id}").content == PDF  # agent reads employee's file
    assert ali.get(f"/attachments/{by_name['vpn-guide.pdf'].id}").content == PDF  # requester reads agent's file
    html = bilal.get(f"/agent/tickets/{number}").text
    assert "Bilal IT" in html and "Ali Khan" in html and "Attachments (2)" in html
    with session_factory()() as s:
        t = get_ticket(number)
        assert s.scalar(select(func.count()).select_from(Notification).where(
            Notification.ticket_id == t.id, Notification.event_type == "attachment",
            Notification.user_id == t.requester_id)) == 1


@pytest.mark.needs_db
def test_employees_cannot_reach_other_employees_attachments(login_dev, memory_store):
    ali, sara = login_dev("ali"), login_dev("sara")
    number = raise_ticket(ali, title="Payslip PDF will not open")
    upload(ali, f"/portal/tickets/{number}", ("payslip.pdf", PDF, "application/pdf"))
    att = rows(number)[0]

    r = sara.get(f"/attachments/{att.id}")
    assert r.status_code == 404 and PDF not in r.content
    denied = audit_rows("permission.denied", target_type="attachment", target_id=str(att.id))
    assert denied and denied[-1].detail["action"] == "download"

    token = csrf_from(sara, "/portal/new")
    r = upload(sara, f"/portal/tickets/{number}", ("sneaky.png", PNG, "image/png"), csrf=token)
    assert r.status_code == 404
    assert len(rows(number)) == 1 and len(memory_store.blobs) == 1
    r = upload(sara, f"/agent/tickets/{number}", ("sneaky.png", PNG, "image/png"), csrf=token)
    assert r.status_code == 404  # V2: the agent workspace isn't mounted on the employee site
    assert sara.get("/attachments/not-a-uuid").status_code == 404
    assert sara.get("/attachments/00000000-0000-0000-0000-000000000000").status_code == 404


@pytest.mark.needs_db
def test_signed_out_and_csrf(login_dev, client, memory_store):
    ali = login_dev("ali")
    number = raise_ticket(ali)
    upload(ali, f"/portal/tickets/{number}", ("a.png", PNG, "image/png"))
    att = rows(number)[0]
    r = client.get(f"/attachments/{att.id}", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/login")
    r = upload(ali, f"/portal/tickets/{number}", ("b.png", PNG, "image/png"), csrf="wrong")
    assert r.status_code == 403 and len(rows(number)) == 1


@pytest.mark.needs_db
def test_invalid_upload_saves_nothing(login_dev, memory_store):
    ali = login_dev("ali")
    number = raise_ticket(ali)
    page = f"/portal/tickets/{number}"
    upload(ali, page, ("ok.png", PNG, "image/png"), ("tool.exe", b"MZ" * 10, "application/octet-stream"))
    message = flashes(ali, page)
    assert "Nothing was uploaded. tool.exe: this file type is not allowed." in message
    assert rows(number) == [] and memory_store.blobs == {}
    r = upload(ali, page, ("", b"", "application/octet-stream"))  # nothing chosen
    assert r.status_code == 303 and "Choose a file to attach first." in flashes(ali, page)


@pytest.mark.needs_db
def test_storage_outage_leaves_no_broken_records(login_dev, memory_store):
    ali = login_dev("ali")
    number = raise_ticket(ali)
    page = f"/portal/tickets/{number}"
    upload(ali, page, ("before.png", PNG, "image/png"))
    memory_store.down = True

    r = upload(ali, page, ("during.png", PNG, "image/png"), ("also.pdf", PDF, "application/pdf"))
    assert r.status_code == 303
    message = flashes(ali, page)
    assert "Not attached: during.png, also.pdf. File storage is not responding" in message
    assert [a.original_filename for a in rows(number)] == ["before.png"]
    assert attachment_history(number) == ["before.png (1.0 KB)"]

    r = ali.get(f"/attachments/{rows(number)[0].id}")
    assert r.status_code == 503 and "File storage is not responding right now" in r.text
    assert "Traceback" not in r.text
    assert "Attachments (1)" in ali.get(page).text  # the ticket page still works without storage


@pytest.mark.needs_db
def test_database_failure_after_upload_removes_the_blob(login_dev, memory_store, monkeypatch):
    ali = login_dev("ali")
    number = raise_ticket(ali)

    def broken(*a, **kw):
        raise RuntimeError("simulated database failure")

    monkeypatch.setattr(svc, "_history", broken)
    r = upload(ali, f"/portal/tickets/{number}", ("x.png", PNG, "image/png"))
    assert r.status_code == 500 and "Something went wrong" in r.text
    assert rows(number) == [] and memory_store.blobs == {}  # uploaded blob was deleted again


@pytest.mark.needs_db
def test_missing_blob_gives_friendly_404(login_dev, memory_store):
    ali = login_dev("ali")
    number = raise_ticket(ali)
    upload(ali, f"/portal/tickets/{number}", ("gone.png", PNG, "image/png"))
    memory_store.blobs.clear()
    r = ali.get(f"/attachments/{rows(number)[0].id}")
    assert r.status_code == 404 and "gone.png is no longer available in file storage" in r.text


@pytest.mark.needs_db
def test_closed_ticket_is_read_only_for_files(login_dev, memory_store):
    ali, bilal = login_dev("ali"), login_dev("bilal")
    number = raise_ticket(ali)
    upload(ali, f"/portal/tickets/{number}", ("keep.png", PNG, "image/png"))
    portal_post(ali, number, "close")  # requester cancels the new ticket -> Closed
    assert get_ticket(number).status == "closed"

    for client, page in ((ali, f"/portal/tickets/{number}"), (bilal, f"/agent/tickets/{number}")):
        html = client.get(page).text
        assert "so files can no longer be added" in html and 'type="file"' not in html
        r = upload(client, page, ("late.png", PNG, "image/png"))
        assert r.status_code == 303 and "is closed, so files can no longer be added" in flashes(client, page)
        assert client.get(f"/attachments/{rows(number)[0].id}").content == PNG
    assert len(rows(number)) == 1


@pytest.mark.needs_db
def test_new_ticket_with_attachments(login_dev, memory_store):
    ali = login_dev("ali")
    form = {"type": "incident", "description": "Screenshot attached", "category_id": ids(cat="Network / VPN")["cat"],
            "priority": "3"}

    def submit(title, *files):
        token = csrf_from(ali, "/portal/new")
        return ali.post("/portal/new", data={"csrf_token": token, "title": title, **form},
                        files=[("files", f) for f in files], follow_redirects=False)

    r = submit("Teams crashes on start", ("crash.png", PNG, "image/png"), ("teams.log", TXT, "text/plain"))
    assert r.status_code == 303
    number = r.headers["location"].rsplit("/", 1)[1]
    assert sorted(a.original_filename for a in rows(number)) == ["crash.png", "teams.log"]
    assert "Attached crash.png, teams.log." in flashes(ali, f"/portal/tickets/{number}")

    r = submit("Bad attachment ticket", ("virus.exe", b"MZ", "application/octet-stream"))
    assert r.status_code == 400 and "virus.exe: this file type is not allowed" in r.text
    assert "Bad attachment ticket" in r.text  # the form keeps what was typed
    with session_factory()() as s:
        assert s.scalar(select(func.count()).select_from(Ticket).where(Ticket.title == "Bad attachment ticket")) == 0

    memory_store.down = True  # storage down: the ticket is still raised, the user is told about the file
    r = submit("Ticket while storage is down", ("crash.png", PNG, "image/png"))
    assert r.status_code == 303
    number = r.headers["location"].rsplit("/", 1)[1]
    message = flashes(ali, f"/portal/tickets/{number}")
    assert f"{number} created" in message and "Not attached: crash.png" in message
    assert rows(number) == []

    r = submit("No files at all", ("", b"", "application/octet-stream"))
    assert r.status_code == 303


@pytest.mark.needs_db
def test_oversized_request_is_refused_before_parsing(login_dev, memory_store, fresh_settings):
    ali = login_dev("ali")
    number = raise_ticket(ali)
    fresh_settings(MAX_UPLOAD_MB="1")
    token = csrf_from(ali, f"/portal/tickets/{number}")
    big = b"%PDF-" + b"x" * (6 * 1024 * 1024)  # > 1 MB x 5 files + form allowance
    r = ali.post(f"/portal/tickets/{number}/attachments", data={"csrf_token": token},
                 files=[("files", ("huge.pdf", big, "application/pdf"))], follow_redirects=False)
    assert r.status_code == 413 and "Each file can be up to 1 MB" in r.text
    r = upload(ali, f"/portal/tickets/{number}", ("medium.pdf", b"%PDF-" + b"x" * (2 * 1024 * 1024), "application/pdf"))
    assert r.status_code == 303 and "medium.pdf is larger than 1 MB" in flashes(ali, f"/portal/tickets/{number}")
    assert rows(number) == [] and memory_store.blobs == {}


@pytest.mark.needs_db
def test_file_names_are_escaped_in_pages(login_dev, memory_store):
    ali = login_dev("ali")
    number = raise_ticket(ali)
    upload(ali, f"/portal/tickets/{number}", ('<img src=x onerror="alert(1)">.png', PNG, "image/png"))
    html = ali.get(f"/portal/tickets/{number}").text
    assert '<img src=x onerror' not in html and "&lt;img src=x onerror=" in html
    att = rows(number)[0]
    assert ali.get(f"/attachments/{att.id}").headers["content-disposition"].startswith('attachment; filename="')


@pytest.mark.needs_db
def test_cli_reports_orphans_and_missing_blobs(login_dev, memory_store, capsys):
    from app import cli

    ali = login_dev("ali")
    number = raise_ticket(ali)
    upload(ali, f"/portal/tickets/{number}", ("real.png", PNG, "image/png"))
    real = rows(number)[0]
    memory_store.blobs["tickets/INC999999/orphan/old.png"] = {"data": b"x", "content_type": "image/png",
                                                              "filename": "old.png",
                                                              "last_modified": memory_store._now() - timedelta(hours=2)}
    memory_store.blobs["tickets/INC999999/inflight/new.png"] = {"data": b"x", "content_type": "image/png",
                                                                "filename": "new.png",
                                                                "last_modified": memory_store._now()}
    with session_factory()() as s:  # rows created by other tests in this run get a stand-in blob
        for name in s.scalars(select(TicketAttachment.blob_name).where(TicketAttachment.status == "active")):
            memory_store.blobs.setdefault(name, {"data": b"-", "content_type": "x", "filename": "x",
                                                 "last_modified": memory_store._now()})
    assert cli.main(["attachments"]) == 0
    out = capsys.readouterr().out
    assert "blobs with no row (older than 1 hour): 1" in out and "orphan/old.png" in out
    assert "inflight/new.png" not in out  # might be an upload in progress
    assert cli.main(["attachments", "--delete-orphans"]) == 0
    assert "tickets/INC999999/orphan/old.png" not in memory_store.blobs and real.blob_name in memory_store.blobs

    del memory_store.blobs[real.blob_name]
    assert cli.main(["attachments"]) == 1
    assert "active rows whose blob is missing: 1" in capsys.readouterr().out
