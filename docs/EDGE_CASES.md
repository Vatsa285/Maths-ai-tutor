# Edge-case register

“Test” identifies an automated check in the repository. “Live check” identifies behaviour implemented in prompts or SDK code whose accuracy still needs real provider output. “Manual” identifies a physical-device or human check. Synthetic replay has fixed inputs and cannot evaluate a vision model.

## Capture

| ID | Case | Handling and evidence |
|---|---|---|
| A1 | Sideways page | EXIF transpose and mixed orientations are covered in `test_read`. Live uploads can rotate and reread each page independently. |
| A2 | HEIC | Decode by content and re-encode JPEG. test_heic_and_pixel_cap creates a real HEIF image. |
| A3 | Oversize | Browser resizes to 1600px. Per-file and whole-request limits return 413. Tests in test_read and test_hardening. |
| A4 | Thumbnail | Reject a short side below 300px and ask for a closer photo. Test in test_read. |
| A5 | Blur, darkness, glare, faint writing | Test the dark/blur fixture, show quality tips and allow confirmation. Glare and shadows need live checks. |
| A6 | Cropped | READ flags a cut-off question. Review allows retake or typing the missing text. Live check. |
| A7 | Multiple pages | Ordered images share one READ, with per-step image indices. Review displays each page. Live mixed-page recognition needs checking. |
| A8 | Question only | Opening turn asks for the learner’s first step. Question-only replay fixture. |
| A9 | Missing question | Editable question is required for confirmation. |
| A10 | Non-maths | Reading screen warns and offers typing or retake. Shopping-list fixture in test_read. |
| A11 | Bad format | Content decoder rejects invalid bytes and unsupported formats. HTTP and imaging tests. |
| A12 | Pixel bomb | Pixel cap checked before RGB allocation. test_heic_and_pixel_cap. |
| A13 | Crossed-out work | Preserve the line and exclude it from eligible diagnosis IDs. Live recognition check. |
| A14 | Scratch work | Label scratch in READ and exclude from judging. Live recognition check. |
| A15 | Mixed language | Hindi fixture, Unicode numeral tests and Hinglish browser journey. |
| A16 | Ambiguous glyph | Editable alternatives, confidence flags and a clarification gate. test_glyph_low_trust_and_id_repair. |
| A17 | Diagram | Annotate diagram presence and allow description in question. Construction/proof reference activates low trust. Live diagram interpretation needs checking. |
| A18 | Multi-part | Choose an identified part, append its scope to the confirmed question and solve again. The original image remains accessible. |
| A19 | Two methods | Reader can identify separate attempts in the part selector. Unlabelled methods need live checks. |
| A20 | Tables | Reader preserves headings and rows as literal text. Value check can verify arithmetic. Complex layout needs live checks. |
| A21 | Long work | Review in groups of 25. All confirmed lines reach diagnosis, up to 100 per notebook. |
| A22 | Unsupported writing direction | Reader reports illegibility. Typing is available. Live check. |

## Mathematical diagnosis

| ID | Case | Handling and evidence |
|---|---|---|
| B1 | Correct attempt | Linear fixture has no marked error and can proceed to a twin. |
| B2 | Compensating errors | Compensating fixture has the right final value and an invalid intermediate line. |
| B3 | Alternative method | Prompt judges validity on its own terms. Live check with two independent methods. |
| B4 | Follow-through | Only the first invalid line is circled. Later dependent lines are dashed. Browser screenshot. |
| B5 | Independent errors | Live redo rebuilds the remaining attempt and diagnoses it again. Multiple independent errors with real handwriting need live evaluation. |
| B6 | Missing root | answers_match requires the entire root set. test_sets. |
| B7 | Extraneous root | Compare real-domain solution sets and preserve denominator exclusions. test_sets. |
| B8 | Slip | Quadratic and progression fixtures. Quick persona completes without escalation. |
| B9 | Misconception | Expansion starts at level 2. Confused persona tests a value, then sees a different example. |
| B10 | Word-problem setup | Ticket fixture marks the relationship between prices. |
| B11 | Copy/misread | Diagnostic schema supports both classes; reader preserves the source. Live check. |
| B12 | Rounding and units | Referee receives original conventions. Numeric checker abstains on unfamiliar units. Unit conversion and significant figures need live checks. |
| B13 | Ambiguity | Ill-posed reference caps help at level 3 and starts with uncertainty. |
| B14 | Proof or drawing | Low trust and clarification. No automated construction grading. |
| B15 | Wrong reference | Two independent samples, bounded check and tie-break. Persistent disagreement enters low trust. |
| B16 | Equivalent notation | Fractions, decimals, roots and Unicode arithmetic tested in test_verify. |
| B17 | Incomplete | Unfinished fixture asks for the next line. |
| B18 | Alternative notation | Multiple root separators supported. ± in an intermediate line is preserved. Unparsed live replies use structured judgment. |
| B19 | Trig | Degree conversion and symbolic identity checks in test_verify. The acute-angle fixture includes the positive-root condition. |
| B20 | Arithmetic formulas | AP sum fixture verified against a value specification. Other statistical formulas need live checks. |
| B21 | Out of grade | The live tutor can explain using Class 10 language. Grade-level identification has no benchmark. |

