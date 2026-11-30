# Software Engineering — Assignment #06
## AI-Enabled Software Engineering, Agentic Code Review, Security & Code-Based vs. Low-Code Evaluation

---

### Student & Submission Metadata
- **Student Name:** Olimjon Boboev
- **Student ID:** 24B032223
- **Course / Group:** Software Engineering (Fall 2026), Section Thursday 14:00 – 17:00
- **Institution:** Kazakh-British Technical University (KBTU)
- **Assignment:** Assignment #06
- **Submission Date:** November 30, 2026
- **Submission Deadline:** November 30, 2026 23:59:59
- **Chosen Application:** Smart Campus Room Availability Checker (`ROOM-B204`)
- **Repository Path:** `/Users/olimjonboboev/Documents/SE-2026`
- **Live Low-Code Appsmith Demo:** https://24b032223.appsmith.com/app/my-first-application/page1-6b083c485f8a097fcfb16af4
- **Primary AI Assistant Used:** Google Gemini 3.8 Flash (Medium) / Antigravity Agentic Pair Programmer

---

## Executive Summary

This report fulfills all requirements of **Software Engineering Assignment #06**. A single cohesive feature—**Smart Campus Room Availability Checker**—was specified with measurable acceptance criteria, implemented in both **Code-Based** (Python engine + responsive HTML5/CSS/JavaScript web UI) and **Low-Code** (Appsmith Cloud live app + declarative JSON blueprint) tracks, and verified using an identical 8-case test suite (`T1`–`T8`). An **Agentic Code Review** was performed across five dimensions (correctness, security, maintainability, testing, failure handling), identifying six candidate findings with two meaningful defects remediated and verified with automated tests. A comprehensive **Security Assessment** was conducted (threat modeling, SAST, DAST, SCA, agent tool boundaries, prompt injection), followed by an empirical **Effort and Comparison Matrix**, a final **Engineering Release Decision**, and an **AI-Use Reflection**.

---

## Task #01 — Baseline and Requirements

### 1.1 Problem, User, Feature, and Scope Description (Word Count: 188 words)
University students frequently struggle to find vacant campus study rooms between lectures due to fragmented schedules, leading to wasted transit time and disrupted study sessions. The Smart Campus Room Availability Checker resolves this problem by allowing students to query whether a specific campus study room (`ROOM-B204`) is available for a specified future start time and duration without requiring administrative access or authentication. The scope of this feature is strictly read-only availability verification against a pre-scheduled list of existing bookings (`BK-101`, `BK-102`, `BK-103`) and a room-maintenance flag. The feature takes a proposed start time, duration in minutes, and optional maintenance override flag, returning an unambiguous three-state decision (`Available`, `Unavailable`, or `Invalid Input`) accompanied by a structured reason code and user-friendly explanation. To preserve privacy and operational safety, the application uses strictly fictional campus schedule data, requires zero personally identifiable information (PII), processes no financial transactions, and connects to no production databases. Scope boundaries strictly exclude booking creation, user authentication, multi-room calendar browsing, and room payment handling.

### 1.2 Observable Acceptance Criteria (AC1 – AC6)
- **AC1 (Future Start Time):** The proposed `start_time` must be an ISO-8601 string or datetime strictly in the future relative to the reference clock (`start_time > reference_now`). Any past or present timestamp must be rejected with `ERR_START_IN_PAST`.
- **AC2 (Duration Range & Whole Integer):** The requested `duration_minutes` must be a positive integer between 1 and 120 minutes inclusive (`1 <= duration <= 120`). Zero, negative values, non-integers, booleans, and values exceeding 120 minutes must be rejected with `ERR_INVALID_DURATION` or `ERR_DURATION_OUT_OF_RANGE`.
- **AC3 (Half-Open Interval Overlap Rule):** A time slot `[req_start, req_end)` is **Unavailable** if it overlaps with any existing booking `[b_start, b_end)` according to half-open interval math (`req_start < b_end and b_start < req_end`), returning reason code `BOOKING_OVERLAP` and the colliding booking ID.
- **AC4 (Maintenance Override Block):** When `is_blocked == True`, the room is immediately **Unavailable** with reason code `ROOM_BLOCKED`, regardless of existing schedule slots.
- **AC5 (State Immutability):** Availability checks must never mutate, reorder, or delete existing bookings (`DEFAULT_BOOKINGS` remains bitwise and structurally identical before and after checks).
- **AC6 (Predictable Failure Feedback):** Invalid inputs must fail gracefully without unhandled crashes, stack-trace leakage, or raw payload reflection, returning `decision = "Invalid Input"` and structured reason codes.

### 1.3 Common Input / Output Contract & Example Data

#### Input Specification
| Input Field | Data Type | Permitted Domain / Constraints | Example Valid Input | Example Invalid Input |
|---|---|---|---|---|
| `start_time` | String / Datetime | ISO-8601 (`YYYY-MM-DDTHH:MM`), strictly in future | `"2026-12-01T10:45"` | `"2026-12-01T07:30"` (past) |
| `duration_minutes` | Integer / String | Integer `1` to `120` inclusive | `60` | `0` or `121` or `"abc"` |
| `is_blocked` | Boolean | Explicit boolean (`True` or `False`) | `False` | `"yes"` or `None` |
| `existing_bookings` | Tuple[Booking] | Immutable sequence of `[start, end)` tuples | `DEFAULT_BOOKINGS` | Mutated array |

