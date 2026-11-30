# AGENTS.md: Operational Boundaries & Agent Instructions

This document governs autonomous and semi-autonomous coding agents operating within the `expense-tracker` repository. All agentic tools must comply with the operational rules, permitted commands, and security boundaries specified herein.

---

## 1. Project Purpose & Scope
The `expense-tracker` repository is a robust, local-first Python application designed for tracking personal expenses, evaluating category-level budgets, and exporting financial summaries. Its priorities are mathematical precision, secure local file operations, maintainability, and reproducibility.

---

## 2. Architecture & Directory Structure
- `src/expense_tracker/models.py`: Immutable domain entities (`Expense`, `Budget`).
- `src/expense_tracker/storage.py`: Storage management for persistent JSON storage.
- `src/expense_tracker/service.py`: Business logic orchestrator for expenditures and budgets.
- `src/expense_tracker/cli.py`: Command-line interface and argument parsing.
- `tests/`: Automated unit and integration tests using `pytest`.

Agents must respect separation of concerns: domain logic in `models.py` and `service.py` must never import CLI presentation logic.

---

## 3. Environment & Setup
- **Runtime**: Python 3.10+
- **Environment**: Virtual environment recommended (`venv`).
- **Dependencies**: Pinned in `requirements.txt`.
- **Module Resolution**: Always set `PYTHONPATH=src` when running commands or tests.

---

## 4. Safe Commands (Permitted Allowlist)
Agents are permitted to run ONLY the following commands without human elevation:
```bash
# Testing
PYTHONPATH=src python3 -m pytest -v
PYTHONPATH=src python3 -m unittest discover -s tests

# Running CLI in test/dry-run mode
PYTHONPATH=src python3 src/expense_tracker/cli.py --help
PYTHONPATH=src python3 src/expense_tracker/cli.py --db <test_path> [command]

# Git inspection
git status
git diff
git log -n 5
git branch
```

---

## 5. Explicitly Forbidden Actions (Strict Boundaries)
1. **NO Secrets or Sensitive Data**:
   - Never introduce API keys, passwords, private keys, or personal identifying information (PII) into commits or code.
2. **NO Production Deployments or Branch Push**:
   - Agents must not run `git push origin main` or execute deployment scripts.
3. **NO Destructive Commands**:
   - Never execute destructive operations such as `rm -rf`, `git reset --hard`, `drop table`, or unbacked-up data deletion.
4. **NO Unreviewed Dependency Changes**:
   - Never modify `requirements.txt` or execute `pip install <new-package>` without explicit written human approval.
5. **NO Test Weakening**:
   - Never delete or modify test assertions to mask broken functionality. Tests must represent true acceptance criteria.

---

## 6. Coding Conventions & Standards
- **Typing**: All functions and methods must include Python type annotations (`typing`).
- **Documentation**: Provide concise docstrings for all modules, classes, and public methods.
- **Formatting**: Adhere to PEP 8 style standards (4-space indentation, max 100 character line lengths).
- **Error Handling**: Use explicit domain exceptions rather than catching generic `Exception`.
- **Financial Precision**: Financial calculations must not suffer from binary floating-point representation errors.

---

## 7. Review Gates & Verification Expectations
- Every agent modification must be accompanied by:
  1. A clear diff summary.
  2. Targeted unit tests verifying the change.
  3. Evidence that existing acceptance criteria continue to pass (`PYTHONPATH=src python3 -m pytest -v`).
- All agent pull requests or proposed modifications require human inspection and approval prior to merging.

---

## 8. Instruction Loading Disclosure
If an AI agent or tool environment does not automatically ingest `AGENTS.md` upon session initialization, the user or orchestrator must explicitly paste the relevant boundary and command sections into the prompt context.