## Conversation

| ID | Case | Handling and evidence |
|---|---|---|
| C1 | Request for answer | No automatic full reveal. Repeated requests can reach the blank. test_rules and confused persona. |
| C2 | Vague replies | Two vague replies request a concrete check. test_other_rules. An empty UI send is ignored. |
| C3 | Confusion | Changes level and wording style. Hinglish switch in browser smoke. |
| C4 | Correct value, wrong reason | Classifier flags unsound reasoning. Policy asks why. test_other_rules. |
| C5 | Denied explanation | Live re-diagnosis includes the learner’s explanation. Curated offline samples can ask for clarification but cannot reinterpret arbitrary prose. |
| C6 | Language switch | Turn language follows classifier; explicit header choice sets UI language. Browser journey tests both English and Hinglish. |
| C7 | Emotional reply | Empathy or a trusted-adult prompt. Offline recognition has a small vocabulary. Live classification needs checking. |
| C8 | Off-topic | Three in a row offers a pause. test_other_rules. |
| C9 | Instructions in data | Prompts treat input as evidence, policy redirects suspected injections, browser receives allowlisted fields. Real vision/adversarial accuracy is unmeasured. |
| C10 | Abusive language | Live classifier and tutor are instructed to redirect calmly. Tone needs live review. |
| C11 | Long reply | Limit at request boundary, use first 2,000 characters and return a truncation notice. |
| C12 | New photo | Attachment button transcribes it into the message editor so the learner can check it before sending. Arbitrary new photos need live mode. |
| C13 | Concept question | Live wording uses the current level and private forbidden set. Open-ended mini-lessons need live review. |
| C14 | Student challenges tutor | Re-diagnosis includes their explanation and recomputes equation evidence. Live recovery quality is unmeasured. |
| C15 | Double send | Per-session lock, atomic state copy, receipt per turn ID. Idempotency and concurrent writer tests. |
| C16 | Refresh | Session identifier restores the public view. Both browser journeys reload. Unsubmitted text edits are local to the current page. |
| C17 | Expiry | Monotonic TTL, background sweeper and friendly 404. test_cap_ttl. |
| C18 | Long session | 40-turn limit leads to a break. test_other_rules. |
| C19 | Fresh notebook | Confirmation clears server memory. Summary is visible when a notebook finishes. No permanent summary archive. |

## Operations

| ID | Case | Handling and evidence |
|---|---|---|
| D1 | Missing/invalid key or model | Missing credentials exposed via readiness. Authentication/model rejection is detected on first live call. Samples continue to run. |
| D2 | Busy provider | Bounded backoff, per-call timeout, secondary role and retryable errors. test_hardening. |
| D3 | Invalid output | One repair, then a friendly provider error. test_invalid_repair_and_fallback. |
| D4 | Bad IDs/boxes | ID repair and box discard tested in test_read and test_hardening. |
| D5 | Leaky wording | Numeric and symbolic checks, optional borderline judge and reviewed fallback. test_tutor. |
| D6 | Slow maths | Process deadline terminates calculation and returns unknown. Parsing and rejection tests in test_verify. |
| D7 | Concurrent turns | One lock per session. test_session_lock_serialises. |
| D8 | Capacity | Active-session cap and idle sweeper. test_cap_ttl. |
| D9 | Flooding | Token buckets on IP and session with Retry-After. test_security_errors. |
| D10 | Cross-origin requests / unsafe markup | Same-origin mutations, CSP, disabled framing and DOM text rendering. HTTP header tests. |
| D11 | Restart | Memory is discarded; 404 offers a new session. Delete-and-restore test exercises the same response. |
| D12 | Slow network | Client compression, real upload fraction, SSE stage updates and restore. Physical low-bandwidth device QA is pending. |
| D13 | Cost | Output-token limit, bounded provider retries and request rate limits. The conversation has no fixed turn limit. |
| D14 | Clock shift | TTL and token refill use monotonic time. TTL test advances the stored monotonic timestamp. |