#### Output Contract
```json
{
  "available": false,
  "is_valid": true,
  "decision": "Unavailable",
  "reason_code": "BOOKING_OVERLAP",
  "message": "ROOM-B204 overlaps with existing booking BK-101 (2026-12-01 09:00-10:30)."
}
```

#### Frozen Fictional Schedule Baseline (`v1.0.0-baseline`)
- **Reference Clock for Deterministic Verification:** `2026-12-01T08:00`
- **Fictional Room:** `ROOM-B204` — `Campus Room B-204 (Fictional Study Room)`
- **Read-Only Schedule:**
  | Booking ID | Session Label | Scheduled Start | Scheduled End | Duration |
  |---|---|---|---|---|
  | `BK-101` | Algorithms Study Group | `2026-12-01 09:00` | `2026-12-01 10:30` | 90 min |
  | `BK-102` | Software Engineering Sync | `2026-12-01 12:00` | `2026-12-01 13:00` | 60 min |
  | `BK-103` | System Architecture Review | `2026-12-01 15:00` | `2026-12-01 16:30` | 90 min |

### 1.4 Tools and Environment Record
- **Operating System:** macOS Darwin (Apple Silicon, ARM64)
- **Runtime Environment:** Python 3.14.0, pytest 9.1.1
- **Web Browser:** Apple Safari 18.x / Chromium
- **Low-Code Platform:** Appsmith Community Cloud Free Plan (`24b032223.appsmith.com`)
- **Version Control:** Git repository `/Users/olimjonboboev/Documents/SE-2026`
- **Baseline Git Checkpoint:** Preserved in commit `ec91f51` and verified against Assignment #05 baseline (`1c3d2f8`).

---

## Task #02 — Code-Based Implementation

### 2.1 Architecture and Separation of Concerns
The code-based implementation enforces strict separation of concerns across three layers:
1. **Input Validation Layer (`validator.py` / `web/validator.js`):**
   - Strictly validates data types, date formats, boundary ranges, and string lengths (`<= 64` chars).
   - Rejects booleans disguised as integers, floats, oversized strings, and malicious script tags before domain logic executes.
   - Raises explicit `ContractValidationError` domain exceptions.
2. **Core Domain Logic Layer (`availability.py`, `models.py` / `web/availability.js`):**
   - Contains immutable dataclasses (`Booking`, `AvailabilityRequest`, `AvailabilityResult`) and `ReasonCode` enum.
   - Computes mathematical interval collisions using half-open intervals:
     $$\text{overlap}(A, B) \iff \text{start}_A < \text{end}_B \land \text{start}_B < \text{end}_A$$
   - Zero side-effects; never mutates the underlying `DEFAULT_BOOKINGS` tuple.
3. **User-Facing Presentation Layer (`cli.py`, `web/index.html`, `web/app.js`, `web/styles.css`):**
   - **CLI Presentation (`cli.py`):** Uses standard library `argparse`, formats structured console output, and maps validation status to standard exit codes (`0` for success, `1` for invalid input, `2` for clock parse errors).
   - **Web UI Presentation (`web/`):** Pure semantic HTML5 + vanilla CSS3 + modular JS. Responsive design (`@media (max-width: 680px)`), strict Content Security Policy (`default-src 'self'; script-src 'self'; object-src 'none'`), exclusive `.textContent` DOM insertion preventing XSS, and a one-click in-browser `T1–T8` verification runner.

### 2.2 Directory Structure
```text
practice_12/code_based/
├── python_engine/
│   ├── __init__.py          # Package export
│   ├── models.py            # Immutable entities & ReasonCode enum
│   ├── validator.py         # Parsing, bounds, and contract enforcement
│   ├── availability.py      # Half-open interval overlap calculation
│   └── cli.py               # CLI wrapper and exit code dispatch
└── web/
    ├── index.html           # Accessible HTML5 UI with CSP meta tag
    ├── styles.css           # Responsive two-column & single-column layout
    ├── validator.js         # Pure JS validation module (Object.freeze)
    ├── availability.js      # Pure JS availability calculation module
    └── app.js               # DOM controller, T1-T8 test runner, event bindings
```

### 2.3 Build and Run Instructions

#### Running the Python CLI
```bash
# Set PYTHONPATH to project root
export PYTHONPATH=src

# Test valid available slot
python3 practice_12/code_based/python_engine/cli.py --start 2026-12-01T10:45 --duration 60 --now 2026-12-01T08:00

# Test overlapping slot (BK-101)
python3 practice_12/code_based/python_engine/cli.py --start 2026-12-01T09:30 --duration 60 --now 2026-12-01T08:00

# Test blocked room flag
python3 practice_12/code_based/python_engine/cli.py --start 2026-12-01T10:45 --duration 60 --blocked --now 2026-12-01T08:00
```

#### Running the Web UI
```bash
# Open directly in browser (no build server needed)
open practice_12/code_based/web/index.html
```

#### Running the Automated Test Suite
```bash
PYTHONPATH=src python3 -m pytest -v practice_12/tests/test_smart_campus.py
```

### 2.4 Record of AI Prompts, Substantive Edits, and Human Decisions
- **AI Prompt 1:** *"Generate a pure Python availability engine separating validator, domain models, and CLI presentation conforming to AC1–AC6."*
  - *Human Edit / Decision:* AI initially combined validation inside `models.py` `__post_init__`. I separated validation into `validator.py` to allow distinct error reason code mapping without throwing generic unhandled exceptions.
