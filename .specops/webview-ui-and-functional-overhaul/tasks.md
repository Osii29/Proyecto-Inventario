# Tasks: WebView2 UI & Functional Overhaul

## Task 1: Upgrade `main.py` with Categories, `ajuste` movements, Kardex, and Report Analytics
- **Status:** Completed
- **Priority:** High
- **Effort:** M
- **Dependencies:** None
- **IssueID:** None
- **Files to Modify:** `main.py`

## Task 2: Build FastAPI local backend server (`server.py`)
- **Status:** Completed
- **Priority:** High
- **Effort:** M
- **Dependencies:** Task 1
- **IssueID:** None
- **Files to Modify:** `server.py`

## Task 3: Craft `/unslop` 60 FPS WebView UI (`web/index.html`, `web/styles.css`, `web/app.js`)
- **Status:** Completed
- **Priority:** High
- **Effort:** L
- **Dependencies:** Task 2
- **IssueID:** None
- **Files to Modify:** `web/index.html`, `web/styles.css`, `web/app.js`

## Task 4: Wire native WebView2 desktop launcher in `gui.py` and update `gui.spec`
- **Status:** Completed
- **Priority:** High
- **Effort:** S
- **Dependencies:** Task 2, Task 3
- **IssueID:** None
- **Files to Modify:** `gui.py`, `gui.spec`

## Task 5: Expand unit tests (`tests/test_backend.py`) and verify API + UI end-to-end
- **Status:** Completed
- **Priority:** High
- **Effort:** M
- **Dependencies:** Task 1, Task 2, Task 3, Task 4
- **IssueID:** None
- **Files to Modify:** `tests/test_backend.py`
