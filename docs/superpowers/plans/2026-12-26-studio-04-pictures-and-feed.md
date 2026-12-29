# Pictures and Feed Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Show what people saw as a scrolling feed of posts, photos and ads, with a picture for every product and rival drawn on the user's own computer.

**Architecture:** The run stays as it is. After it ends, Python picks a fair sample of posts from the event log, gives each its words and photo, and stores that in the report. Pictures of products live beside the runs in the same database and are drawn one at a time by a separate program, never while a simulation is running. The interface shows both and never works out a figure itself.

**Tech Stack:** As in plan 3: Python 3.11+, FastAPI, pydantic 2, SQLite, React 19, TypeScript, Vite. New: Pillow (reads and re-encodes pictures), onnxruntime on Windows only (runs the lettering check). Downloaded on request, not a dependency: stable-diffusion.cpp, Z-Image-Turbo, PP-OCRv6 and, only for scenes around a photo, FLUX.2 klein 4B.

**Spec:** the [studio design](../specs/2026-12-23-studio-redesign-design.md), sections 7 and 8 with the changes of 2026-12-26 in section 18, and the [control catalogue](../specs/2026-12-23-control-catalogue.md). The [mockup of the feed](../specs/mockups/2026-12-26-feed/README.md) decides layout and wording. Measurements: [pictures and lettering](../specs/evidence/2026-12-26-pictures/README.md).

## Global Constraints

- Assumptions are never shown as measured evidence.
- The three locked stream hashes in `tests/test_determinism_regression.py` do not change, and `python scripts/seed_protocol_eval.py --verify-committed` exits 0. No new `RunConfig` field.
- `schema_version` and `Report.version` stay 1: every new field is optional. Plans and runs saved by plan 3 still open.
- Words and pictures never change a result. A field that only changes how an ad looks is marked `looks=True` and is tested to leave the compiled run unchanged.
- No wording is ever written for a harmful post.
- The core (`scenario/`, `storage/`, `pictures/`, engine) never imports `socio_sim.api`.
- Figures, choices and verdicts are worked out in Python. TypeScript types come from `python scripts/build_types.py`.
- Two things may leave the computer, each only after its button is pressed: "Get today's rate" and "Download and install". Neither sends anything about a plan.
- Every downloaded file has a pinned address and SHA-256. Nothing runs before its checksum matches.
- Interface words: American spelling, sentence case, none of "agent", "tick", "holdout", "CPM", "CTR", "ROAS".
- WCAG 2.2 AA is the target, checked by axe and scripted keyboard tests. No conformance is claimed.
- `out/sociosim.db` is never changed or deleted.
- All seven scans and ruff pass after every task. After a change in `frontend/src`: `npm run build` in `frontend/`, and commit the result.

## Review Focus

1. **A run is started while a picture is being drawn.** The run starts at once, the drawing stops and is taken up again afterwards. (Task 7)
2. **The download is cut off, the disk fills up, or a file arrives damaged.** It says which, keeps what is complete, and "Download and install" carries on from there. A damaged file is never run. (Task 2)
3. **A product called `<lora:x:1>`, `=1+1`, or with 100 Chinese characters.** The drawing program gets plain words, and the card and the large name still fit. (Tasks 3 and 9)
4. **A photo from a phone:** 12 megapixels, turned sideways, with the place it was taken stored in it, or in Apple's HEIC format. It is turned upright and stored without the place, or refused with a reason. (Task 7)
5. **A run from before this plan, a run in which nobody saw an ad, and one in which nobody posted a photo.** Each page says what applies and shows no empty card. (Tasks 6 and 9)
6. **SocioSim is started from another folder than last time.** The same plans and runs are there. (Task 1)

## Calls for the owner to check

Accepted by the owner on 2026-12-26 with this plan. The owner chose the small lettering check, agreed to delete the old
page at the end, and asked for one more thing in this plan: a new scene around a product photo (task 8).

| Call | Why |
|---|---|
| **The data folder is `SocioSim` in your user folder,** for example `C:\Users\you\SocioSim` | Visible, easy to back up, and outside OneDrive, which could lock the file. The usual hidden folder is swapped for another one when Python comes from the Microsoft Store |
| **The small lettering check** (31 MB) instead of the planned 3.3 GB model | It read all requested words and stopped the readable fake names in the trial, at 0.7 seconds a picture. It misses tiny lettering, so the page says "Look closely yourself" |
| **Product pictures need Windows and an NVIDIA card with 8 GB for now** | Without NVIDIA's libraries one picture took 3 minutes here. Everyone else gets the name set large, or their own photo. Posts always have their photos, because those ship with SocioSim |
| **One known fault in the picture library Pillow is accepted,** by name, in the security check on GitHub | It concerns an arithmetic function on TIFF files, and no fixed release exists. SocioSim never uses that function or opens TIFF files, and two tests keep it so. Without Pillow, your photos could not be cleaned of their location |
| **SocioSim's own words only.** No "Who writes the posts?" control | A language model would add a download of several GB and write text nobody has checked, and the words change no result. The catalogue's control is dropped |
| **An app or website is shown as a phone with real text,** without a drawn scene | Drawn screens garble small text, and a flat screen placed on a drawn table looks pasted |
| **No card with several products** | One campaign advertises one product |
| **A video is shown as a photo with the note "Video, shown as a photo"** | Nothing here makes videos |
| **"Day by day" is today's Feed page, without its list of three visits** | The visits move to "The posts", where they show all they saw |
| **Runs saved before this plan show no posts** | The event list they would come from was not kept. The page offers "Run it again" |
| **A repeated ad in someone's feed is one line, not the whole card again** | The repeat matters, the picture was just shown |
| **"Delete everything" also deletes pictures, but not the 8.1 GB drawing parts** | Those are a program, not your data. "Remove" is beside it |
| **Printed reports show no posts or pictures** | They would add pages and no figures |

**Left out until later:** posts that fit each person's traits (3b); ads wearing out (5).

## What goes with the old page (task 12)

The page at `/old`, its routes, its 178 MB of stock pictures, and these parts that the studio does not have:

| Part | Instead |
|---|---|
| Network and Cascade tabs | Nothing. The figures stay in `summary.json` of a command-line run |
| Fairness tab | Evidence shows missed posts by age. The rest stays in the command line's report |
| Target Comparison tab | `python run.py`, which still compares a run with target figures |
| Stress presets and adversary settings | Nothing in the studio. `socio_sim/experiments/` keeps them for Python |
| Comparing six changes at once | Compare, two runs at a time |

## File map

| Path | Holds |
|---|---|
| `socio_sim/storage/folder.py` | Where the data folder is |
| `socio_sim/storage/store.py` | Bringing old data over; tables for pictures |
| `socio_sim/pictures/parts.py` | The list of parts, download, check, remove, graphics card |
| `socio_sim/pictures/ask.py` | What is asked of the drawing program |
| `socio_sim/pictures/draw.py` | Running the drawing program |
| `socio_sim/pictures/read.py` | Reading lettering back and judging it |
| `socio_sim/pictures/album.py` | Tries, choice, own photos, the waiting line |
| `socio_sim/data/picture_parts.json` | Addresses, checksums, sizes, licenses |
| `socio_sim/data/post_words.json` | Words for posts, and the photo each belongs to |
| `socio_sim/scenario/feed.py` | The fair sample, words, ad cards |
| `socio_sim/web/static/photos/` | 48 photos for posts, 3 for the starters |
| `socio_sim/api/routes/pictures.py` | Routes for pictures and for the parts |
| `frontend/src/pages/posts.tsx` | The posts, their filters |
| `frontend/src/card.tsx` | Post and ad cards, the picture inside them |
| `frontend/src/picture.tsx` | The "Change picture" dialog |