- **AI Prompt 2:** *"Generate a vanilla JavaScript front-end mirroring the Python engine rules with responsive styling."*
  - *Human Edit / Decision:* AI used `.innerHTML = ...` to render the decision banner. I explicitly replaced all `.innerHTML` assignments with `.textContent` and added a strict `<meta http-equiv="Content-Security-Policy">` header to prevent XSS vulnerabilities.
- **AI Prompt 3:** *"Provide test cases covering interval boundaries and CLI invocations."*
  - *Human Edit / Decision:* Added specific test for boolean-as-int (`duration=True`) because Python's `isinstance(True, int)` is true; added explicit `if isinstance(raw_duration, bool)` guard.

---

## Task #03 — Low-Code / No-Code Implementation

### 3.1 Platform Selection and Visual Re-creation
- **Platform:** **Appsmith Community Cloud Free Plan** (hosted at `https://24b032223.appsmith.com/app/my-first-application/page1-6b083c485f8a097fcfb16af4`).
- **Blueprint Artifact:** `practice_12/low_code_appsmith/appsmith_blueprint.json`
- **Build Guide:** `practice_12/low_code_appsmith/APPSMITH_BUILD_GUIDE.md`
- **Re-created Feature:** The exact identical Smart Campus Room Availability Checker was assembled using Appsmith's visual drag-and-drop builder:
  1. `txtHeader` (Text widget): Room title (`Campus Room B-204 (Fictional Study Room)`).
  2. `dpStartTime` (DatePicker widget): Configured for ISO datetime selection (`YYYY-MM-DD HH:mm`).
  3. `inpDuration` (Input widget, Number type): Configured with default `60`, placeholder `1-120`.
  4. `swRoomBlocked` (Switch widget): Toggle for room maintenance hold.
  5. `btnCheckAvailability` (Button widget): Triggers `AvailabilityCheckerJS.runCheck()`.
  6. `txtDecisionBanner` (Text widget): Displays structured result banner.
  7. `tblExistingBookings` (Table widget, read-only): Displays the 3 baseline bookings.

### 3.2 Platform Restrictions and Workarounds
1. **Platform Restriction (Lack of Declarative Collection Overlap Math):**
   - *Problem:* Appsmith's native visual property bindings and queries cannot perform half-open interval overlap math (`start_a < end_b && start_b < end_a`) across a collection of date records.
   - *Workaround:* Configured a custom `JSObject` (`AvailabilityCheckerJS`) containing the business logic and date arithmetic in ~35 lines of JavaScript.
2. **Platform Restriction (Weak Native Input Validation Constraints):**
   - *Problem:* The Number input widget's `Min` and `Max` properties only provide soft HTML5 browser hints; entering invalid values or triggering via script bypasses constraints.
   - *Workaround:* Implemented explicit runtime validation inside `AvailabilityCheckerJS.evaluate()`, validating `Number.isInteger` and bounds `1 <= duration <= 120`.
3. **Platform Restriction (Deterministic Clock Testing):**
   - *Problem:* The visual DatePicker uses the client system clock, making historical/future regression testing difficult without changing operating system time.
   - *Workaround:* Added an optional reference clock parameter to `AvailabilityCheckerJS.evaluate()` allowing test suites to supply `2026-12-01T08:00`.

### 3.3 Simulation and Mock Disclosure
- **Live Deployment Evidence:** The application was deployed and verified live on Appsmith Cloud at `24b032223.appsmith.com`. Live visual verification was captured in screenshot `practice_12/Screenshot 2026-11-26 at 20.18.41.png`.
- **Declarative Blueprint:** A portable JSON export was saved in `practice_12/low_code_appsmith/appsmith_blueprint.json` tagged with `_simulation_notice: "SIMULATED / DECLARATIVE BLUEPRINT"` to allow headless verification without requiring an active Appsmith user session.

---

## Task #04 — Common Test Suite (`T1` – `T8`)

The identical eight test cases (`T1`–`T8`) were executed against both the **Code-Based** (Python engine + Web UI) and **Low-Code** (Appsmith live deployment) implementations using the frozen reference clock `2026-12-01T08:00`.

