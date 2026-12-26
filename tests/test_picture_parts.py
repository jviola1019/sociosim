"""The drawing parts: downloaded when asked, checked before use, removed without a trace."""

import functools
import hashlib
import io
import re
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from socio_sim.pictures import parts as parts_module
from socio_sim.pictures.parts import Installer, Part, load_parts


def zipped(**files) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, content in files.items():
            z.writestr(name.replace("__", "/"), content)
    return out.getvalue()


MODEL = bytes(range(256)) * 400                  # 102,400 bytes
FILES = {"/program.zip": zipped(draw=b"the program", LICENSE=b"MIT"), "/model.bin": MODEL,
         "/reader.whl": zipped(pkg__models__small=b"reads", pkg__code=b"not needed")}


class Files:
    """A download server. `cut` sends only so many bytes of a file; `wait` holds one back."""

    def __init__(self):
        self.asked, self.content, self.cut, self.moved = [], dict(FILES), {}, {}
        self.ranges, self.wait, self.waiting = True, {}, threading.Event()
        files = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                files.asked.append((self.path, self.headers.get("Range")))
                if to := files.moved.get(self.path):
                    self.send_response(302)
                    self.send_header("Location", to)
                    self.end_headers()
                    return
                body = files.content.get(self.path)
                if body is None:
                    self.send_error(404)
                    return
                start = 0
                if files.ranges and (asked := self.headers.get("Range")):
                    start = int(asked.removeprefix("bytes=").removesuffix("-"))
                    self.send_response(206)
                else:
                    self.send_response(200)
                self.send_header("Content-Length", str(len(body) - start))
                self.end_headers()
                self.wfile.write(body[start:files.cut.pop(self.path, None)])
                if self.path in files.wait:
                    self.wfile.flush()
                    files.waiting.set()
                    files.wait[self.path].wait(10)

            def log_message(self, *args):
                pass
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def part(self, path, to, what="Program", **more) -> Part:
        body = self.content[path]
        return Part(what=what, name=path[1:], license="MIT", source="https://example.org", url=self.base + path,
                    sha256=hashlib.sha256(body).hexdigest(), bytes=len(body), disk=len(body), to=to, **more)

    def parts(self) -> list[Part]:
        return [self.part("/program.zip", "program/"), self.part("/model.bin", "model.bin", "Model"),
                self.part("/reader.whl", "reader/", "Reader", keep=["pkg/models/small"])]


@pytest.fixture
def files():
    files = Files()
    yield files
    for event in files.wait.values():
        event.set()
    files.server.shutdown()
    files.server.server_close()


@pytest.fixture(autouse=True)
def able(monkeypatch):
    """A computer that can draw, whatever the tests run on."""
    monkeypatch.setattr(parts_module, "graphics_card", lambda: ("GeForce RTX 3070", 8192))
    monkeypatch.setattr(parts_module.platform, "system", lambda: "Windows")


@pytest.fixture
def installer(files, tmp_path):
    return Installer(tmp_path / "parts", files.parts(), only=files.base)


def install(installer):
    installer.start()
    installer.wait()
    return installer.state()


def test_install_checks_unpacks_and_reports_every_byte(installer, files):
    before = installer.state()
    assert (before.status, before.done_bytes) == ("none", 0) and not files.asked
    state = install(installer)
    assert state.status == "ready" and state.error is None
    assert state.done_bytes == state.download_bytes == sum(map(len, FILES.values()))
    assert [p.there for p in state.parts] == [True, True, True]
    folder = installer.folder
    assert (folder / "program" / "draw").read_bytes() == b"the program"
    assert (folder / "model.bin").read_bytes() == MODEL
    assert [p.name for p in (folder / "reader").iterdir()] == ["small"]
    assert not list(folder.rglob("*.part")) and not list(folder.rglob("*.zip"))
    asked = len(files.asked)
    assert install(installer).status == "ready" and len(files.asked) == asked       # nothing twice


def test_a_row_names_what_it_is_made_of(files, tmp_path):
    parts = [files.part("/program.zip", "program/"), files.part("/model.bin", "program.bin")]
    [row] = Installer(tmp_path, parts, only=files.base).state().parts
    assert (row.what, row.made_of) == ("Program", "program.zip (MIT license), model.bin (MIT license)")
    assert row.bytes == len(FILES["/program.zip"]) + len(MODEL)


def test_a_cut_connection_is_taken_up_where_it_stopped(installer, files):
    files.cut["/model.bin"] = 700
    state = install(installer)
    assert state.status == "none" and "connection" in state.error
    assert state.done_bytes == len(FILES["/program.zip"]) + 700
    state = install(installer)
    assert state.status == "ready" and state.error is None
    assert ("/model.bin", "bytes=700-") in files.asked


def test_a_server_that_cannot_continue_starts_the_file_over(installer, files):
    files.ranges = False
    files.cut["/model.bin"] = 700
    install(installer)
    assert install(installer).status == "ready"


def test_a_damaged_file_is_never_kept(installer, files):
    files.content["/model.bin"] = MODEL[:-1] + b"?"
    state = install(installer)
    assert state.status == "none" and "model.bin arrived damaged" in state.error
    assert not (installer.folder / "model.bin").exists() and not list(installer.folder.rglob("*.part"))
    files.content["/model.bin"] = MODEL
    assert install(installer).status == "ready"


def test_a_longer_file_than_promised_is_damaged_too(installer, files):
    files.content["/model.bin"] = MODEL * 3
    assert "arrived damaged" in install(installer).error
    assert not list(installer.folder.rglob("*.part"))