---

### Task 1: One fixed data folder

**Files:** Create `socio_sim/storage/folder.py`. Modify `socio_sim/storage/store.py`, `socio_sim/storage/__init__.py`, `socio_sim/api/server.py:41`, `run.py:86-161`, `socio_sim/api/routes/meta.py:32`, `tests/conftest.py`, `frontend/src/pages/runs.tsx` (the sentence about an empty studio), `docs/usage.md:58`, `docs/RELEASE.md:45-108`, `SECURITY.md:13`, `HANDOFF.md`, `Dockerfile`. Test `tests/test_storage.py`, `tests/test_server_start.py`.

**Interfaces**
- Produces `data_folder() -> Path` (environment variable `SOCIOSIM_DATA` if set, else `Path.home() / "SocioSim"`; created when missing), `default_db() -> Path` (`data_folder() / "sociosim.db"`), `RunStore(path: Path | None = None)`, `RunStore.bring_over(old: Path) -> int` (runs and plans added). `DEFAULT_DB` is removed.

**Decisions**
- `build_state` opens `RunStore()` and then calls `bring_over(Path("out") / "sociosim.db")`.
- `bring_over` does nothing when `old` is missing, is the store's own file, or its resolved path is already in the new table `imported (path TEXT PRIMARY KEY, at REAL NOT NULL)`. Otherwise it copies the old file with SQLite's backup into a temporary file in the data folder, opens that copy as a `RunStore` so that it is upgraded, attaches it, and in one transaction adds runs and plans whose id is not there yet, adds the preferences if there are none, and notes the path. The temporary copy is removed in every case.
- A file that can't be read, or is from a newer version, is reported in one printed line. SocioSim starts anyway and tries again next time.
- `_UPGRADE` becomes `_UPGRADES`, one tuple of statements for each version; `SCHEMA_VERSION = len(_UPGRADES)`. The copy before an upgrade is still made only from version 0, because later upgrades only add tables.
- Tests set `SOCIOSIM_DATA` to a temporary folder in `pytest_configure`, in place of the patched `RunStore.__init__`.
- `Dockerfile`: `ENV SOCIOSIM_DATA=/app/data`.

- [ ] **Step 1: Write the failing tests**

```python
def test_the_folder_does_not_depend_on_where_sociosim_starts(monkeypatch, tmp_path):
    monkeypatch.delenv("SOCIOSIM_DATA"); monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.chdir(tmp_path); a = default_db()
    (tmp_path / "x").mkdir(); monkeypatch.chdir(tmp_path / "x")
    assert default_db() == a == tmp_path / "SocioSim" / "sociosim.db"

def test_old_data_comes_over_once_and_the_original_stays(tmp_path):
    old = RunStore(tmp_path / "old.db"); keep(old, trail_report()); old.save_plan({"name": "Mine"})
    before = (tmp_path / "old.db").read_bytes()
    new = RunStore(tmp_path / "new.db")
    assert new.bring_over(tmp_path / "old.db") == 2
    new.delete_run("trail"); new.purge(0)
    assert new.bring_over(tmp_path / "old.db") == 0 and new.runs() == []      # what was deleted stays deleted
    assert (tmp_path / "old.db").read_bytes() == before
    assert [p.name for p in tmp_path.iterdir() if "new" not in p.name] == ["old.db"]

def test_a_damaged_or_newer_old_file_does_not_stop_sociosim(tmp_path, capsys): ...   # one line printed, store works, retried next time
def test_a_file_from_before_the_studio_comes_over_too(tmp_path): ...                  # version 0: its runs open as text
def test_a_studio_file_of_version_1_gains_the_new_tables_and_keeps_its_runs(tmp_path): ...
```

- [ ] **Step 2:** `pytest tests/test_storage.py tests/test_server_start.py` → FAIL, `cannot import name 'default_db'`
- [ ] **Step 3:** Implement. `grep -rn "DEFAULT_DB\|out/sociosim" --include=*.py --include=*.md --include=*.tsx .` finds only dated plans, logs and `bring_over`'s caller.
- [ ] **Step 4:** Same tests plus `tests/test_ops.py tests/test_run_cli.py tests/test_preferences.py` → PASS
- [ ] **Step 5:** By hand, with the owner's real file and `SOCIOSIM_DATA` set to a scratch folder: start, count the runs, compare the original's SHA-256 before and after. Write the numbers in `AUDIT_LOG.md`.
- [ ] **Step 6:** Commit `feat: plans and runs live in one fixed folder`

---

### Task 2: Download, check and remove the drawing parts

**Files:** Create `socio_sim/pictures/__init__.py`, `socio_sim/pictures/parts.py`, `socio_sim/data/picture_parts.json`, `tests/test_picture_parts.py`.

**Interfaces**
- Produces:

```python
class Part(BaseModel): name: str; what: str; license: str; source: str; url: str; sha256: str; bytes: int; to: str; keep: list[str] | None
class PartsState(BaseModel):
    parts: list[PartInfo]                       # what, license, bytes, there
    download_bytes: int; disk_bytes: int
    card: str | None; why_not: str | None       # the graphics card found; why this computer can't draw
    status: Literal["none", "installing", "ready"]; done_bytes: int; error: str | None
class Installer:
    def __init__(self, folder: Path, parts: list[Part] | None = None, open_url=urlopen)
    def state(self) -> PartsState
    def start(self) -> None; def stop(self) -> None; def remove(self) -> None; def wait(self) -> None
def graphics_card() -> tuple[str, int] | None   # name and memory in MiB, from nvidia-smi
```

- The parts, all under `data_folder() / "parts"`:

| `to` | Address | Bytes | SHA-256 | License |
|---|---|---|---|---|
| `program/` (zip) | `https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1300-43c763e/sd-master-43c763e-bin-win-cuda12-x64.zip` | 450326547 | `c0449c418a16f41142dd1846a4511e32bb277765861b7ae6c56169893d6f478d` | MIT |
| `program/` (zip) | same release, `cudart-sd-bin-win-cu12-x64.zip` | 563452046 | `fe20366827d357c00797eebb58244dddab7fd9a348d70090c3871004c320f38d` | NVIDIA CUDA license |
| `z_image_turbo-Q4_K.gguf` | `https://huggingface.co/leejet/Z-Image-Turbo-GGUF/resolve/c61c0e422dc8b541b7548cf33a4ef8302b0f8085/z_image_turbo-Q4_K.gguf` | 3864250304 | `14b375ab4f226bc5378f68f37e899ef3c2242b8541e61e2bc1aff40976086fbd` | Apache 2.0 |
| `Qwen3-4B-Q4_K_M.gguf` | `https://huggingface.co/unsloth/Qwen3-4B-GGUF/resolve/22c9fc8a8c7700b76a1789366280a6a5a1ad1120/Qwen3-4B-Q4_K_M.gguf` | 2497281312 | `f6f851777709861056efcdad3af01da38b31223a3ba26e61a4f8bf3a2195813a` | Apache 2.0 |
| `ae.safetensors` | `https://huggingface.co/Comfy-Org/z_image_turbo/resolve/6fc90a3b1b653e935a0d175e260736de25b84df5/split_files/vae/ae.safetensors` | 335304388 | `afc8e28272cd15db3919bacdb6918ce9c1ed22e96cb12c4d5ed0fba823529e38` | Apache 2.0 |
| `reader/` (zip, keep the two `PP-OCRv6_*_small.onnx`) | `https://files.pythonhosted.org/packages/95/6b/9867b4316ef83931a631470c9a79145a4f1206866085363b012b7bf58c75/rapidocr-3.10.1-py3-none-any.whl` | 27292350 | `2ee479ab844a802aaffb22b8dd3ae05b5a5f73094578cfdd533c16bf8431a31d` | Apache 2.0 |

  Download 7.7 GB, on disk 8.1 GB. The interface shows three rows: drawing program, picture model, lettering check.

**Decisions**
- One file at a time into `<name>.part`; a later start asks for the rest with a `Range` header, and starts over if the server answers 200. The checksum covers the whole file. Zips are unpacked into a temporary folder that is then renamed, and the zip is deleted.
- A finished part leaves `<sha256>.done`. `there` means this mark exists. A file already in place with the right size and checksum gets the mark without a download.
- Before the start: Windows, a card with at least 8,000 MiB, and free disk space for what is missing plus 2 GB. `why_not` says which one is missing.
- Errors in plain words: no connection, disk full, "The file arrived damaged. Try again."; the damaged `.part` is deleted.
- Only `https` addresses, also after a redirect.

- [ ] **Step 1: Write the failing tests** against a small local HTTP server with `Range` support and three tiny parts.

```python
def test_install_checks_unpacks_and_reports_every_byte(files): ...     # status "ready", done_bytes == download_bytes, zips gone
def test_a_cut_connection_is_taken_up_where_it_stopped(files):
    ...; assert files.asked[-1]["Range"] == "bytes=700-" and state.status == "ready"
def test_a_damaged_file_is_never_kept(files):
    ...; assert "damaged" in state.error and not list(folder.rglob("*.part")) and state.status == "none"
def test_stop_keeps_what_is_complete(files): ...
def test_a_full_disk_says_so_before_the_first_byte(files, monkeypatch): ...
def test_remove_deletes_only_the_parts(files, tmp_path): ...            # sociosim.db beside it stays
def test_a_redirect_to_http_is_refused(files): ...
def test_every_part_has_a_pinned_address_a_checksum_and_a_known_license():
    for p in load_parts():
        assert p.url.startswith("https://") and re.fullmatch("[0-9a-f]{64}", p.sha256)
        assert p.license in {"MIT", "Apache 2.0", "NVIDIA CUDA license"} and p.source.startswith("https://")
```

- [ ] **Step 2:** `pytest tests/test_picture_parts.py` → FAIL, `No module named 'socio_sim.pictures'`
- [ ] **Step 3:** Implement with `urllib.request`, `hashlib`, `zipfile` and one background thread.
- [ ] **Step 4:** PASS. Then on this PC: copy the files from `~/.cache/sociosim-image-test`, `start()`, and see `ready` with only the 27 MB wheel downloaded; run one small real download cut off by hand.
- [ ] **Step 5:** Commit `feat: the drawing parts can be downloaded, checked and removed`

---

### Task 3: Ask, draw, read back, and a counted trial

**Files:** Create `socio_sim/pictures/ask.py`, `draw.py`, `read.py`, `tests/test_picture_drawing.py`, `scripts/picture_trial.py`, `docs/superpowers/specs/evidence/2026-12-26-pictures/trial.md` with contact sheets. Modify `pyproject.toml` (`pillow>=12.2`, `onnxruntime>=1.32; platform_system == 'Windows'`; the `asset` extra goes in task 12), `.github/workflows/ci.yml` (see Decisions), `scripts/provenance_allowlist.json`.

**Interfaces**
- Consumes `Installer.folder` layout from task 2.
- Produces:

```python
class Ask(BaseModel):
    kind: Literal["ship", "subscription", "service", "app"]; name: str; looks: str | None = None; words: str | None = None
def prompt(ask: Ask) -> str
def fingerprint(ask: Ask) -> str                        # 16 hex characters
class Stopped(Exception): ...
class CannotDraw(Exception): ...                        # its text is shown to the person
class Drawer(Protocol):
    def __call__(self, prompt: str, seed: int, stop: Callable[[], bool], step: Callable[[float], None]) -> Image.Image: ...
class LocalDrawer:                                      # a Drawer
    def __init__(self, parts: Path)
class Seen(NamedTuple): text: str; score: float
class Reader:
    def __init__(self, parts: Path)
    def __call__(self, image: Image.Image) -> list[Seen]
def judge(seen: list[Seen], words: str | None) -> tuple[bool, str]      # fine to use, lettering found
```

**Decisions**
- Wording, by kind. `{it}` is `looks`, or `name` when that is empty. Every prompt ends with "The clear main subject, shown whole. Realistic commercial product photography, soft light, sharp focus."

| Kind | Starts with |
|---|---|
| `ship` | "{it}. Smooth unbranded solid-color surfaces." |
| `subscription` | "What one delivery contains: {it}. Smooth unbranded solid-color surfaces." |
| `service` | "A tidy place where this is done, without people: {it}. Plain and unbranded." |
| `app` | never drawn |

  With `words`: `with the words "{words}" printed on it. Otherwise plain and unbranded.` in place of the unbranded sentence.