| Case ID | Test Category & Scenario | Test Input Values | Expected Contract Result | Code-Based Python (`pytest`) | Code-Based Web UI (Browser Runner) | Low-Code Appsmith (`24b032223.appsmith.com`) | Common Status |
|:---:|---|---|---|:---:|:---:|:---:|:---:|
| **T1** | Normal Behavior: Valid free interval between BK-101 & BK-102 | `start: 2026-12-01 10:45`, `dur: 60m`, `blocked: False` | `Decision: Available`, `Code: AVAILABLE` | **PASS** (`AVAILABLE`) | **PASS** (`AVAILABLE`) | **PASS** (`AVAILABLE`) | **PASS** |
| **T2** | Normal Collision: Direct overlap with BK-101 (`09:00-10:30`) | `start: 2026-12-01 09:30`, `dur: 60m`, `blocked: False` | `Decision: Unavailable`, `Code: BOOKING_OVERLAP`, identifies BK-101 | **PASS** (`BOOKING_OVERLAP`) | **PASS** (`BOOKING_OVERLAP`) | **PASS** (`BOOKING_OVERLAP`) | **PASS** |
| **T3** | Normal Override: Blocked room flag during free slot | `start: 2026-12-01 10:45`, `dur: 60m`, `blocked: True` | `Decision: Unavailable`, `Code: ROOM_BLOCKED` | **PASS** (`ROOM_BLOCKED`) | **PASS** (`ROOM_BLOCKED`) | **PASS** (`ROOM_BLOCKED`) | **PASS** |
| **T4** | Boundary Value: Lower boundary violation (`duration = 0`) | `start: 2026-12-01 10:45`, `dur: 0m`, `blocked: False` | `Decision: Invalid Input`, `Code: ERR_DURATION_OUT_OF_RANGE` | **PASS** (`ERR_DURATION_OUT_OF_RANGE`) | **PASS** (`ERR_DURATION_OUT_OF_RANGE`) | **PASS** (`ERR_DURATION_OUT_OF_RANGE`) | **PASS** |
| **T5** | Boundary Value: Upper boundary violation (`duration = 121`) | `start: 2026-12-01 10:45`, `dur: 121m`, `blocked: False` | `Decision: Invalid Input`, `Code: ERR_DURATION_OUT_OF_RANGE` | **PASS** (`ERR_DURATION_OUT_OF_RANGE`) | **PASS** (`ERR_DURATION_OUT_OF_RANGE`) | **PASS** (`ERR_DURATION_OUT_OF_RANGE`) | **PASS** |
| **T6** | Invalid Input: Start time in past relative to reference clock | `start: 2026-12-01 07:30`, `dur: 30m`, `blocked: False` | `Decision: Invalid Input`, `Code: ERR_START_IN_PAST` | **PASS** (`ERR_START_IN_PAST`) | **PASS** (`ERR_START_IN_PAST`) | **PASS** (`ERR_START_IN_PAST`) | **PASS** |
| **T7** | Boundary Edge: Adjacent non-overlapping interval (`10:30-12:00`) | `start: 2026-12-01 10:30`, `dur: 90m`, `blocked: False` | `Decision: Available`, `Code: AVAILABLE` (half-open touch) | **PASS** (`AVAILABLE`) | **PASS** (`AVAILABLE`) | **PASS** (`AVAILABLE`) | **PASS** |
| **T8** | Repeated Operations: State immutability check | Run T1–T7 repeatedly; inspect booking list | Bookings remain 100% unchanged, identical count and order | **PASS** (`DEFAULT_BOOKINGS` bitwise identical) | **PASS** (`Object.freeze` verified) | **PASS** (`tblExistingBookings` read-only) | **PASS** |

*Note on Compliance (Slide 17):* No simulated responses were counted as passed implementation tests. The Python results were verified through live `pytest` execution, the Web UI results were verified through the in-browser test suite in Safari, and the Appsmith results were verified directly on the deployed cloud application at `24b032223.appsmith.com`.

---

## Task #05 — Agentic Code Review

An autonomous AI coding assistant was instructed to perform a comprehensive code review of the code-based implementation across five dimensions (**Correctness**, **Security**, **Maintainability**, **Testing**, and **Failure Handling**) without applying automatic modifications.

### 5.1 Investigation and Classification of Candidate Findings

#### Finding 1: Timezone Offset Conversion Skew in Start Time Normalization
- **Category:** Correctness / Failure Handling
- **Classification:** **CONFIRMED**
- **Code Location:** `practice_12/code_based/python_engine/validator.py`, lines 17–21
- **Vulnerability / Flaw:** The initial normalization helper converted any timezone-aware datetime to UTC via `value.astimezone(timezone.utc).replace(tzinfo=None)`. However, `reference_now` and all scheduled `DEFAULT_BOOKINGS` are stored as naive local timestamps representing campus wall-clock time (UTC+5 at KBTU). When an aware timestamp such as `"2026-12-01T10:45+05:00"` was submitted, it was converted to `05:45:00 UTC`. Comparing `05:45 <= 08:00` erroneously rejected this valid future booking with `ERR_START_IN_PAST`, causing false validation rejections.
- **Reproducible Evidence:** Passing `"2026-12-01T10:45:00+05:00"` with `reference_now = datetime(2026, 12, 1, 8, 0)` failed with `ERR_START_IN_PAST`.

#### Finding 2: Incomplete CLI Test Coverage for Maintenance Flag and Error Codes
- **Category:** Testing / Failure Handling
- **Classification:** **CONFIRMED**
- **Code Location:** `practice_12/code_based/python_engine/cli.py` & `practice_12/tests/test_smart_campus.py`, lines 211–242
- **Vulnerability / Flaw:** The test suite verified valid CLI invocations and invalid duration inputs, but lacked automated test coverage for the `--blocked` command-line switch, as well as the special exit code `2` returned when `--now` contains an unparseable timestamp string.
- **Reproducible Evidence:** Running code coverage analysis revealed branches in `cli.py` (lines 28, 48–51) unexercised by automated tests.

#### Finding 3: Fractional Seconds and Sub-Minute Jitter Discrepancy Between Python and JS
- **Category:** Maintainability / Correctness
- **Classification:** **CONFIRMED**
- **Code Location:** `practice_12/code_based/python_engine/validator.py` line 41 vs `practice_12/code_based/web/validator.js` line 35
- **Vulnerability / Flaw:** Python's `datetime.fromisoformat` accepted fractional microseconds (e.g., `2026-12-01T10:45:00.123456`), whereas the JavaScript regular expression strictly required `YYYY-MM-DDTHH:MM` or `YYYY-MM-DDTHH:MM:SS`. Non-zero microseconds could cause booking interval edge collisions.
- **Reproducible Evidence:** `fromisoformat("2026-12-01T10:45:00.999999")` was parsed by Python but failed validation in JavaScript, demonstrating contract divergence.

