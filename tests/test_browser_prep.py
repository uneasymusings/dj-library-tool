"""Local browser tools share the library's permission and revision checks."""

from types import SimpleNamespace

from djlib.interfaces import service


def test_picker_is_authenticated_and_does_not_authorize_a_root(library_http, monkeypatch):
    before = library_http.get("/roots").json()
    assert library_http.post("/ui/folder", headers={"Authorization": ""}).status_code == 401
    monkeypatch.setattr(service, "sys", SimpleNamespace(platform="darwin"))
    reply = SimpleNamespace(returncode=0, stdout="/DJ Music\n")
    monkeypatch.setattr(service.subprocess, "run", lambda *a, **kw: reply)
    assert library_http.post("/ui/folder").json()["result"] == {"path": "/DJ Music"}
    reply.returncode = 1
    reply.stderr = "User canceled. (-128)"
    assert library_http.post("/ui/folder").json()["result"] == {"path": None}
    assert library_http.get("/roots").json()["result"] == before["result"]
