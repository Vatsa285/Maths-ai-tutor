# Verification report · 3 December 2026

**Local replay passed.** The evidence below covers the bundled fixtures, HTTP API and browser flows. Live handwriting accuracy remains unmeasured. The phase history was reconstructed from sanitized snapshots after a credential was found in an earlier local history.

## Release commands and evidence

| Check | Observed evidence |
|---|---|
| Startup | Uvicorn on loopback returned HTTP 200 with `{"ok":true}`. A separate request to the running handoff server returned ready=true, mode=replay, ten sample notebooks. |
| Lint | `make lint` ran `python -m ruff check .` and reported “All checks passed!” |
| Python suite | `make test` reported **88 passed, 1 deselected**. The deselected test is the opt-in real-provider smoke. Starlette’s TestClient emitted one AnyIO deprecation warning. |
| Provider contracts | Real pinned Gemini, Anthropic and OpenAI SDKs were exercised against mock HTTP transports. All three emitted native structured-output requests and validated the response. No live credential was used. |
| Mock evaluation | `make eval` ran both personas through the HTTP API. Quick reached level 0 and passed the twin. Confused reached levels 2, 3, 4 and 5, then passed the twin. Zero tutor-answer leaks detected in those transcripts. |
| Browser QA | `python -m tools.browser_smoke` passed at 1280px and 360px in Edge Chromium. Both flows reloaded the transcription and finished the twin, without external network dependencies, horizontal overflow or console errors. |
| Accessibility and network | Additional 360px run completed the quick journey entirely by keyboard, including both replies and the twin. CDP emulated 180ms latency, 190,000 bytes/s download and 75,000 bytes/s upload. Hindi tutor text and the tutor heading were present in the accessibility tree. |
| Working files | `python tools/scan_secrets.py --tree-only` passed. Gitleaks scanned a clean export of the deliverable files with redaction enabled and found zero leaks. These scans exclude ignored credentials and development environments. |
| Git history | Gitleaks reported zero findings across the eight reconstructed commits and their working files. The project scanner also passed on the full history and all 211 deliverable files in a fresh clone. |
| Tidy deliverables | `git check-ignore` confirmed .env, .venv, .tools and .qa are excluded. Tracked file inspection found zero files over 1 MiB. No confidential PDF or private environment file is tracked. |
| Fresh setup | Copied only scanned source files into a new directory without .git. Created a fresh Python 3.12 venv and ran `pip install -r requirements.txt`. The first passing timed install reached a working replay server in **109.9 seconds**. The empty-key live configuration also started and reported ready=false. Both personas passed inside the fresh environment. |
| Live accuracy | Unmeasured. A real handwriting run requires a fresh provider credential and author photos. |

The earlier release command was `make lint test eval scan` with the project venv first on PATH and `LLM_MODE=replay`. It reached the final scan and stopped on the historical finding. A second clean-source setup reached a ready replay server in **88.8 seconds**, passed both personas and confirmed live mode starts with an empty key. Both timed installs used source copies.

Before publication, a fresh clone of the reconstructed history ran the offline test suite at each phase. The successive pass counts were **1, 16, 44, 68, 68, 85, 88 and 88**. The final clone also passed Ruff, the mock learner evaluation and the full-history secrets scan. The live provider test was excluded throughout.

## Acceptance checklist

| Requirement | Status and evidence |
|---|---|
| One to three photos or typed work | HTTP contract tests send one, two and three images and a typed wrong line. Camera and gallery controls exist. Physical camera picker QA remains open. |
| Literal reading with learner correction | Twelve synthetic reads preserve stored literal errors. Editable transcription precedes diagnosis. Photo OCR on real handwriting needs a live evaluation. |
| Earliest break marked on own work | Ten assessable cases matched gold error location. Annotated-photo screenshot displays ticks, a circle and dashed follow-through. Invalid boxes fall back to text in test_read. |
| Gated answer and corrected line | Deterministic checks and a full HTTP session cover levels before 6, one-step help, gated level 7 and protected debug/restore responses. Student-authored text can naturally contain their answer. |
| Adaptive quick and confused learners | Both mock journeys complete. The confused journey visibly changes from possible belief to number test, worked analogue and blank. |
| Revised work and transfer | The API checks revised results, verifies twins and records mastery. Live re-diagnosis of newly written intermediate steps still needs real-provider evaluation. |
| Correct work accepted | The correct fixture gets zero false marks. One correct example is a detection check, not an accuracy estimate. |
| Phone, desktop, languages and typesetting | Headless 360px and 1280px runs passed. English, Hindi and Hinglish replies tested. KaTeX, fonts and text fallbacks are local. |
| Failure handling | Automated coverage includes invalid files, HEIC, pixel limit, bad structured output, wrong IDs, timeout/fallback, budget, locks, rate limits, cache misses, restore and purge. The edge-case register identifies remaining live and physical checks. |
| Clean installation in five minutes | Passed from sanitized source in both timed runs. |
| Submission | The author’s handwritten demo, video link and placement-office submission are outstanding. |
| README and repository documents | Setup, design note, screenshots, architecture diagram, limitations, credits, video marker, demo script and decision walkthrough are present. |

## Manual checks still open

- Android Chrome and iOS Safari on physical devices, including camera permissions, pinch zoom and real handwriting in uneven light.
- Spoken screen-reader output with TalkBack or VoiceOver. The automated accessibility-tree check covers semantic presence only.
- Fresh-key live evaluation against all fixtures, live retry behaviour under account quotas, and two author-provided handwritten sheets.
- Video playback under five minutes, reviewed in a private browser window, and the author’s placement-office submission.

[Fixture results and measured p50/p95 timings](../eval/report.md) · [Per-case register](EDGE_CASES.md) · [Browser screenshots](screenshots/)