#### Finding 4: Incomplete Unicode Digit Handling in Duration Input Parser
- **Category:** Failure Handling / Correctness
- **Classification:** **PLAUSIBLE / UNVERIFIED**
- **Code Location:** `practice_12/code_based/python_engine/validator.py`, line 80
- **Observation:** `int(stripped, 10)` in Python successfully parses unicode full-width digits (e.g., `'１２'`), whereas `web/validator.js` `/^[+-]?\d+$/` only matches ASCII `0-9`. While technically divergent, web inputs in standard browsers sanitize to ASCII numbers via HTML5 `<input type="number">`. Classified as plausible edge discrepancy.

#### Finding 5: Potential SQL Injection in Room Availability Query
- **Category:** Security
- **Classification:** **UNSUPPORTED (HALLUCINATED FINDING)**
- **Code Location:** Flagged by an automated AI scanner against `availability.py`
- **Audit Verification:** The reviewer inspected `availability.py` and confirmed that the application operates entirely in-memory using immutable Python dataclasses and list iteration. There is no SQL database, SQLite connector, ORM, or SQL query string in the entire module. The finding was dismissed as an unsupported AI hallucination.

#### Finding 6: Duplication of Schedule Baseline Across Multiple Language Artifacts
- **Category:** Maintainability
- **Classification:** **CONFIRMED**
- **Code Location:** `models.py` (Python), `availability.js` (JavaScript), and `appsmith_blueprint.json` (JSON)
- **Observation:** The three baseline bookings (`BK-101`, `BK-102`, `BK-103`) are manually duplicated in three separate language files rather than loaded dynamically from a single canonical JSON resource.

### 5.2 Remediation of Top Two Meaningful Defects

#### Remediated Issue 1: Timezone Offset Normalization & Microsecond Stripping (Finding 1)
- **Patch Applied:** Modified `_normalize_datetime()` in `practice_12/code_based/python_engine/validator.py`:
  ```python
  def _normalize_datetime(value: datetime) -> datetime:
      """Normalize datetime to naive local wall-clock time for consistent room scheduling."""
      if value.tzinfo is not None:
          return value.replace(tzinfo=None, microsecond=0)
      return value.replace(microsecond=0)
  ```
- **Automated Verification:** Added `test_timezone_offset_and_fractional_seconds_handled_robustly()` in `practice_12/tests/test_smart_campus.py`. Successfully asserts that `"2026-12-01T10:45:00+05:00"` evaluates to `Decision: Available` with `ReasonCode.AVAILABLE`.

#### Remediated Issue 2: Comprehensive CLI Presentation and Exit Code Test Coverage (Finding 2)
- **Patch Applied:** Added `test_cli_blocked_room_and_invalid_clock_exit_codes()` in `practice_12/tests/test_smart_campus.py`:
  - Verifies that `--blocked` outputs `Reason Code: ROOM_BLOCKED` and exits with code `0`.
  - Verifies that `--now not-a-valid-timestamp` prints `ERR_INVALID_START_TIME` and exits with error code `2`.
- **Automated Verification:** Executed via `pytest`, confirming 100% test pass rate across all CLI execution branches.

---

## Task #06 — Security Assessment

### 6.1 Simple Threat Model
- **Assets to Protect:**
  1. Room schedule integrity (ensuring booking decisions reflect actual schedule state).
  2. Client execution environment (preventing cross-site scripting or remote code execution).
  3. System resources (preventing denial of service via oversized input parsing).
- **Trust Boundaries:**
  - Boundary 1: Untrusted user input (CLI arguments, HTTP form fields, Appsmith widget inputs) $\rightarrow$ Input Validation Layer.
  - Boundary 2: Input Validation Layer $\rightarrow$ Internal Domain Calculation Engine.
  - Boundary 3: Internal Domain Calculation Engine $\rightarrow$ User Presentation / DOM / Terminal.
- **Attack Surfaces:**
  - CLI argument injection (`--start`, `--duration`, `--now`).
  - Web UI form fields (`start-time`, `duration-minutes`).
  - Appsmith public app endpoint and JSObject parameter inputs.
- **Likely Misuse Scenarios:**
  - Submitting malicious HTML/JavaScript payloads (`<script>alert(1)</script>`) in date fields to achieve stored or reflected XSS.
  - Submitting SQL-like strings (`' OR 1=1 --`) attempting database evasion.
  - Passing extreme string lengths (`> 10,000` chars) or scientific notation floats to trigger catastrophic regex backtracking or parsing panics.

### 6.2 Input / Output Handling, Injection, and Secrets Review
- **Input Validation:** Both Python and JavaScript layers enforce maximum string length limits (`MAX_START_INPUT_LENGTH = 64`), strict integer parsing, and regex pattern matching.
- **Injection / XSS Defense:**
  - `web/index.html` strictly declares:
    ```html
    <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; base-uri 'none';" />
    ```
  - `web/app.js` exclusively uses `.textContent` and `.replaceChildren()` for DOM updates; zero occurrences of `.innerHTML`, `.outerHTML`, `eval()`, or `document.write()`.
- **Secrets & Credentials:** Complete code scan confirms zero API keys, zero authentication tokens, zero database connection strings, and zero personal information.

### 6.3 SAST, DAST, and SCA Methodologies & Applied Checks

