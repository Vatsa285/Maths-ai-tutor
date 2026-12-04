# Explaining AnkhaBodha at Stage 2

**Why ask for the attempt?** The question tells me what answer to expect. The learner’s writing tells me which decision to revisit. A sign error in the numerator and a mistaken rule for squaring brackets call for different teaching.

**Why FastAPI and plain browser JavaScript?** I wanted one process to own the session, one command to start it, and a browser that can show the next stage as soon as it starts. FastAPI handles uploads and async work. A handful of ES modules displays the notebook. Keeping the model key on the server also makes the browser easier to inspect safely.

**Why make the learner check the transcription?** A vision model might helpfully correct a sign while reading. That would erase the evidence needed for tutoring. I ask for a literal reading, show each line, and let the learner edit, remove or add a line. The picture and its coordinates come from the same processed JPEG.

**Why two solutions?** I want evidence about the question before judging the learner. Both solvers see only the confirmed question. They work independently, then I compare their answers. Agreement alone can repeat the same mistaken assumption. Where the maths is expressible, I also solve an equation or evaluate a check in a separate process.

**What can the maths checker decide?** It can compare expressions, verify all roots and detect a domain change at a denominator. It cannot know why a learner made a substitution, whether a diagram supplies an extra premise, or whether a different proof is acceptable. Its consecutive-line checks go to the teacher model as evidence. For a safely comparable proposed correction, the comparison decides whether it matches.

**How is the parser bounded?** A tokenizer permits a small maths alphabet and inserts ordinary implicit multiplication. Python’s syntax tree is traversed node by node. I construct SymPy objects directly. Names, operations, expression length, nesting and powers have upper bounds. A supervisor can terminate an overdue worker and start a clean one for the next calculation.

**Why the hint ladder?** A quick learner may need to notice a sign. A learner who squares terms independently needs to test the underlying belief. The ladder changes the task, from substitution to locating a line, naming a belief, testing a number, studying a different worked example, filling a gap and seeing one step. Asking repeatedly for the answer never opens the full solution.

**Who decides the next level?** The classifier describes what the learner did. A pure Python transition advances, stays, resets or closes the active step. The rule for a genuine attempt at level 6 is checked on the server. Posting a higher level from the browser cannot advance the learner.

**How do the disclosure checks work?** The server creates a protected set for this session and level. It normalises scripts and notation, checks explicit answer contexts and maths spans, and may request a second wording judgment. A failed message gets a single regeneration and then a reviewed fallback. The public serializer separately omits private answer lists and the corrected line. Free prose can reveal an answer indirectly, so zero detected leaks in two scripted sessions has a limited meaning.

**How does the red box follow the learner?** Each transcribed line keeps its original page and coordinates. The photo shows one red rectangle on the current mistake. After a demonstrated repair, the tutor rechecks the remaining work and moves the rectangle to the next independent error. If the line cannot be located reliably on the photo, its transcription still identifies the active line.

**Why another question after the repair?** The learner can copy a correction without owning the reasoning. A twin changes the numbers and tests whether the same idea transfers. The server verifies its reference answer before displaying the question.

**What happens when something fails?** Errors have stable public codes. The session lock and copied working state let a failed turn roll back. A retry can reuse its turn ID. The in-memory store expires inactive notebooks. Demo recordings are an explicit operation restricted to bundled files.

**How should I describe the evidence?** Both browser journeys ran against the real HTTP endpoints and production state machine. The mock model outputs came from labelled fixtures. The measured timings include local verification and process startup. For live accuracy, we still need a clean provider credential, new handwriting, teacher-labelled attempts and an evaluation dataset separate from the demo.

**What did you leave out, and what comes next?** A local prototype does not need a database or a teacher dashboard. I would first collect consented, teacher-labelled attempts across handwriting styles and measure false accusations. Later I would test voice, additional languages, teacher review and spaced re-testing against actual learning outcomes.

## Ten-minute walkthrough

| Time | Open | Show |
|---|---|---|
| 0:00–1:00 | static/js/main.js and app/routes.py | Follow a sample from upload through streamed read and confirmation. |
| 1:00–2:00 | app/imaging.py and app/pipeline/read.py | One upright metadata-free image, literal transcription and box checks. |
| 2:00–3:00 | app/schemas.py and app/redact.py | Trace one private field and see exactly what reaches the browser. |
| 3:00–4:15 | app/pipeline/solve.py and app/verify.py | Explain the parallel reference calls, answer sets and worker deadline. |
| 4:15–5:15 | app/pipeline/diagnose.py | Follow scratch filtering, invalid-ID repair and the uncertainty branch. |
| 5:15–6:30 | app/policy.py | Compare a partial fix, repeated confusion and a hint-button request. |
| 6:30–7:45 | app/pipeline/turn.py and app/leak_guard.py | Trace one message through classification, guard and fallback. |
| 7:45–8:30 | app/pipeline/twin.py and app/session.py | Explain mastery, idempotency and expiry. |
| 8:30–9:15 | app/llm/base.py and app/llm/cache.py | Replay keys, provider retries and recording boundaries. |
| 9:15–10:00 | eval/report.md and tests/test_contract.py | Show actual outcomes and the full disclosure-gate test. |