- User text goes through `plain(text)`: brackets of every kind, backslashes, quotes and control characters become spaces, because the drawing program reads `<lora:…>` and `(word:1.2)` as commands.
- The program is started without a shell, 8 steps, 896 by 1120, `--cfg-scale 1.0 --offload-to-cpu`, in a temporary folder that is removed. `step` follows its "n/8" lines. `stop` is asked twice a second; then the program is ended and `Stopped` raised. After 10 minutes, or on an error: `CannotDraw`, with "Close other programs that use the graphics card and try again." when memory ran out.
- Pillow 13.0.0 has one open advisory without a fixed release, [CVE-2026-137940](https://osv.dev/vulnerability/GHSA-rr9w-vmjp-9cg9): dividing pixels of a TIFF file with `ImageMath` can crash. The audit in CI gets `--ignore-vuln CVE-2026-137940` with this reason beside it. Two tests keep the reason true: nothing in `socio_sim/` names `ImageMath`, and every `Image.open` in `socio_sim/` passes `formats=("JPEG", "PNG", "WEBP")` or fewer.
- `Reader` is `reader.py` of the evidence folder. `judge` counts a find with at least 3 letters and a score of at least 0.6 (`MIN_LETTERS`, `MIN_SCORE`, listed as our assumptions). With `words`: fine when each word was read, ignoring case and signs, and nothing else counts.

**The trial.** Marks set before it starts, on fresh prompts:
- `scripts/picture_trial.py` holds two lists: 20 prompts to adjust the wording above, at most twice, and 50 that are first drawn after the wording is final: 25 products to ship, 10 subscriptions, 15 services; 10 of the 50 with words. Up to three tries each, first picture that passes the reader wins. Not in CI.
- I look at every winner at full size and note: right subject without a flaw a customer would notice in the feed; lettering or a brand's shape that I can see; words spelled correctly.
- **Pass:** at least 45 of 50 right, at most 5 of 50 with lettering or a brand's shape I can see, at least 9 of 10 with correct words.
- **If a mark is missed,** a picture is only shown after the person presses "Use this picture"; until then the card shows the name set large. The page and this plan say so. The numbers go into `trial.md` either way, with contact sheets of all 50.
- **Result, 2026-12-26: two marks missed** ([trial.md](../specs/evidence/2026-12-26-pictures/trial.md)): 44 of 50 right, 14 of 50 with lettering I can see, 10 of 10 with correct words. So the rule above holds for tasks 7 to 11: nothing drawn is shown before "Use this picture". A person's own photo waits for the same button, because closing the dialog must change nothing.

- [ ] **Step 1: Write the failing tests**

```python
def test_commands_in_a_name_reach_the_program_as_plain_words():
    text = prompt(Ask(kind="ship", name='<lora:x:1> (shoe:2) "a" \\ [b] {c}'))
    assert not set('<>()[]{}\\"') & set(text)

@pytest.mark.parametrize("seen, words, fine, found", [
    ([], None, True, ""), ([Seen("VAN", .67)], None, False, "VAN"), ([Seen("VA", .9)], None, True, ""),
    ([Seen("CRAL", .42)], None, True, ""), ([Seen("111222", .99)], None, True, ""),
    ([Seen("Harbor", 1.), Seen("Roast", 1.)], "Harbor Roast", True, "Harbor, Roast"),
    ([Seen("Harbor", 1.)], "Harbor Roast", False, "Harbor"),
    ([Seen("GREEN CRATE", 1.), Seen("ORGANC", .8)], "Green Crate", False, "GREEN CRATE, ORGANC")])
def test_judge(seen, words, fine, found): assert judge(seen, words) == (fine, found)

def test_pillow_opens_three_formats_and_never_uses_imagemath(): ...   # reads the source
def test_stopping_ends_the_program_and_leaves_no_file(fake_program): ...        # a Python script that prints "3/8" and waits
def test_too_little_memory_is_said_in_plain_words(fake_program): ...
def test_progress_follows_the_steps(fake_program): ...
def test_reader_on_the_real_models(): ...   # skipped without the parts: reads "Harbor Roast" from asked-words.jpg, nothing from the mug
```

- [ ] **Step 2:** `pytest tests/test_picture_drawing.py` → FAIL, no module `ask`
- [ ] **Step 3:** Implement the three files. Run the tests → PASS, the last one too on this PC.
- [ ] **Step 4:** Commit `feat: draw a product and read its lettering back`
- [ ] **Step 5:** Run the 20, adjust, commit the final wording. Run the 50 in the background, look at each one, write `trial.md`.
- [ ] **Step 6:** Commit `docs: 50 pictures counted`

---

### Task 4: Words and photos for posts

**Files:** Create `socio_sim/data/post_words.json`, `socio_sim/web/static/photos/*.webp` (51), `scripts/draw_photos.py`, `tests/test_post_words.py`. Modify `socio_sim/api/static_files.py` (`.webp`), `pyproject.toml` (package data), `scripts/wheel_qa.py`, `docs/DATA_MANIFEST.md`.

**Interfaces**
- Consumes `LocalDrawer`, `Reader`, `prompt` ending from task 3.
- Produces `post_words.json`: `{"topics": {<topic>: {"for": [10 lines], "against": [10 lines], "photos": [{"file", "words", "alt", "asked"}, … 6]}}}` for the 8 topics of `socio_sim.content.generate.TOPICS`; photos named `<topic>_<n>.webp`; `trail-shoe.webp`, `veg-box.webp`, `bike-repair.webp`.

**Decisions**
- Lines are everyday remarks of at most 90 characters, written by us. No real person, party, place, brand, team or show; no health, money or voting advice; nothing that states a fact about the world. Politics is about meetings and queues, never about a side.
- Each photo has its own line that fits what it shows. Photos have no readable lettering and no recognizable person. Each one is looked at at full size; a rejected one is drawn again with another seed.
- WebP, 896 by 1120, quality 80, at most 5 MB together. `asked` keeps the prompt and seed.

- [ ] **Step 1: Write the failing tests**

```python
def test_every_topic_has_enough_to_say(): ...            # 10 for, 10 against, 6 photos; no line twice anywhere
def test_lines_are_short_and_name_no_product_brand_or_person(): ...   # ≤ 90 characters; no capitalized word inside a sentence outside a short list
def test_every_photo_is_there_and_described():
    for p in photos(): assert size(PHOTOS / p["file"]) == (896, 1120) and 10 <= len(p["alt"]) <= 120
    assert sum(f.stat().st_size for f in PHOTOS.iterdir()) < 5_000_000
def test_no_photo_is_left_over(): ...
def test_photos_are_served_and_packaged(live): ...       # 200, image/webp; also in the wheel
```

- [ ] **Step 2:** FAIL, file missing.
- [ ] **Step 3:** Write the lines. Draw the photos in the background with `scripts/draw_photos.py`, look at each one, replace what fails.
- [ ] **Step 4:** PASS, plus the claim and secret scans and `python scripts/wheel_qa.py`.
- [ ] **Step 5:** Commit `feat: words and photos for the posts`

---

### Task 5: What an ad says and shows

**Files:** Create `socio_sim/scenario/feed.py`, `tests/test_feed_report.py`. Modify `socio_sim/scenario/definition.py`, `report.py` (`plan_hash`, `inputs`), `socio_sim/api/models.py` and `routes/plans.py` (`ControlInfo.looks`, `Check.cards`), `tests/test_controls_live.py`, the three starters, `examples/`. Test also `tests/test_scenario_definition.py`, `tests/test_studio_api.py`.

**Interfaces**
- Consumes `Ask`, `fingerprint` (task 3).
- Produces new fields, all optional, all `looks=True` on `Control`:

| Field | Label, step | Limit | Help |
|---|---|---|---|
| `business` | Business name, 1 | 100 | "Shown above your ad. Leave it empty to use the product name." |
| `products[].kind` = `"ship"` | What kind of product?, 1 | Something you ship, Subscription, Service, App or website | |
| `products[].looks` | What does it look like?, 1 | 200 | "Optional. Used to draw the picture." |
| `products[].words` | Words printed on it, 1, advanced | 40 | "Only if it really has words on it, such as a label." |
| `campaigns[].headline` | Headline, 3 | 40 | |
| `campaigns[].text` | Text, 3 | 125 | |
| `campaigns[].button` | Button, 3 | Shop now, Learn more, Sign up, Book now, Get the app | |
| `rivals[].sells` | What do they sell?, 3, advanced | 200 | "Used to draw the rival's ad." |

  and, without a control, `products[].picture` and `rivals[].picture`: `Annotated[str | None, Field(pattern=r"^[a-z0-9-]{1,40}$")]`, the name under which its pictures are kept.

```python
class Card(BaseModel):
    whose: Literal["yours", "rival"]; place: int        # in the list of campaigns or rivals
    by: str; headline: str; text: str; button: str; price_minor: int | None; labeled: bool
    picture: str; ask: Ask; asked: str                  # asked = fingerprint(ask)
def cards_of(s: Scenario) -> list[Card]
```

**Decisions**
- Empty fields are filled with facts only: `by` = business or product name, `headline` = product name, `text` = "", `button` by goal and kind ("Sign up" for sign-ups; else Shop now, Sign up, Book now, Get the app). Nothing is claimed that the person did not type.
- `picture` is given when a product or rival is added, stays through every rename and copy, and so means "wherever this product is shown". The server fills it in on `POST /api/plans` where it is missing. A plan without one uses `"n-" + sha256(name)[:16]`.
- `plan_hash` leaves out `name`, `run`, `business`, every `looks` field and `picture`, so a run with a new headline still counts as a repeat of the same plan. `inputs` leaves out `looks` fields: no result rests on them.
- `Check.cards` lets the setup show the ad as it will be. An unfinished plan uses the stand-ins, with an empty name shown as "Your product".

- [ ] **Step 1: Write the failing tests**

```python
LOOKS = [c for c in CASES if dict(iter_controls())[c.path].looks]
def test_how_an_ad_looks_never_changes_the_run():
    for case in LOOKS:
        a, b = (compile_scenario(Scenario.model_validate_json(case.scenarios(v)[0])) for v in (case.low, case.high))
        assert a.config.config_hash() == b.config.config_hash() and a.campaign_specs == b.campaign_specs
```

  Eight new cases in `CASES`, such as `ads("campaigns[].headline", "Old", "New", "ads as shown", "changes")`, where `"ads as shown"` is `[c.model_dump() for c in cards_of(s)]`. Also:

```python
def test_empty_fields_are_filled_with_facts_only():
    c = cards_of(scenario())[0]; assert (c.by, c.headline, c.text, c.button) == ("Shoe", "Shoe", "", "Shop now")
def test_a_new_headline_is_still_the_same_plan(): ...
def test_a_renamed_product_keeps_its_picture_name(): ...
def test_a_new_plan_gets_picture_names_and_keeps_those_it_has(live): ...
def test_plans_from_plan_3_open_unchanged(): ...            # OLD_REPORT["scenario"] and the examples
def test_what_the_results_rest_on_lists_no_looks(): ...
```

  `OLD_REPORT` is today's `tests/data/trail_report.json`, copied to `trail_report_plan_3.json` before anything else changes.

- [ ] **Step 2:** FAIL, unknown field `headline`.
- [ ] **Step 3:** Implement; starters get `picture`, `looks`, `kind`, `headline`, `text` and `button`. Regenerate the stored report and the types.
- [ ] **Step 4:** The named tests → PASS, then `tests/test_controls_live.py` alone → PASS
- [ ] **Step 5:** Commit `feat: an ad has a headline, a text, a button and a look`

---

### Task 6: The feed in the report

**Files:** Modify `socio_sim/scenario/feed.py`, `socio_sim/scenario/report.py` (`build_report`), `tests/data/trail_report.json` (`python -m tests.test_report`). Test `tests/test_feed_report.py`, `tests/test_report.py`.

**Interfaces**
- Consumes `post_words.json` (task 4), `Card` and `cards_of` (task 5).
- Produces `Report.feed: Feed | None = None` and:

```python
class Post(BaseModel):
    by: int; hour: int; topic: int; media: Literal["text", "image", "video"]; ai_made: bool
    harm: str | None; removed: int | None               # the hour it was taken down
    likes: int; shares: int; saw: int                   # simulated people, by the end of the run
    of: int | None                                      # who wrote it, when this is a shared post
    words: str | None; photo: str | None                # no words for a harmful post
class Shown(BaseModel): post: str | None = None; card: int | None = None    # a key of `posts`, or a place in `cards`
class Feed(BaseModel):
    posts: dict[str, Post]; cards: list[Card]           # yours first, then the rivals'
    everyone: list[Shown]; visits: list[list[Shown]]; harmful: list[str]
def build_feed(events: dict[str, list[dict]], visits: list[Visit], cards: list[Card]) -> Feed
```

**Decisions**
- **A fair sample without chance:** all views of posts in the order they happened; of `n` views, those at places `(2i + 1) * n // 48` for `i` from 0 to 23. A post seen by more people is that much more likely to be in it. A post hit twice is listed once.
- Each of your ads and each rival's ad that was seen is put in once: yours after the first post, the others at even steps. The page says "with each ad once".
- A visit lists everything in it, at most 24, in the order seen. Its ads point to their card each time.
- `harmful`: up to 24 harmful posts, most seen first.
- Words: topic, and "for" when the post's stance is 0 or above, else "against". The line is chosen by `zlib.crc32` of the post's id, moving on to the next one when it was already used in this feed. A photo or video post takes a photo with its line in the same way. A shared post has the words and photo of the post it shares.
- Shares are counted from `parent_id`. No new event, no engine change.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_post_is_sampled_as_often_as_it_was_seen(): ...     # made-up log: one post has half of all views; it fills half of the 24 places before repeats are joined
def test_counts_are_those_of_the_run(trail_run):
    for key, p in trail.feed.posts.items():
        assert p.likes == sum(e["content_id"] == key for e in log["engagement"])
        assert p.saw == len({e["actor_id"] for e in log["impression"] if e["content_id"] == key})
def test_a_harmful_post_has_no_words_and_no_photo(trail): ...
def test_a_shared_post_says_what_the_first_one_said(trail): ...
def test_only_photo_and_video_posts_have_a_photo(trail): ...
def test_nothing_is_said_twice_while_there_is_something_left_to_say(trail): ...
def test_a_run_in_which_nobody_saw_an_ad_or_posted_a_photo_still_has_a_feed(): ...
def test_the_feed_adds_less_than_60_kb(trail): ...
def test_a_report_saved_by_plan_3_opens_without_a_feed():
    old = json.loads(OLD_REPORT.read_text()); assert Report.model_validate(old).feed is None
def test_the_same_run_gives_the_same_feed(): ...
```

- [ ] **Step 2:** FAIL, `Report` has no `feed`.
- [ ] **Step 3:** Implement. Regenerate the stored report and the types.
- [ ] **Step 4:** `pytest tests/test_feed_report.py tests/test_report.py tests/test_determinism_regression.py` → PASS
- [ ] **Step 5:** Commit `feat: the report keeps a fair sample of what people saw`

---

### Task 7: The album: tries, choice, own photos and the waiting line

**Files:** Create `socio_sim/pictures/album.py`, `socio_sim/api/routes/pictures.py`, `tests/test_album.py`, `tests/test_studio_pictures_api.py`. Modify `socio_sim/storage/store.py` (version 3), `socio_sim/api/{models,state,server,app,jobs}.py`, `tests/studio.py` (a stand-in drawer and reader).

**Interfaces**
- Consumes `Drawer`, `Reader`, `judge`, `prompt`, `fingerprint`, `Installer`, `Card`.
- Tables: `pictures (id TEXT PRIMARY KEY, of TEXT, asked TEXT, made TEXT, seed INTEGER, letters TEXT, fine INTEGER, image BLOB, created_at REAL)`, `chosen (of TEXT PRIMARY KEY, picture TEXT)`. `picture` NULL means name only.
- Produces:

```python
class Try(BaseModel):
    id: str; made: Literal["drawn", "own", "ours"]; letters: str; fine: bool; earlier: bool     # drawn from an earlier description
class Tries(BaseModel):
    tries: list[Try]; show: str | None; chosen: bool        # show None: the name set large
    drawing: float | None; waiting: bool; error: str | None
class Album:
    def __init__(self, store: RunStore, installer: Installer, busy: Callable[[], bool], drawer: Drawer | None = None, reader=None)
    def tries(self, of: str, asked: str) -> Tries
    def draw(self, of: str, ask: Ask, tries: int = 1) -> None       # CannotDraw if the parts are missing
    def draw_missing(self, cards: list[Card]) -> None               # three tries each, stops at the first that is fine
    def own(self, of: str, data_url: str) -> str                    # ValueError with a reason
    def choose(self, of: str, picture: str | None) -> None
    def image(self, picture: str) -> str | None                     # a data: address
    def clear(self) -> None; def close(self) -> None
```

| Route | Does |
|---|---|
| `GET /api/pictures/of/{of}?asked=` | `Tries` |
| `POST /api/pictures/of/{of}/draw` (an `Ask`) | one more try; 409 with the reason when it can't draw |
| `POST /api/pictures/of/{of}/own` (`{"image": "data:…"}`) | keeps and chooses a photo; 422 with the reason |
| `PUT /api/pictures/of/{of}` (`{"show": id or null}`) | the person's choice |
| `GET /api/pictures/{id}` | `{"image": "data:image/webp;base64,…"}` |
| `GET /api/pictures` / `DELETE /api/pictures` | how many and how large / delete all of them |
| `GET`, `POST`, `DELETE /api/drawing`; `POST /api/drawing/stop` | `PartsState`; install; remove; stop |

**Decisions**
- Without a choice, `show` is the first of: the person's own photo, our photo of a starter (`ours`, only while the description is the starter's), the first fine drawing of the current description, nothing.
- One background thread draws one picture at a time. While `busy()` is true it waits. When a run starts during a drawing, the program is ended and that picture goes back to the front. The run waits for nothing.
- After a run is saved, `JobRunner` hands its cards to `draw_missing` through `on_saved: Callable[[Report], None]`; products of kind `app` and those with any picture or choice are skipped. Without the parts it does nothing.
- "Draw another" uses the next seed, counted from 1, so nothing is drawn twice.
- Own photos: JPEG, PNG or WebP by content, at most 40 megapixels checked before decoding; turned upright, cut to 4:5 around the middle (on a plain background the photo gets more of that background instead, so that the product stays whole), at most 896 by 1120, saved as WebP without any other data. The interface makes the picture smaller first, so the 2 MB limit on requests stays.
- `clear()` of "Delete everything" ends the drawing, empties the line and both tables. The parts stay.
- `serve` closes the album when SocioSim ends, so no drawing goes on without it.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_run_goes_first(album, busy): ...            # drawing at 3/8, busy → Stopped within a second; free again → same seed finishes
def test_three_tries_then_the_name(album): ...         # the reader finds "VAKA" each time: 3 tries, show None
def test_the_first_fine_try_is_shown_and_ends_it(album): ...
def test_a_choice_outlives_a_new_description_and_an_automatic_picture_does_not(album): ...
def test_a_phone_photo_is_turned_upright_and_loses_its_place():
    ...; image = Image.open(...); assert image.size == (896, 1120) and not image.getexif() and image.getpixel((0, 0)) == TOP
@pytest.mark.parametrize("bad", [b"", b"<svg/>", HEIC, HUGE_PNG, CUT_JPEG])
def test_what_is_not_a_picture_is_refused_with_a_reason(live, bad): ...
def test_a_finished_run_draws_what_has_no_picture_yet(live): ...
def test_delete_everything_deletes_pictures_and_keeps_the_parts(live): ...
def test_the_backup_has_the_pictures(live): ...
def test_every_picture_route_needs_the_operators_token(start): ...
def test_nothing_is_drawn_after_closing(start): ...
```

- [ ] **Step 2:** FAIL, no module `album`.
- [ ] **Step 3:** Implement; `python scripts/build_types.py`.
- [ ] **Step 4:** `pytest tests/test_album.py tests/test_studio_pictures_api.py tests/test_storage.py tests/test_api_guard.py tests/test_studio_jobs.py` → PASS
- [ ] **Step 5:** On this PC, with the real parts: a run of 300 people with a rival; both pictures appear; start a run during a drawing and time how long until its first progress. Numbers into `AUDIT_LOG.md`.
- [ ] **Step 6:** Commit `feat: every product and rival gets a picture`

---

### Task 8: A new scene around your own photo

**Files:** Modify `socio_sim/data/picture_parts.json`, `socio_sim/pictures/{parts,ask,draw,read,album}.py`, `socio_sim/api/models.py`, `socio_sim/api/routes/pictures.py`, `scripts/picture_trial.py`. Create `docs/superpowers/specs/evidence/2026-12-26-pictures/own-photos.md` with contact sheets. Test `tests/test_picture_parts.py`, `tests/test_picture_drawing.py`, `tests/test_album.py`, `tests/test_studio_pictures_api.py`.

**Interfaces**
- Consumes everything of tasks 2, 3 and 7. The words of the photo's product are read by `Reader`.
- Two more parts, marked `"photos": true`, 4.6 GB together:

| `to` | Address | Bytes | SHA-256 | License |
|---|---|---|---|---|
| `flux-2-klein-4b-Q8_0.gguf` | `https://huggingface.co/leejet/FLUX.2-klein-4B-GGUF/resolve/3b1f5a9dc3abb32238b053aeb3d823c30afdacbd/flux-2-klein-4b-Q8_0.gguf` | 4300629440 | `0bba6951258ec8f92d51114a8fa13e66828297bfff58a738f52729b3ef66fa28` | Apache 2.0 |
| `flux2-vae.safetensors` | `https://huggingface.co/Comfy-Org/flux2-klein-4B/resolve/5b3abca5c0dc1ecd4eaf3340868d09063fc1c965/split_files/vae/flux2-vae.safetensors` | 336211292 | `868fe7b343cc8f3a19dbcfcafbc3d5f888802be3f89bd81b65b3621a066ce8f3` | Apache 2.0 |

- Produces `Part.photos: bool = False`; `Installer.start(photos: bool = False)`, `Installer.remove(photos: bool = False)` (with `True`: these two parts only); `PartsState.photos_ready: bool`, `photos_bytes: int`; `scene_prompt(where: str) -> str`; `Drawer.__call__(..., photo: Image.Image | None = None)`; `judge_scene(photo: list[Seen], scene: list[Seen]) -> tuple[bool, str]`; `Album.scene(of: str, photo: str, where: str) -> None`; `Try.made` gains `"scene"`; `POST /api/pictures/of/{of}/scene` with `{"photo": id, "where": text}`, `where` 1 to 200 characters.

**Decisions**
- The wording: "Place this exact product {where}. Keep its shape, colors, materials and lettering exactly as in the photo. Realistic commercial product photography, soft light, sharp focus." `where` goes through `plain`. The program gets the photo with `-r`, 4 steps, `--cfg-scale 1.0`, 896 by 1120, and the text model that is already there.
- Only from a photo the person added themselves. Each press draws one scene. A scene is never shown in the feed until the person presses "Use this picture", and the photo stays as it is.
- `judge_scene`: fine when the same lettering counts in both, ignoring case and signs. Otherwise the page says what differs.
- The drawing waits for a run like every other.

**The trial.** Marks set before it starts: 10 photos of real products from Wikimedia Commons, CC0 or public domain, without people, each put in two places. I compare each scene with its photo at full size.
- **Pass:** at least 17 of 20 show the same product: shape, colors, parts and lettering, with no difference a customer would notice in the feed.
- **If missed,** the button is not offered in this plan, the two parts are not listed, and the owner hears the numbers. Sources, licenses and numbers go into `own-photos.md` either way.

- [ ] **Step 1: Write the failing tests**

```python
def test_photo_parts_are_installed_and_removed_on_their_own(files): ...      # ready stays "ready" with and without them
def test_the_photo_reaches_the_program_and_its_folder_is_removed(fake_program): ...
@pytest.mark.parametrize("photo, scene, fine", [
    ([], [], True), ([Seen("ACME", .9)], [Seen("Acme", .8)], True),
    ([Seen("ACME", .9)], [], False), ([], [Seen("VAKA", .9)], False)])
def test_judge_scene(photo, scene, fine): assert judge_scene(photo, scene)[0] is fine
def test_a_scene_is_shown_only_after_it_was_chosen(album): ...               # show stays the photo
def test_a_scene_needs_a_photo_of_this_product(live): ...                    # a drawn picture or another product's photo: 422
def test_a_scene_without_its_parts_says_what_is_missing(live): ...           # 409
def test_a_run_goes_before_a_scene(album, busy): ...
```

- [ ] **Step 2:** FAIL, no `judge_scene`.
- [ ] **Step 3:** Implement; `python scripts/build_types.py`.
- [ ] **Step 4:** The four test files → PASS. Commit `feat: put your own product photo in a new scene`
- [ ] **Step 5:** Run the trial on this PC, look at each scene, write `own-photos.md`. Commit `docs: 20 scenes around real photos counted`

---

### Task 9: The posts

**Files:** Create `frontend/src/card.tsx`, `frontend/src/pages/posts.tsx`. Modify `socio_sim/scenario/report.py` (remove `VisitItem`, `VISIT_ITEMS` and `Visit.items`, which only today's page uses; reports that still have them must open), `frontend/src/pages/feed.tsx`, `run.tsx`, `style.css`, `ui.tsx` (icons), the built interface. Test `tests/test_studio_feed.py`.

**Interfaces**
- Consumes `Report.feed`, `Tries`, `GET /api/pictures/{id}`.
- Produces `<AdCard card report own?>`, `<PostCard>`, `<Picture of asked name kind alt onChange?>`, `<Posts report run edit>`.

**Decisions**
- Layout and wording as in the mockup's Feed page: heading, lede, "The posts / Day by day", the rail with "Whose feed?", "Show only" and the note, the column of cards, "Show more" with 9 at a time. On phones "Whose feed?" scrolls sideways.
- The heading is "Your ad was 1 in N of everything people saw", from `views of all your ads ÷ all views`. When nobody saw an ad: "What people saw", and the page says so. With several campaigns: "Your ads were 1 in N…".
- "Day by day" is today's page without its visits. It keeps its filter by campaign. The choice stays while the run is open.
- Someone's feed: the first time an ad comes up it is the whole card, afterwards one line: "Trail shoe again, sponsored".
- Harmful posts: covered, with the kind of harm, how many saw it and when it was removed. With ads not labeled, "Sponsored" becomes "Not labeled as an ad".
- `Picture`: the image, or the name set large on blue, or for an app a phone with name, headline and button in real text. While a picture is being drawn: the name, with "Drawing a picture". It asks again every 2 seconds only while something is being drawn. Its description: "Picture of Trail shoe, drawn by SocioSim", or "Your photo of Trail shoe".
- A run without `feed`: "This run was saved before SocioSim kept the posts. Run it again to see them.", with the button.
- Motion: a new picture fades in from a blur over 0.5 s, not with reduced motion. Nothing else moves.

- [ ] **Step 1: Write the failing browser tests** (stored report, stand-in drawer)

```python
def test_the_feed_shows_posts_photos_and_each_ad_once(page): ...
def test_a_visit_shows_what_that_person_saw_in_order(page): ...
def test_harmful_posts_are_covered_and_have_no_words(page): ...
def test_show_only_ads_and_harmful_posts(page): ...
def test_without_a_picture_the_name_is_set_large_and_fits(page): ...      # 100 characters, Chinese, "<b>Shoe</b>", at 320 px
def test_an_app_is_a_phone_with_real_text(page): ...
def test_day_by_day_is_still_there(page): ...
def test_an_old_run_one_without_seen_ads_and_one_without_photos(page): ...
def test_feed_is_accessible_by_keyboard_and_fits_every_width(page): ...   # axe in both themes, 320 to 1440 px, 200% text
```

- [ ] **Step 2:** FAIL. **Step 3:** Build it. `npm run build`.
- [ ] **Step 4:** `pytest tests/test_studio_feed.py tests/test_studio_people.py tests/test_studio_shell.py` and `npm test` in `frontend/` → PASS
- [ ] **Step 5:** Compare screenshots with the mockup in both themes, at 1440 and 390 px.
- [ ] **Step 6:** Commit `feat: scroll what people saw`

---

### Task 10: Setup fields, the live ad, and "Change picture"

**Files:** Create `frontend/src/picture.tsx`. Modify `frontend/src/pages/setup.tsx`, `control.tsx`, `model.ts`, `pages/review.tsx`, `style.css`, the built interface. Test `tests/test_studio_setup.py`, `tests/test_studio_feed.py`, `frontend/src/model.test.ts`.

**Interfaces**
- Consumes `Check.cards`, `AdCard`, `Picture`, the picture routes.
- Produces `<ChangePicture of ask asked name onClose>`; `newId(): string` for added products and rivals.

**Decisions**
- Step 1 gets business name, kind, looks and the picture; step 3 gets headline, text and button with a count such as "21 of 40", beside the ad as people will see it. Step 3 says: "These change the ad, not its results: SocioSim can't tell good wording from bad."
- An emptied field is taken out of the plan. A text over its limit stays as typed and shows the problem.
- The dialog is a native `<dialog>` with the wording of the mockup: tries as thumbnails, what the lettering check found, "Draw another", "Use my own photo", "Name only", "Use this picture". Without the parts, "Draw another" gives way to "Set up pictures", which opens Preferences.
- With an own photo and its parts there: "Where should it be?" (200 characters) and "Draw a scene around it". The scene joins the tries as "Drawn around your photo", with what the lettering check found. Without the parts: "Set up scenes, 4.6 GB", which opens Preferences. Beside the photo field: "Best is a photo of the product alone, without people."
- Clean result: "No lettering found. Look closely yourself: the check can miss small letters, and shapes that look like a brand."
- Closing without "Use this picture" changes nothing. An own photo is made smaller in the browser before it is sent.
- Compare lists differences in wording under "Ad", apart from those that change results.

- [ ] **Step 1: Write the failing tests**

```python
def test_the_ad_changes_while_typing_and_the_estimate_does_not(page): ...
def test_a_headline_of_41_characters_says_what_to_do(page): ...
def test_change_picture_draw_another_use_it_and_see_it_in_the_feed(page): ...
def test_own_photo_replaces_the_picture_everywhere(page): ...
def test_a_heic_file_is_refused_with_a_reason(page): ...
def test_draw_a_scene_around_a_photo_and_use_it(page): ...
def test_closing_the_dialog_changes_nothing_and_gives_focus_back(page): ...
def test_a_renamed_product_keeps_its_photo(page): ...
def test_dialog_and_new_fields_pass_axe_in_both_themes(page): ...
```

- [ ] **Step 2:** FAIL. **Step 3:** Build it.
- [ ] **Step 4:** `pytest tests/test_studio_setup.py tests/test_studio_feed.py tests/test_studio_runs.py` and `npm test` → PASS
- [ ] **Step 5:** Commit `feat: write the ad and choose its picture`

---

### Task 11: Pictures in Preferences

**Files:** Modify `frontend/src/pages/preferences.tsx`, `style.css`, the built interface. Test `tests/test_studio_shell.py`.

**Decisions**
- As in the mockup: three rows with license and size, what is needed and what was found, "Download and install, 7.7 GB", progress with "Stop", then "N pictures saved, X MB" with "Delete saved pictures" and "Remove, frees 8.1 GB". Both deletions ask first.
- A fourth row, "Scenes around your photos", 4.6 GB, with its own "Download" and "Remove". It needs the first three.
- If this computer can't draw, `why_not` stands in place of the button, with what works anyway: your own photo, or the name set large.
- The download goes on when the panel is closed, and its progress is there when it opens again.
- The line about what leaves the computer names both buttons.

- [ ] **Step 1: Write the failing tests:** install to the end with small stand-in parts; the same for scenes alone; stop and carry on; no graphics card; a damaged file; delete saved pictures; remove; axe in both themes.
- [ ] **Step 2:** FAIL. **Step 3:** Build it. **Step 4:** `pytest tests/test_studio_shell.py tests/test_preferences.py` → PASS
- [ ] **Step 5:** Commit `feat: set up pictures in Preferences`

---

### Task 12: Delete the old page

Agreed by the owner on 2026-12-26. Only after tasks 1 to 11 passed on this PC.

**Files:** Delete `socio_sim/web/static/{app.js,index.html,style.css,assets/v4}`, `socio_sim/api/{run_request,results}.py`, `scripts/generate_v4_assets.py`, `scripts/asset_qa.py`, `docs/ASSET_QA.md`, `tests/{test_web,test_e2e_playwright,test_persona_flows,test_a11y_axe,test_asset_v4}.py`. Modify `socio_sim/api/{app,guard,jobs,metadata}.py`, `routes/{files,meta,runs}.py`, `store.py` (the part "the old page, until it goes"), `pyproject.toml` (package data, `asset` extra), `scripts/{wheel_qa,build_types}.py`, `.github/workflows/ci.yml`, `tests/{test_presets,test_security,test_store}.py`, the link in `preferences.tsx`, `README.md`, `docs/{usage,DATA_MANIFEST,ACCESSIBILITY}.md`, `SECURITY.md`.

**Decisions**
- Before deleting a test file, list its tests and note for each where its subject is now tested, or that it goes with the page. The list goes into `AUDIT_LOG.md`.
- Runs saved by the old page stay in the list and open as text, as today.
- Nothing used by the command line goes: `content/media.py`, `experiments/`, presets that `run.py` uses, reports and backtests.
- The seven scans become six, because the scan of stock pictures has nothing left to scan. `test_post_words.py` and `wheel_qa.py` check the new ones.

- [ ] **Step 1: Write the failing tests:** `/old`, `/api/run`, `/api/compare`, `/api/creative` answer 404; the wheel is under 15 MB; `git grep -l "assets/v4\|/old"` finds only dated plans, specs and logs; a run saved by the old page still opens as text.
- [ ] **Step 2:** FAIL. **Step 3:** Delete. **Step 4:** the whole suite → PASS
- [ ] **Step 5:** Commit `feat!: the old page and its stock pictures are gone`

---

### Task 13: Documents, final checks and review

- [ ] **Step 1:** Update `README.md`, `docs/usage.md` (pictures, data folder, what needs an NVIDIA card), `SECURITY.md` (a downloaded program, pinned files, photos), `docs/MODELS.md` (four models, their licenses, the numbers of both trials), `docs/DATA_MANIFEST.md`, `docs/ACCESSIBILITY.md`, `CHANGELOG.md`, `AUDIT_LOG.md`, `HANDOFF.md`, the roadmap, and "as built" in the design.
- [ ] **Step 2:** Whole suite, all scans, ruff, `npm test`, `python scripts/seed_protocol_eval.py --verify-committed`, a clean install from the wheel. Quote the output.
- [ ] **Step 3:** From a new folder and an empty data folder: the trail shoe starter from first click to its feed, with and without the drawing parts.
- [ ] **Step 4:** One fresh reviewer for the whole branch, with the Review Focus above. One fix pass, each fix with a test that failed first.
- [ ] **Step 5:** Push, open the pull request, look at all four GitHub checks. The owner decides on the merge.

## Spec coverage

| Spec | Task |
|---|---|
| 7: representative sample, moderated posts as a filter | 6, 9 |
| 7: a picture for every product and rival, never unrelated art | 5, 7, 9 |
| 7: text posts stay text; card types; real counts only | 6, 9 (several products on one card: left out, see the calls) |
| 7: limits of 40 and 125 characters | 5, 10 |
| 7: post text | 4 (the local language model: left out, see the calls) |
| 8: runner, model, timing, install, repeatability, licenses | 2, 3, 7 |
| 8: apps typeset | 5, 9 |
| 8: check of lettering, three attempts, the person decides | 3, 7, 10 |
| 8: safety and uploads | 3, 7 |
| 8: CI without a graphics card | 3, 7 (stand-ins) |
| 8.1: at least 50 prompts, pass rate published | 3 |
| 8: a new scene from the user's own photo | 8, 10, 11 |
| Catalogue: business name, headline, text, button, picture actions, Pictures in Preferences | 5, 10, 11 |
| Decision of 2026-12-26: one fixed data folder | 1 |
| Decision of 2026-12-25: the old page goes once the feed works | 12 |