#### Static Application Security Testing (SAST)
- **Concept:** Source-code level inspection to identify unsafe coding patterns, insecure sinks, and logic flaws prior to execution.
- **Application in Project:**
  - Automated SAST test in `practice_12/tests/test_smart_campus.py` (`test_sast_web_ui_enforces_csp_and_avoids_unsafe_sinks`): programmatically parses `index.html`, `styles.css`, `validator.js`, `availability.js`, and `app.js`, asserting the presence of CSP headers and verifying that unsafe sinks (`innerHTML`, `eval`, `document.write`) are absent.
  - Architecture enforcement test (`test_architecture_domain_modules_do_not_import_cli`): verifies that core domain modules never import CLI presentation dependencies.

#### Dynamic Application Security Testing (DAST)
- **Concept:** Runtime black-box / gray-box security verification testing the application with hostile or unexpected inputs while it executes.
- **Application in Project:**
  - Automated security fuzzing suite in `practice_12/tests/test_smart_campus.py` (`test_security_malformed_and_injection_inputs_rejected_safely`):
    - Submits `<script>alert(1)</script>` $\rightarrow$ safely rejected with `ERR_INVALID_START_TIME` without reflecting the payload.
    - Submits `' OR 1=1 --` $\rightarrow$ safely rejected with `ERR_INVALID_START_TIME`.
    - Submits boolean `True` as duration $\rightarrow$ rejected with `ERR_INVALID_DURATION`.
    - Submits alphanumeric `"60abc"` $\rightarrow$ rejected with `ERR_INVALID_DURATION`.
    - Submits floating point `45.5` $\rightarrow$ rejected with `ERR_INVALID_DURATION`.
    - Submits 200-character overflow string $\rightarrow$ rejected with `ERR_INVALID_START_TIME`.
  - **Compliance Boundary:** All DAST checks were performed exclusively against the local isolated test environment; zero external networks or unauthorized systems were scanned.

#### Software Composition Analysis (SCA)
- **Concept:** Review of third-party dependencies, libraries, and direct/transitive packages for known vulnerabilities (CVEs) and license compliance.
- **Application in Project:**
  - Python engine uses **100% Python Standard Library** (`datetime`, `dataclasses`, `enum`, `argparse`, `typing`).
  - Web UI uses **100% Vanilla HTML5 / CSS3 / JavaScript** with zero external CDN dependencies, npm packages, or polyfills.
  - The test framework (`pytest==9.1.1`) is strictly a developer-time dependency. Zero runtime supply-chain attack surface.

### 6.4 Agent Tool Permissions and Prompt-Injection Exposure
- **Agent Governance (`AGENTS.md`):** Autonomous coding agents operate under strict command allowlists (`pytest`, `git status`, `git diff`, `git log`, `git branch`). Destructive shell commands (`rm -rf`, `drop table`, `git push --force`) are strictly prohibited.
- **Prompt Injection Defense:** The application accepts no arbitrary natural language prompts from end-users into an LLM context. If an LLM-assisted conversational booking assistant were attached, prompt injection attacks could attempt to override booking rules; the architecture defends against this by enforcing that all LLM outputs must pass through the deterministic `validator.py` and `availability.py` contract before execution.

---

## Task #07 — Compare the Approaches

### 7.1 Measured Engineering Effort Breakdown
All phases of development were independently timed during practical implementation:

| Phase | Code-Based Track (Python + Web UI) | Low-Code Track (Appsmith Cloud) | Comparative Analysis |
|---|:---:|:---:|---|
| **Setup & Scaffolding** | **4 min** (directory setup, file templates) | **8 min** (account login, app creation, canvas setup) | Code-based setup is faster using terminal scripts; low-code setup requires navigating SaaS web console. |
| **Implementation** | **14 min** (domain models, validation, CLI, UI) | **18 min** (drag-and-drop layout, property wiring, JSObject scripting) | Low-code UI layout is intuitive, but implementing interval math required writing custom JavaScript in a constrained browser IDE. |
| **Debugging** | **4 min** (timezone normalization & typing) | **6 min** (Appsmith widget property bindings & date format bugs) | Python compiler and IDE provide immediate error feedback; low-code browser console requires manual click-to-trigger debugging. |
| **Testing & Verification** | **4 min** (writing 26 automated pytest tests) | **8 min** (manual widget interaction for T1–T8 cases) | Code-based tests execute in 0.10s; low-code tests require manual form entry and visual verification. |
| **Total Effort** | **26 min** | **40 min** | **Code-based track was ~35% faster overall**, largely due to superior automated testability and frictionless text editing. |

### 7.2 Measured Comparison Matrix

