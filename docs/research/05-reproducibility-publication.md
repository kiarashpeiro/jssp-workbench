# 05 — Reproducibility & Publication Infrastructure (Research Notes)

**Project:** JSSP Workbench (reproducible benchmark hub)
**Date compiled:** 2026-11-29
**Scope:** JOSS submission requirements, Docker reproducibility best practice (2026), GitHub Actions Python CI, FastAPI/uvicorn current versions & patterns, WSC 2027 / IISE 2027 format pointers.
**Repo context:** Python 3.12; pinned deps `job-shop-lib==1.7.2`, `ortools==9.12.4544`, `fastapi==0.165.0`; **Docker not installed locally** — CI must validate the image build.

---

## 1. JOSS submission requirements (2025/2026 state)

JOSS significantly tightened and restructured its requirements in 2025. The authoritative sources are the JOSS docs ([Submitting](https://joss.readthedocs.io/en/latest/submitting.html), [Paper format](https://joss.readthedocs.io/en/latest/paper.html), [Reviewer checklist](https://joss.readthedocs.io/en/latest/review_checklist.html), [About/scope](https://joss.theoj.org/about)).

### 1.1 paper.md format

- Single Markdown file `paper.md` + `paper.bib` (BibTeX/BibLaTeX) + figures, **stored in the software's Git repository** (short-lived branches allowed if created from the default branch). Citation: [JOSS paper format](https://joss.readthedocs.io/en/latest/paper.html).
- **Total length 750–1,750 words.** Significantly longer papers may be asked to be cut.
- YAML metadata block at top: `title` (plain text, no backticks), `authors` (list with `given-names`/`surname` or `name`; `affiliation: '1'` keys), `affiliations` (list with `index` + `name`; optional `ror` id), `date` (`%e %B %Y`, e.g. `29 November 2026`).
- **Required sections (current, post-2025 update)** — note there is no separate "Abstract" heading in the template; the **Summary** section is the abstract:
  1. **Summary** — plain-language functionality description, no jargon, states domain of use and research applications.
  2. **Statement of need** — who needs it, what problem it solves, relation to other work.
  3. **State of the field** — comparison with alternatives, including an explicit *build-vs-contribute* justification.
  4. **Software design** — architecture and design trade-offs relevant to the research use.
  5. **Research impact statement** — concrete evidence of realized or near-term impact (papers citing/using it, external adoption, benchmark usage). *Aspirational claims are insufficient.*
  6. **AI usage disclosure** — disclose any generative-AI use in software/docs/paper (tools, scope, human review); if none, state that explicitly. (JOSS [AI policy](https://joss.readthedocs.io/en/latest/submitting.html))
- On the "no abstract > 250 words?" question: **the current docs impose no per-abstract word limit** — the limit is the overall 750–1,750 words. A Summary of ≤ 250 words is a safe, well within-bounds choice but not a codified rule.
- Citations in-text as `[@key]`; key references must include related software and use **full venue names** (no abbreviations like "J. ACM").
- Compile check: the **Open Journals PDF generator GitHub Action** builds `paper.pdf` on every push (available in workflow artifacts); locally via the `openjournals/inara` Docker image with `JOURNAL=joss`.

### 1.2 License

- Software must be **OSI-approved**, in a plain-text `LICENSE` file. **MIT is OSI-approved → OK.** ([Submitting](https://joss.readthedocs.io/en/latest/submitting.html), [checklist](https://joss.readthedocs.io/en/latest/review_checklist.html))

### 1.3 Repository gates (desk-rejection criteria, 2025+)

1. **Public for more than six months prior to submission**, with active development spanning that period (releases, issues, PRs). Automated checks examine commit distribution over time. Private-then-public dumps are ineligible until the six months of public history is satisfied.
2. **Demonstrated research impact** — evidence of real use (publications, adoption, benchmarks); not aspirational.
3. **Good open-source practices** — for solo/small teams: commit history over time, releases/changelog, tests + CI, documentation, `CONTRIBUTING`, governance/support statement.
4. **Iterative development over time** — not one concentrated burst.
5. Scope: feature-complete, packaged per community standards, documented, **automated tests for correctness**; thin API wrappers, single-function packages, notebooks-only, and pre-trained-model-only submissions are out of scope. A web tool is in scope when built around a core library or demonstrating rigor (e.g., MVC framework) **and locally testable** — a FastAPI app + frontend hub qualifies, but the JOSS-worthy core should be the library/benchmark layer, not the web shell. Software under ~1,000 LOC is auto-flagged as possibly out of scope ([JOSS blog: minimum publishable unit](https://blog.joss.theoj.org/2020/07/minimum-publishable-unit)).

### 1.4 Reviewer checklist (what a reviewer will verify)

- OSI license in `LICENSE`; source at stated repository URL; contribution/authorship; scope & significance; development timeline; open development (≥ 6 months public).
- **Functionality:** installation works as documented; functional claims confirmed; performance claims confirmed (if any).
- **Documentation:** statement of need; installation instructions with clear dependency list (ideally automated package management); example usage; functionality/API docs; **automated tests or manual verification steps**; community guidelines (contributing, issues, support).
- **Software paper:** the six required sections above; quality of writing; complete, properly cited references.
- Post-acceptance: tag a release, deposit with **Zenodo (or figshare), obtain a DOI for the tagged version**, and post the version + DOI in the review thread ([Submitting](https://joss.readthedocs.io/en/latest/submitting.html)).

**Timing implication for JSSP Workbench:** the 6-month public-history rule means the repo should go public **now (Nov/Dec 2026)** to be JOSS-eligible from roughly **mid-2027** onward. The IISE regional paper (Jan–Mar 2027) and WSC 2027 extended abstract (~July) can be the "impact evidence" the JOSS Research impact statement later cites — a deliberate sequencing fit.

---

## 2. Docker reproducibility best practice (2026)

### 2.1 Pin base images by digest

- Tags are mutable; an **image digest** is the immutable SHA-256 of the image content. Pin with `FROM python:3.12-slim-bookworm@sha256:<digest>` ([Docker docs: digests](https://docs.docker.com/dhi/explore/security-concepts/digests), [Docker docs: policy examples — pin digests for reproducible builds](https://docs.docker.com/build/policies/examples), [StackOnward explainer](https://stackonward.com/posts/docker-image-digest-pinning)).
- Keep `:tag` in the reference for readability; the digest guarantees the exact bits.
- **Trade-off:** digest pinning freezes you off security patches — mitigate with **Dependabot/Renovate** digest-bump PRs ([Safeguard.sh analysis](https://safeguard.sh/resources/blog/pin-base-images-by-digest-for-repeatable-rebuilds)).
- Pin at every layer: base image digest, OS package versions, and language-level packages (pip `--require-hashes`) for full reproducibility ([OneUptime 2026 guide](https://oneuptime.com/blog/post/2026-02-08-how-to-pin-package-versions-in-dockerfiles-for-reproducible-builds/view)).

### 2.2 Multi-stage builds for Python

- Official guidance: multi-stage builds keep build toolchains out of the runtime image ([Docker docs: best practices](https://docs.docker.com/build/building/best-practices)). Canonical shape for a pure-wheel project like JSSP Workbench:

```dockerfile
FROM python:3.12-slim-bookworm@sha256:<digest> AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install --require-hashes -r requirements.txt

FROM python:3.12-slim-bookworm@sha256:<digest>
RUN useradd --create-home --shell /usr/sbin/nologin appuser
COPY --from=builder /opt/venv /opt/venv
WORKDIR /app
COPY app ./app
ENV PATH="/opt/venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER appuser
EXPOSE 8000
CMD ["uvicorn", "jsspw.web:app", "--host", "0.0.0.0", "--port", "8000"]
```

- **Non-root user** as shown (`USER appuser`) is standard hardening and expected in review-quality artifacts.
- Since `ortools`, `job-shop-lib`, and `fastapi` all ship manylinux wheels, no compiler toolchain is needed at all — the builder stage needs nothing beyond pip. Do not use Alpine: ortools does not publish musl wheels, and musl builds from source would need the full toolchain and be slow/fragile.

### 2.3 Lock files: uv vs pip-tools vs pip freeze

- **`pip freeze > requirements.txt`**: captures the *current environment* (often includes local extras, misses hashes, no intent/declared-deps separation). Acceptable as a last resort; weakest option ([Real Python: uv vs pip](https://realpython.com/uv-vs-pip)).
- **pip-tools (`pip-compile`)**: classic declared-deps → fully-resolved `requirements.txt` with pinned transitives; optionally `--generate-hashes`; integrates with plain `pip install`. Mature and familiar; slower resolution ([Faun: pip-tools vs uv 2026](https://faun.dev/toolbox/pip-tools-vs-uv)).
- **uv (`uv.lock`)**: universal, cross-platform lockfile, order-of-magnitude faster resolution (~80% faster than pip-compile in benchmarks), now the mainstream recommendation for new projects ([Scientific Dev](https://scientificdev.net/blog/uv-vs-pip-whats-the-difference-and-why-it-matters), [Speed Showdown](https://huongvuong.substack.com/p/speed-showdown-pip-compile-vs-uv), [migration write-up](https://medium.com/@theomeb/move-from-pip-tools-to-uv-to-lock-python-dependencies-48c5aade1453)). `uv export --format requirements.txt --hashes` produces a hashed requirements.txt for Docker consumers that still want plain pip.
- **Recommendation for this repo:** since CI must build the image and the team works on Windows (no local Docker), the most friction-free is **pip-tools with `--generate-hashes`** (or uv-exported hashed requirements) so the Dockerfile does `pip install --require-hashes` with zero tooling beyond pip inside the container. uv.lock + `uv sync --frozen` in the builder is equally reproducible if uv is installed in the builder stage (`COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx`).

### 2.4 CPU-only ortools image size

- Google's dedicated Docker repo (`or-tools/docker_or-tools`, image `mizux/ortools`) was **archived/read-only in April 2026** and targeted Python 3.6 on centos:8 — not a usable 2026 path ([GitHub](https://github.com/or-tools/docker_or-tools)).
- Practical path: `python:3.12-slim-bookworm` + the PyPI **ortools wheel**, which bundles the prebuilt C++ solver stack (abseil, protobuf, SCIP, etc.). Expect the runtime image in the **several-hundred-MB range** (slim base ~130 MB + ortools wheel's native libs dominating the rest); multi-stage + `--no-cache-dir` + single venv COPY keeps you near the floor without exotic tricks ([Semaphore: slim Docker images](https://semaphore.io/blog/reduce-docker-image-size), [OneUptime: reduce image size](https://oneuptime.com/blog/post/2026-02-08-how-to-reduce-docker-image-size-for-python-applications/view)). For a JOSS/WSC artifact this size is entirely acceptable; don't chase alpine/distroless for ortools.

---

## 3. GitHub Actions CI for a Python project (2026)

### 3.1 Current action versions

- **`actions/checkout`**: latest **v7** (v7.0.1, patch released 20 Jul after v7.0.0 on 18 Jun; v7 blocks fork-PR checkouts for `pull_request_target`/`workflow_run`). Older majors v5/v6 still receive backported fixes (v6.1.0 / v5.1.0 shipped 20 Jul). So `actions/checkout@v5` still works — `@v5` or `@v7` are both defensible; use the newest for new workflows ([releases](https://github.com/actions/checkout/releases)).
- **`actions/setup-python`**: latest **v7** (v7.1.0, 22 Oct); v6.0.0 moved to **Node 24** (requires runner ≥ 2.327.1 — GitHub-hosted runners are current). `@v5` also still maintained. Supports `cache:` inputs for pip/poetry/uv-style caching ([releases](https://github.com/actions/setup-python/releases), [action README](https://github.com/actions/setup-python)).
- Official Python CI guide: [Building and testing Python — GitHub Docs](https://docs.github.com/actions/guides/building-and-testing-python).
- Lint: **ruff** via `astral-sh/ruff-action@v3` (or plain `pip install ruff && ruff check .`). Test: **pytest**.

### 3.2 Recommended workflow shape

```yaml
name: ci
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v5
        with: { python-version: "3.12", cache: pip }
      - run: pip install -r requirements.txt && pip install -e . pytest ruff
      - run: ruff check .
      - run: pytest -q
  docker-build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t jssp-workbench:ci .
      - run: |                                    # smoke test the image
          docker run -d --name t -p 8000:8000 jssp-workbench:ci
          curl --retry 10 --retry-delay 2 -fsS http://localhost:8000/healthz
```

### 3.3 Docker builds in CI (answering the DinD question)

- **Yes — GitHub-hosted `ubuntu-latest` runners have Docker Engine and Buildx preinstalled**, so `docker build` runs directly in a step; **no Docker-in-Docker setup is needed** for standard image builds ([Docker docs: GitHub Actions CI](https://docs.docker.com/build/ci/github-actions/multi-platform), [docker/build-push-action](https://github.com/marketplace/actions/build-and-push-docker-images)). `docker/setup-buildx-action` is technically optional (buildx is preinstalled) but recommended for version pinning and advanced caching.
- For build-without-push validation, either plain `docker build -t x .` or `docker/build-push-action` with `push: false, load: true`. Use the GHA cache backend (`cache-from: type=gha`, `cache-to: type=gha,mode=max`) to keep ortools-layer rebuilds fast.
- This exactly solves the "Docker not installed locally" constraint: the CI job is the Docker gate.

---

## 4. FastAPI + uvicorn: current versions & minimal patterns

### 4.1 Versions (as of 2026-11-29)

- **FastAPI `0.165.0`** (released 18 Nov 2026 — configurable form-parsing limits; very rapid release cadence, ~weekly patches) — **the repo pin `fastapi==0.165.0` is current latest**. [PyPI](https://pypi.org/project/fastapi), [release notes](https://fastapi.tiangolo.com/release-notes/).
- **uvicorn `0.55.0`** (28 Nov 2026). Recent additions: experimental HTTP/2 (`--http zttp`) in 0.53/0.54; for our use `uvicorn[standard]` (uvloop, httptools, watchfiles) remains the standard install. [PyPI](https://pypi.org/project/uvicorn).
- Recommended runtime pin set: `fastapi==0.165.0`, `uvicorn[standard]==0.55.0`, plus `job-shop-lib==1.7.2` and `ortools==9.12.4544` as already pinned.

### 4.2 Minimal app pattern

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI

@asynccontextmanager
async def lifespan(app: FastAPI):
    # load benchmark data / solver pool once
    yield
    # teardown

app = FastAPI(title="JSSP Workbench", lifespan=lifespan)

@app.get("/healthz")
def healthz():
    return {"status": "ok"}
```

- Lifespan (not deprecated `@app.on_event`) is the current pattern; routers per domain (`include_router`) keep the benchmark hub organized.

### 4.3 Static files for a small frontend

- Current docs: mount Starlette's `StaticFiles`:

```python
from fastapi.staticfiles import StaticFiles
app.mount("/static", StaticFiles(directory="static"), name="static")
```

- **New in 2026 docs:** for hosting a frontend with client-side routing, FastAPI now recommends **`app.frontend()`** (StaticFiles under the hood with SPA fallback advantages) — see [Static files docs](https://fastapi.tiangolo.com/tutorial/static-files/) and [Frontend tutorial](https://fastapi.tiangolo.com/tutorial/frontend/). For a plain HTML/JS dashboard with no router, `app.mount("/", StaticFiles(directory="dist", html=True), name="static")` mounted **after** API routes (or `app.frontend()`) is the pattern.
- Note: mounted sub-apps don't appear in the OpenAPI schema — keep `/api` and `/docs` on the main app.

### 4.4 CORS for local dev

```python
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Vite default
    allow_methods=["*"], allow_headers=["*"],
)
```

- Restrict `allow_origins` in dev; use env-driven config so the Docker image ships with the frontend served same-origin (no CORS needed in production). [CORS docs](https://fastapi.tiangolo.com/tutorial/cors/).

---

## 5. Conference format pointers (brief)

### 5.1 WSC 2027 (Winter Simulation Conference)

- **WSC 2027: December 12–15, 2027, Sheraton San Diego Resort, San Diego, CA** ([INFORMS Connect event](https://connect.informs.org/events/event-description?CalendarEventKey=511486da-7830-4633-8914-01a0f384ee4a), [WSC future conferences](https://meetings.informs.org/wordpress/wsc2026/future-conferences)).
- The 2027 CFP is not yet published; use the [WSC 2026 Call for Papers](https://meetings.informs.org/wordpress/wsc2026/call-for-papers) as the template. Standing pattern: **full papers** (reviewed, published in ACM/IEEE DLs via WSC proceedings) vs. **extended abstracts/posters (~2 pages, WSC two-page format)** archived in the INFORMS Simulation Society archive ([informs-sim.org](https://informs-sim.org)) but not the ACM/IEEE DLs. Typical cycle: submissions open ~March, abstract deadline ~June–August.
- **MASM** (Modeling and Analysis of Semiconductor Manufacturing) is a traditional WSC track — a JSSP benchmark hub also fits tracks like "Simulation Optimization" / "Software & Modelica/Tools"; confirm track fit when the 2027 CFP lands. Watch [WikiCFP WSC listing](http://www.wikicfp.com/cfp/program?id=3155) for the deadline.
- **Target (~July 2027 extended abstract):** 2-page WSC format, figures optional, no page of references beyond the 2 pages; monitor `meetings.informs.org/wordpress/wsc2027` once live.

### 5.2 IISE Annual / regional (Jan–Mar 2027 window)

- **IISE Annual Conference & Expo 2027** (host: University of Minnesota) — program page: [iise.org/Annual/details.aspx?id=13480](https://www.iise.org/Annual/details.aspx?id=13480). Track-level [call-for-abstracts PDFs](https://www.iise.org/Annual/details.aspx?id=13480) (e.g., [Systems Engineering](https://www.iise.org/uploadedFiles/Annual_Conference/Program/IISE%20Annual%20Conf%202027%20-%20Call%20for%20Abstracts%20-%20Systems%20Engineering.pdf)) specify per-track topics.
- Key 2027 dates: abstracts due **Nov 8, 2026** (extension window to Dec 15, 2026); **full paper due Jan 17, 2027**; decision **Feb 26, 2027**; final revision mid–late **March 2027**. This matches the planned Jan–Mar 2027 writing window.
- **Full-paper format: six-page limit, double-blind peer review**; proceedings published/copyrighted by IISE ([IISE paper guidelines](https://www.iise.org/Details.aspx?id=49573)). Use the official IISE proceedings Word template from the conference speaker/authors page ([speaker center](https://iise.secure-platform.com/aec/page/speaker_center/Poster_information)).
- IISE **regional/chapter conferences** (student-regionals in Feb–Mar) typically use a simpler 1–2 page extended-abstract template on their own local pages — check the specific regional site; the six-page double-blind process applies to the Annual, not regionals.

---

## Actionable summary

- **Pinning strategy (repo):** declare exact pins in `pyproject.toml` (`fastapi==0.165.0`, `uvicorn[standard]==0.55.0`, `job-shop-lib==1.7.2`, `ortools==9.12.4544`) and commit a hashed lockfile (`pip-compile --generate-hashes requirements.txt`, or `uv lock` + `uv export --format requirements.txt --hashes`); Docker installs with `pip install --require-hashes -r requirements.txt`.
- **Dockerfile:** two-stage build on `python:3.12-slim-bookworm@sha256:<digest>` (record digests now; let Renovate/Dependabot bump them), builder makes `/opt/venv`, runtime copies venv + code, `USER appuser` (non-root), `PYTHONDONTWRITEBYTECODE=1`, CMD `uvicorn jsspw.web:app --host 0.0.0.0 --port 8000`; no Alpine (no ortools musl wheels); expect a few-hundred-MB image — acceptable, don't over-optimize.
- **CI Docker gate (no local Docker needed):** GitHub-hosted `ubuntu-latest` has Docker + Buildx preinstalled — add a `docker-build` job running `docker build -t jssp-workbench:ci .` plus a `docker run` + `curl /healthz` smoke test; optionally `docker/build-push-action` with `push: false` and GHA cache.
- **CI action pins:** `actions/checkout@v5` (or `@v7`), `actions/setup-python@v5` (or `@v7`) with `cache: pip`, `astral-sh/ruff-action@v3` for lint, `pytest -q` for tests; `python-version: "3.12"`.
- **FastAPI patterns:** use lifespan context manager (not `on_event`), routers per domain, `/healthz` for smoke tests; serve the frontend via `app.mount("/static", StaticFiles(...))` or the new `app.frontend()` helper; CORS middleware limited to `localhost:5173` in dev only.
- **JOSS timeline is the binding constraint:** make the repo public immediately — the 6-month-public-history rule means JOSS eligibility ~mid-2027; the IISE paper and WSC abstract become the "research impact" evidence the JOSS paper must cite.
- **JOSS paper.md:** draft 750–1,750 words with the six required sections — Summary, Statement of need, State of the field (with build-vs-contribute justification), Software design, Research impact statement, AI usage disclosure; add `paper.bib` with full venue names; wire up the Open Journals PDF Action early.
- **JOSS readiness checklist now:** MIT `LICENSE` (OSI-approved — OK), automated tests + CI badge, install instructions, `CONTRIBUTING`, changelog + tagged releases, community/support statement; after acceptance tag a release and get a **Zenodo DOI**.
- **Repo size for JOSS scope:** keep the well-documented library/benchmark layer the centerpiece (web tool alone is at risk of scope rejection; ~1,000 LOC floor flagged).
- **WSC 2027:** Dec 12–15, 2027, San Diego; 2-page extended-abstract track target ~July 2027 deadline; archive = informs-sim.org; watch `meetings.informs.org/wordpress/wsc2027` for the CFP; MASM is a semiconductor track — better fit is simulation-optimization/tools tracks.
- **IISE 2027:** full paper due Jan 17, 2027 (6 pages, double-blind), decision Feb 26, revision ~mid-March — fits the plan; abstract deadline Nov 8, 2026 has likely passed, so target the full-paper deadline; regionals use simpler 1–2 page abstracts.
- **Sequencing:** public repo + CI green now → IISE full paper (Jan 2027) → WSC extended abstract (Jul 2027) → JOSS submission (late 2027, once ≥6 months public history + impact evidence exist) → Zenodo DOI on the JOSS-tagged release.
