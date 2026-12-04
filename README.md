# AnkhaBodha · Maths Studio

A Class 10 maths tutor that reads a learner’s notebook and places a red box around the first wrong line. As the learner corrects their work, the box moves to the next independent mistake.

**Demo video** · Awaiting the author’s recording. Use an unlisted YouTube link or a Drive link that plays in a private window. <!-- VIDEO_LINK -->

![The AnkhaBodha notebook workspace](docs/screenshots/workspace.png)

![A red box around the learner's sign error on the original page](docs/screenshots/notebook.png)

[Open the 360px Hinglish tutoring screenshot](docs/screenshots/mobile.png)

## What it does

- Accepts one to three photos, a camera capture, or a typed question and attempt.
- Lets the learner inspect uncertain handwriting, edit the question and change individual lines before marking.
- Shows one red box on the photo. Rechecks the remaining lines after each demonstrated correction.
- Adapts help in English, Hindi or Hinglish, from a self-check to an explicitly gated full solution.
- Checks the revised result, then gives two independently verified twin problems. The chat stays open for questions after both answers are correct.

## Approach

A learner can get the wrong answer while using a sound method for most of a page. A learner can also reach the right answer by making two mistakes that cancel out. AnkhaBodha therefore takes the question **and** the attempted method. The important unit is one transition between two lines. Everything the learner did correctly before that point gives the tutor somewhere to begin.

The reader receives the same upright, compressed image the browser displays. It transcribes the writing literally, including crossed-out lines and missing terms. A learner can correct a misread digit, add a skipped line or choose a question part. This pause matters because even a confident vision model can quietly repair a sign. In parallel, two independent requests solve the question from scratch. Neither solver receives the learner’s attempt. Editing the question invalidates that background result.

A small maths checker compares complete sets of roots, exact fractions and bounded symbolic expressions. It runs in a separate process so a difficult calculation has a hard deadline. The marking stage receives that evidence alongside both the confirmed work and the verified reference. It looks for the first invalid inference, accepts other valid methods, and treats later work that follows from an earlier mistake separately. When the reference or handwriting is uncertain, the tutor asks for clarification.

The model proposes wording and a category for the learner’s reply. Python owns the transition. An arithmetic slip can start with substitution. A misconception can start with a question about the learner’s belief, then move to a number test, a worked analogue and a blank. The server checks proposed hints for protected values and equivalent expressions. A failed check gets one retry, then a reviewed fallback. Private reference steps stay on the server. A learner who repairs a line still works through the remaining steps, then tries a new problem with different numbers. A successful twin gives the summary card a concrete learning outcome.

```mermaid
flowchart LR
  A[Photos or typed lines] --> B[Literal READ]
  B --> C[Learner confirms]
  B --> D[Question only: two SOLVE calls]
  C --> E[DIAGNOSE]
  D --> V[Bounded SymPy check]
  V --> E
  E --> P[Python hint policy]
  P --> G[Wording and leak guard]
  G --> R[Public notebook and chat]
  R --> P
  P --> T[Redo and solve two verified twins]
```

## Run locally

Use Python 3.11 or newer. Python 3.12 was tested on Windows. The first install needs internet access. The offline demo includes its fonts, maths renderer and sample responses.

```sh
git clone https://github.com/Vatsa285/Maths-ai-tutor.git
cd Maths-ai-tutor
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LLM_MODE = "replay"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

**macOS or Linux**

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
LLM_MODE=replay python -m uvicorn app.main:app --port 8000
```

Open [AnkhaBodha on localhost](http://127.0.0.1:8000). Choose **Quadratic formula** for the quick path or **Algebraic identities** for the longer conversation. Without a local environment file the server defaults to replay. The supplied sample readings and diagnoses are hand-authored synthetic fixtures. The interface exercises real validation, policy, maths checks and redaction. Requests outside the available replay data receive a cache-miss message.

**Live photos and typed questions.** Copy `.env.example` to `.env` using `Copy-Item .env.example .env` or `cp .env.example .env`. Put your provider key in the ignored `.env` on the server. Set `LLM_MODE=live` and restart. To switch back, set `LLM_MODE=replay` and restart. Sample buttons always open replay sessions. Test an original photo or typed attempt to exercise the live provider. A bad key or inaccessible model is detected on the first provider call.

| Provider | Server configuration | Official reference |
|---|---|---|
| Gemini (default) | Set GEMINI_API_KEY. The example uses `gemini-3.5-flash-lite` for all three roles. | [Get a key](https://aistudio.google.com/apikey) · [Model capabilities](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite) · [Structured output](https://ai.google.dev/gemini-api/docs/structured-output) |
| Anthropic | Set LLM_PROVIDER to anthropic, set ANTHROPIC_API_KEY and assign a supported model such as `claude-sonnet-4-6` to all three roles. | [Console](https://platform.claude.com/) · [Structured output](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) |
| OpenAI | Set LLM_PROVIDER to openai, set OPENAI_API_KEY and assign `gpt-4.1-mini` to all three roles. | [API keys](https://platform.openai.com/api-keys) · [Model](https://developers.openai.com/api/docs/models/gpt-4.1-mini) · [Structured output](https://developers.openai.com/api/docs/guides/structured-outputs) |

Grant model access in your provider account. Availability, quota and billing depend on the account. Each role reads its model ID from the environment. The reasoning role can fall back to a different configured fast model.

Environment variables override the file. Set `$env:LLM_MODE = "live"` in PowerShell for an intentional live run. Run `python -m pytest -m live -q` for the opt-in vision smoke test. The default pytest command excludes that test.

**Phone on the same Wi-Fi.** Start Uvicorn with `--host 0.0.0.0 --port 8000`. Open the computer’s LAN IPv4 address on port 8000 in the phone browser. Use gallery upload if the platform opens a combined camera/gallery picker. The default local launch binds to loopback.

## Checks and evaluation

With the venv active, run the following from the project root. On Windows without activation, replace `python` with `.\.venv\Scripts\python.exe`.

```sh
python -m ruff check .
python -m pytest -q
python -m eval.run --mock
python tools/scan_secrets.py --tree-only
python tools/scan_secrets.py
```

The final command also scans the Git history. The equivalent Make targets are `make run`, `make lint`, `make test`, `make eval` and `make scan`. For Chromium QA install `playwright==1.58.0` in the venv. Set `BROWSER_EXECUTABLE` to a Chromium browser executable or run `python -m playwright install chromium`. Windows QA uses installed Edge when available. Run `python -m tools.browser_smoke`.

| Observed metric | Mock replay | Live |
|---|---:|---|
| First error line on assessable notebooks | 10/10 | Unmeasured |
| Verdict, including unreadable and non-maths | 12/12 | Unmeasured |
| False marks on fully correct attempts | 0/1 | Unmeasured |
| Valid stage results | 32/32 | Unmeasured |
| Learners who passed their twin | 2/2 | Unmeasured |
| Detected tutor-answer leaks in those journeys | 0 | Unmeasured |

Quick used level 0. Confused used levels 2, 3, 4 and 5. These counts describe deterministic application tests. To measure live performance on the synthetic pages, configure a fresh key, start in live mode and run `python -m eval.run --live`. The runner writes a separate live report. The live smoke test sends the bundled synthetic quadratic page through the notebook reader and checks for a transcribed question and steps. [Measured stage timings and per-fixture results](eval/report.md) · [Verification log](docs/TEST_REPORT.md)

## Author’s demo recording

The supplied images are synthetic testing material. Use original handwritten photos for the video. Add `samples/demo_student1.jpg` and `samples/demo_student2.jpg`. With a fresh key in `.env`, run the following. Each interactive recording asks you to check the transcription, then enter the learner’s actual replies. Keep the same replies and language when replaying. Only a completed recording appears in the sample shelf. The recording utility uses record mode internally.

```sh
python -m tools.record_demo --photo demo_student1
python -m tools.record_demo --photo demo_student2
```

To record live readings, references, diagnoses and openings for the bundled assessable fixtures, run `python -m tools.record_demo --sample-set`. Model responses from explicit demo recording remain on disk. Review the demo photos for identifying details first. [Five-minute demo script](docs/DEMO_SCRIPT.md)

## Limits and privacy

- Handwriting accuracy, live tutor wording and real-student learning outcomes still need evaluation. Synthetic replay cannot assess those.
- The bounded checker covers common Class 10 algebra, numeric values and small linear systems. It can abstain on prose, proofs, units, figures and unusual notation. Difficult questions enter a lower-trust conversation.
- Rule-based disclosure checks can miss indirect paraphrases. Tested forms include Indic digits, fractions, decimals, common number words and answer-like contexts. The replay classifier understands a limited set of replies.
- Live sessions use one server process and in-memory storage. A restart clears open notebooks. A two-hour idle TTL and a delete action clear student content. Normal use writes no notebook photos or student text to disk and uses no database. Live mode sends data to the configured provider under that provider’s terms.
- The browser stores the session ID for refresh and the language preference. Local demo fixtures, explicit recordings and screenshots are the exceptions to in-memory storage. Debug requires `DEBUG_PANEL=true` plus `?debug=1` and exposes only gated marking information and timing data.

[Design decisions and code walkthrough](docs/DESIGN_DECISIONS.md) · [Edge-case register](docs/EDGE_CASES.md) · [Build assumptions](docs/ASSUMPTIONS.md)

## Credits and licence

Built by **Shreevatsa** with OpenAI Codex as the AI coding and test-development assistant. Notebook artwork, synthetic samples, application logic and instructional copy were created for this project. Python package credits below include pinned transitive dependencies. The installed distributions include their individual notices.

| Licence family | Packages and assets |
|---|---|
| MIT | FastAPI, Pydantic, pydantic-core, pydantic-settings, annotated-doc, annotated-types, AnyIO, Anthropic SDK, charset-normalizer, docstring-parser, h11, iniconfig, jiter, pluggy, pytest, Ruff, typing-inspection, urllib3, KaTeX 0.16.22, Prettier (development only) |
| BSD family | Starlette, Uvicorn, HTTPX, httpcore, Click, Colorama, idna, mpmath, NumPy, pyasn1, pyasn1-modules, pycparser, Pygments, python-dotenv, SymPy, websockets |
| Apache 2.0 | Google Gen AI SDK, google-auth, OpenAI SDK, distro, python-multipart, pytest-asyncio, requests, tenacity, Playwright (browser QA) |
| Other or dual licence | Pillow (MIT-CMU), pillow-heif (GPLv2), certifi (MPL 2.0), cffi (MIT-0), cryptography (Apache 2.0 or BSD-3-Clause), packaging (Apache 2.0 or BSD-2-Clause), sniffio (MIT or Apache 2.0), tqdm (MPL 2.0 and MIT), typing-extensions (PSF 2.0) |
| Fonts and tools | Kalam and DM Sans from Google Fonts (SIL OFL 1.1), system Georgia fallback, Git (GPLv2), uv (MIT or Apache 2.0), Gitleaks (MIT). The official KaTeX distribution and its fonts are served locally for offline use. |

Original project source is licensed under the MIT licence. [Project licence](LICENSE) · [Kalam font licence](static/fonts/OFL.txt) · [DM Sans font licence](static/fonts/DM-Sans-OFL.txt) · [KaTeX licence](static/vendor/katex/LICENSE)

