# Software Engineering — Assignment #06 Submission Package

- **Student:** Olimjon Boboev (ID: `24B032223`)
- **Course / Section:** Software Engineering (Fall 2026), Section Thursday 14:00 – 17:00
- **Institution:** Kazakh-British Technical University (KBTU)
- **Assignment:** Assignment #06
- **Deadline:** November 30, 2026 23:59:59
- **Chosen Application:** Smart Campus Room Availability Checker (`ROOM-B204`)
- **Live Low-Code Appsmith Deployment:** [https://24b032223.appsmith.com/app/my-first-application/page1-6b083c485f8a097fcfb16af4](https://24b032223.appsmith.com/app/my-first-application/page1-6b083c485f8a097fcfb16af4)
- **GitHub Repository:** [https://github.com/olimjonboboev/SE-2026](https://github.com/olimjonboboev/SE-2026)

---

## Deliverables in this Package

1. **Official PDF Submission Report (for Teams):**
   - [`Software_Engineering_Assignment_06_Olimjon_Boboev_Report.pdf`](Software_Engineering_Assignment_06_Olimjon_Boboev_Report.pdf)
   *(11-page complete audit report covering Tasks #01 through #08, Acceptance Criteria, Test Tables, Agentic Review, Security Threat Model, Comparison Matrix, Release Decision, AI Reflection, and embedded evidence screenshots)*

2. **Master Markdown Report:**
   - [`ASSIGNMENT_06_REPORT.md`](ASSIGNMENT_06_REPORT.md)

3. **Standalone Print-Ready HTML Report:**
   - [`ASSIGNMENT_06_REPORT.html`](ASSIGNMENT_06_REPORT.html)

4. **Code-Based Implementation:**
   - [`code_based/python_engine/`](code_based/python_engine/):
     - `models.py`: Immutable domain entities (`Booking`, `AvailabilityRequest`, `AvailabilityResult`) and `ReasonCode` enum.
     - `validator.py`: Strict date, type, boundary, and length parsing with domain exceptions.
     - `availability.py`: Pure half-open interval overlap math and maintenance hold checks.
     - `cli.py`: Command-line presentation wrapper.
   - [`code_based/web/`](code_based/web/):
     - `index.html`: Responsive UI enforcing strict Content Security Policy.
     - `styles.css`: Two-column desktop and single-column mobile styling.
     - `validator.js` & `availability.js`: Pure JavaScript contract mirrors (`Object.freeze`).
     - `app.js`: DOM controller, `.textContent` updates preventing XSS, and built-in T1–T8 test runner.

5. **Low-Code Appsmith Track:**
   - [`low_code_appsmith/appsmith_blueprint.json`](low_code_appsmith/appsmith_blueprint.json): Complete declarative page export.
   - [`low_code_appsmith/APPSMITH_BUILD_GUIDE.md`](low_code_appsmith/APPSMITH_BUILD_GUIDE.md): Visual assembly guide and recorded platform limitations.

6. **Automated Verification Test Suite:**
   - [`tests/test_smart_campus.py`](tests/test_smart_campus.py): Complete contract verification (`T1`–`T8`), boundary/overlap tests, security injection fuzzing, SAST, and architecture tests.

7. **Visual Evidence Screenshots:**
   - [`screenshots/Screenshot 2026-11-26 at 18.41.19.png`](screenshots/Screenshot%202026-11-26%20at%2018.41.19.png): Pytest terminal execution (42 tests passing).
   - [`screenshots/Screenshot 2026-11-26 at 18.45.17.png`](screenshots/Screenshot%202026-11-26%20at%2018.45.17.png): Code-based Web UI desktop view and in-browser T1–T8 test results.
   - [`screenshots/Screenshot 2026-11-26 at 19.00.16.png`](screenshots/Screenshot%202026-11-26%20at%2019.00.16.png): Code-based Web UI mobile responsive view.
   - [`screenshots/Screenshot 2026-11-26 at 20.18.41.png`](screenshots/Screenshot%202026-11-26%20at%2020.18.41.png): Live Appsmith Cloud app running at `24b032223.appsmith.com`.

---

## Quickstart & Verification Commands

```bash
# 1. Run full automated test suite (42 passed)
PYTHONPATH=src python3 -m pytest -v

# 2. Run Python CLI check
python3 practice_12/code_based/python_engine/cli.py --start 2026-12-01T10:45 --duration 60 --now 2026-12-01T08:00

# 3. Open Web UI in browser
open practice_12/code_based/web/index.html
```