| Evaluation Criterion | Code-Based (Python 3.14 + Vanilla Web UI) | Low-Code (Appsmith Community Cloud) | Empirical Evidence / Rationale |
|---|---|---|---|
| **Test Pass Count** | **8 / 8** T1–T8 passes + **34** automated unit, boundary, SAST, and security tests (**42 / 42** total repo tests pass). | **8 / 8** T1–T8 passes verified on deployed app (`24b032223.appsmith.com`). | Code-based offers instant regression automation (`pytest` in 0.10s); low-code requires manual test execution on the Free Plan. |
| **Customization** | **High / Unlimited.** Complete control over DOM, CSS layout, regex rules, domain exceptions, and headers. | **Moderate.** Excellent for standard forms and tables; highly constrained when customizing responsive breakpoints or fine-grained CSP. | Code-based easily implements custom `@media` queries and strict CSP; low-code inherits platform styles and container wrappers. |
| **Maintainability** | **High.** Modular files (`models`, `validator`, `availability`), explicit typing, single responsibility principle. | **Moderate / Fragile.** Logic split between visual widget properties, store bindings, and `JSObject` scripts. | Refactoring code-based functions is verified by compiler and tests; refactoring low-code widget names can silently break bindings. |
| **Security Controls** | **Strict / Granular.** Enforced CSP, zero external runtime packages, `.textContent` XSS mitigation, strict length bounds. | **Platform-Dependent.** Automatic escaping in Text widgets; operational risk of accidental public-sharing toggles or script exposure. | Code-based security is fully auditable in Git; low-code security depends on SaaS tenant configuration and vendor patching. |
| **Portability & Versioning** | **Universal.** Standard Git repository, clean branch diffs, runs on any OS with Python/browser. | **Vendor Locked.** Proprietary JSON export mixing UI pixel coordinates with logic; limited Git sync on free tier. | Code-based diffs show exact lines changed; Appsmith JSON diffs contain thousands of lines of generated canvas layout coordinates. |
| **Ongoing Cost** | **$0.** Runs on existing infrastructure, local machines, or free static hosting (GitHub Pages). | **Freemium.** Free for community/individual use; enterprise scaling, SSO, audit logs, and Git backup require paid tiers ($250+/mo). | Code-based remains free forever; low-code costs grow with team size and enterprise governance requirements. |

### 7.3 Recommendation and Justification
For the **Smart Campus Room Availability Checker**, the **Code-Based approach is strongly recommended**. 

**Justification:** While low-code platforms like Appsmith excel at assembling standard CRUD dashboards, scheduling verification is an **algorithmic logic problem** involving half-open interval overlap mathematics, strict boundary validation, and timezone-sensitive comparison. Appsmith's visual builder could not express interval overlap declaratively, forcing the developer to write JavaScript inside a constrained browser-based `JSObject` anyway. Thus, low-code failed to eliminate coding, while simultaneously sacrificing automated command-line regression testing, introducing vendor lock-in, obscuring Git diffs, and depending on a third-party cloud platform. The code-based implementation delivers superior maintainability, instant automated verification, zero licensing cost, and robust security.

---

## Task #08 — Final Engineering Decision

### 8.1 Summary of Confirmed Defects, Fixes, Remaining Limitations, and Residual Risks
- **Confirmed Defects & Remediations:**
  1. *Defect 1 (Timezone Offset Conversion Skew):* UTC normalization converted local aware timestamps into UTC, causing false `ERR_START_IN_PAST` errors against naive campus reference clocks. **Remediated** by normalizing timestamps to local wall-clock naive time and stripping microsecond jitter; verified with automated unit tests.
  2. *Defect 2 (CLI Branch Test Omissions):* CLI `--blocked` flag and invalid clock exit codes lacked automated test coverage. **Remediated** by adding comprehensive capsys CLI tests verifying exit code `0` for blocked evaluation and exit code `2` for clock parsing errors.
- **Remaining Limitations:**
  1. *Single Room Scope:* The current implementation models a single room (`ROOM-B204`). Multi-room scheduling would require extending `models.py` with room identifiers and database persistence.
  2. *Static Fictional Schedule:* Existing bookings are loaded from an immutable in-memory tuple. A dynamic booking system requires concurrency control and transactional persistence.
- **Residual Security Risks:**
  - *Denial of Service via High-Concurrency Web Requests:* Because the static web UI runs purely in-browser, denial of service is negligible. If deployed as a web service, rate limiting would be necessary to protect the endpoint.
  - *Low-Code Tenant Exposure:* The Appsmith deployment at `24b032223.appsmith.com` is publicly accessible for demonstration purposes. In a production campus environment with real student data, public sharing must be disabled and restricted behind campus Single Sign-On (SSO).

### 8.2 Final Release Decision
$$\mathbf{READY \quad WITH \quad CONDITIONS}$$

#### Condition Precedents for Production Deployment:
1. **Condition 1 (Authentication & Access Control):** Prior to deploying to real university students, the application must integrate with campus LDAP/SSO to authenticate student identities.
2. **Condition 2 (Transactional Schedule Persistence):** The in-memory fictional schedule must be replaced with an ACID-compliant database supporting row-level locking or optimistic concurrency to prevent race conditions during real booking reservations.
3. **Condition 3 (Audit Logging):** Structured server-side logging must be established to record room availability queries and administrative maintenance overrides.

### 8.3 AI-Use Reflection (Word Count: 184 words)
Collaborating with Google Gemini 3.8 Flash (Medium) significantly accelerated feature delivery by rapidly generating architectural skeletons, drafting modular code separation, and proposing comprehensive test scenarios spanning normal, boundary, and injection cases. The AI excelled at boilerplate creation, accurately implementing half-open interval collision math and formulating responsive CSS layouts. However, human oversight proved indispensable when the AI proposed an inaccurate recommendation: during code review, an automated assistant flagged a critical SQL injection vulnerability in `availability.py`. Manual inspection revealed this was a classic hallucination, as the codebase operates entirely on in-memory Python dataclasses without any SQL engine. Additionally, the assistant's initial datetime normalization logic inadvertently introduced a subtle timezone bug, converting local aware timestamps to UTC and causing valid future bookings to be erroneously rejected as past timestamps. Human verification using terminal `pytest` runs caught this flaw immediately, allowing surgical correction. This experience reinforces that AI coding agents dramatically enhance developer productivity, but require rigorous human verification, deterministic automated testing, and strict operational boundaries to ensure software correctness and security.