def test_stop_keeps_what_is_complete(installer, files):
    files.cut["/model.bin"], files.wait["/model.bin"] = 700, threading.Event()
    installer.start()
    assert files.waiting.wait(10)
    assert installer.state().status == "installing"
    installer.stop()
    files.wait.pop("/model.bin").set()
    installer.wait()
    state = installer.state()
    assert (state.status, state.error) == ("none", None)
    assert [p.there for p in state.parts] == [True, False, False]
    assert install(installer).status == "ready"
    assert [path for path, _ in files.asked].count("/program.zip") == 1


def test_a_file_that_is_already_there_is_checked_and_kept(installer, files):
    installer.folder.mkdir()
    (installer.folder / "model.bin").write_bytes(MODEL)
    assert install(installer).status == "ready"
    assert "/model.bin" not in [path for path, _ in files.asked]


def test_a_part_somebody_deleted_is_missing_again(installer):
    install(installer)
    (installer.folder / "program" / "draw").unlink()
    assert installer.state().status == "none"
    assert install(installer).status == "ready"


def test_a_full_disk_says_so_before_the_first_byte(installer, files, monkeypatch):
    usage = functools.partial(parts_module.shutil._ntuple_diskusage, 10**12, 10**12)
    monkeypatch.setattr(parts_module.shutil, "disk_usage", lambda path: usage(1_500_000_000))
    state = install(installer)
    assert state.status == "none" and not files.asked
    assert state.why_not == state.error == "Drawing needs 2.0 GB of free disk space. This disk has 1.5 GB."


def test_a_disk_that_fills_up_on_the_way_says_so(installer, monkeypatch):
    def full(*args):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(parts_module, "_unpack", full)
    assert install(installer).error == "The disk is full. Make some room and try again."


@pytest.mark.parametrize("system, card, why", [
    ("Linux", ("GeForce RTX 3070", 8192), "SocioSim can draw pictures only on Windows for now."),
    ("Windows", None, "SocioSim found no NVIDIA graphics card. Drawing needs one with 8 GB of memory."),
    ("Windows", ("GeForce GTX 1060", 6144), "GeForce GTX 1060 has 6 GB of memory. Drawing needs 8 GB.")])
def test_a_computer_that_cannot_draw_says_why(installer, files, monkeypatch, system, card, why):
    monkeypatch.setattr(parts_module.platform, "system", lambda: system)
    monkeypatch.setattr(parts_module, "graphics_card", lambda: card)
    state = install(installer)
    assert (state.why_not, state.error, state.status) == (why, why, "none") and not files.asked


def test_remove_deletes_only_the_parts(installer, tmp_path):
    install(installer)
    (tmp_path / "sociosim.db").write_text("plans")
    (installer.folder / "mine.txt").write_text("somebody's own file")
    installer.remove()
    assert installer.state().status == "none"
    assert [str(p.relative_to(tmp_path)) for p in sorted(tmp_path.rglob("*")) if p.is_file()] == [
        str((installer.folder / "mine.txt").relative_to(tmp_path)), "sociosim.db"]
    (installer.folder / "mine.txt").unlink()
    install(installer)
    installer.remove()
    assert not installer.folder.exists()


def test_remove_while_downloading_stops_first(installer, files):
    files.cut["/model.bin"], files.wait["/model.bin"] = 700, threading.Event()
    installer.start()
    assert files.waiting.wait(10)
    threading.Timer(0.2, files.wait["/model.bin"].set).start()
    installer.remove()
    assert installer.state().status == "none" and not installer.folder.exists()


def test_a_redirect_to_another_kind_of_address_is_refused(installer, files):
    files.moved["/model.bin"] = files.base.replace("127.0.0.1", "localhost") + "/model.bin"
    state = install(installer)
    assert "connection" in state.error
    assert [path for path, _ in files.asked].count("/model.bin") == 1


def test_the_parts_for_scenes_come_and_go_on_their_own(files, tmp_path):
    pictures = Installer(tmp_path / "parts", files.parts()[:2], only=files.base)
    scenes = Installer(tmp_path / "parts", files.parts()[2:], only=files.base)
    assert install(pictures).status == "ready" and scenes.state().status == "none"
    assert install(scenes).status == "ready"
    scenes.remove()
    assert (pictures.state().status, scenes.state().status) == ("ready", "none")
    install(scenes)
    pictures.remove()
    assert (pictures.state().status, scenes.state().status) == ("none", "ready")
    scenes.remove()
    assert not (tmp_path / "parts").exists()


def test_every_part_has_a_pinned_address_a_checksum_and_a_known_license():
    parts, scenes = load_parts(), load_parts(photos=True)
    for p in (*parts, *scenes):
        assert p.url.startswith("https://") and p.source.startswith("https://")
        assert re.fullmatch("[0-9a-f]{64}", p.sha256)
        assert p.license in {"MIT", "Apache 2.0", "NVIDIA CUDA"}
        # An address that names a version, so its file does not change.
        assert re.search(r"/resolve/[0-9a-f]{40}/|/releases/download/master-1300-43c763e/|-3\.10\.1-", p.url)
    assert [f"{sum(p.bytes for p in parts) / 1e9:.1f}", f"{sum(p.disk for p in parts) / 1e9:.1f}"] == ["7.7", "8.1"]
    assert len(scenes) == 2 and f"{sum(p.bytes for p in scenes) / 1e9:.1f}" == "4.6"