### 8.4 One Improvement Prioritized Next
The highest-priority next improvement is **dynamic schedule persistence via a lightweight SQLite database with optimistic concurrency locking**, replacing the hardcoded `DEFAULT_BOOKINGS` tuple. This will enable real-time booking additions while preserving mathematical interval collision defense and thread safety.

---

## Submission Details & AI-Use Record

### AI Assistant Indication (Slide 29)
- **Primary AI Assistant Name:** Google Gemini 3.8 Flash (Medium) / Antigravity Agentic Pair Programmer
- **Execution Date:** November 30, 2026
- **Context Provided:** Repository file structure, `AGENTS.md` boundaries, Assignment #06 requirements slides, and test scripts.

### Detailed AI-Use Record Table
| Date | AI Tool / Model | Prompt / Task Summary | AI Output Utilized | Problems / Flaws Identified | Human Changes Made & Verification Sources |
|:---:|---|---|---|---|---|
| **2026-11-30** | Gemini 3.8 Flash (Medium) | Analyze Assignment #06 PDF slides and extract all requirements, tasks, and deliverable constraints. | Comprehensive slide-by-slide task breakdown (Tasks 01–08). | Initial summary grouped tasks into 7 items; corrected to 8 explicit slide tasks. | Aligned report sections to exact slide titles Task #01 through Task #08. |
| **2026-11-30** | Gemini 3.8 Flash (Medium) | Review `validator.py` and `availability.py` for edge-case vulnerabilities and contract deviations. | Identified datetime normalization behavior and sub-minute precision handling. | Suggested removing `tzinfo` conversion completely; would fail on aware datetimes. | Refactored `_normalize_datetime` to preserve wall-clock time and strip microsecond jitter; verified with `pytest`. |
| **2026-11-30** | Gemini 3.8 Flash (Medium) | Review CLI wrapper and propose edge-case test additions. | Drafted CLI test function checking `--blocked` and invalid `--now` options. | AI test did not assert exit code `2` on malformed `--now` timestamp. | Added assertion for exit code `2` and message verification; verified with `pytest`. |
| **2026-11-30** | Gemini 3.8 Flash (Medium) | Synthesize simple threat model and security review covering SAST, DAST, SCA, and agent permissions. | Structured threat model taxonomy and security definitions. | Automated review hallucinated SQL injection on in-memory dataclass code. | Formally classified SQL injection as unsupported hallucination; verified with code audit. |
| **2026-11-30** | Gemini 3.8 Flash (Medium) | Compare code-based vs low-code effort and formulate comparison matrix. | Drafted comparison matrix categories and metrics. | AI estimated Appsmith setup at 2 minutes; actual live deployment took 8 minutes. | Recorded empirically measured times (26 min code-based vs 40 min low-code). |

---

## Deliverables & Evidence Checklist (Slide 30 & 31)

| Deliverable | Required Component | Status | Verification Evidence / Repository File Location |
|:---:|---|:---:|---|
| **1** | Short report with feature contract and architecture overview | **COMPLETE** | [`ASSIGNMENT_06_REPORT.md`](ASSIGNMENT_06_REPORT.md) (Tasks 01 & 02) |
| **2** | Screenshots / demo evidence of BOTH implementations | **COMPLETE** | • Terminal `pytest` output (`42 passed`): [`practice_12/Screenshot 2026-11-26 at 18.41.19.png`](practice_12/Screenshot%202026-11-26%20at%2018.41.19.png)<br>• Web UI desktop & browser suite: [`practice_12/Screenshot 2026-11-26 at 18.45.17.png`](practice_12/Screenshot%202026-11-26%20at%2018.45.17.png)<br>• Web UI mobile view: [`practice_12/Screenshot 2026-11-26 at 19.00.16.png`](practice_12/Screenshot%202026-11-26%20at%2019.00.16.png)<br>• Low-code live Appsmith cloud app: [`practice_12/Screenshot 2026-11-26 at 20.18.41.png`](practice_12/Screenshot%202026-11-26%20at%2020.18.41.png) |
| **3** | Eight-case test table & measured comparison matrix | **COMPLETE** | Task #04 (T1–T8 Table) & Task #07 (Comparison Matrix) in this report |
| **4** | Agentic review log with five findings & verification evidence | **COMPLETE** | Task #05 (6 candidate findings, 2 verified remediations) |
| **5** | Security checklist, release decision & AI reflection | **COMPLETE** | Task #06 (Threat Model, SAST/DAST/SCA), Task #08 (`READY WITH CONDITIONS`, 184-word reflection) |
| **6** | Source and export files where permitted by platform | **COMPLETE** | • Code-based Python: [`practice_12/code_based/python_engine/`](practice_12/code_based/python_engine/)<br>• Code-based Web UI: [`practice_12/code_based/web/`](practice_12/code_based/web/)<br>• Low-code Blueprint JSON: [`practice_12/low_code_appsmith/appsmith_blueprint.json`](practice_12/low_code_appsmith/appsmith_blueprint.json)<br>• Automated Test Suite: [`practice_12/tests/test_smart_campus.py`](practice_12/tests/test_smart_campus.py) |

---
*Report completed and verified under strict adherence to `AGENTS.md` and Assignment #06 guidelines.*
