# ThreatForge AI

**ThreatForge AI** is an embedded systems threat modeling and security validation platform for automotive and zonal ECU architectures. It ingests hardware architecture diagrams, AUTOSAR XML (`.arxml`) topologies, and C/C++ firmware source code, maps architectural components to firmware functions using the Hungarian algorithm, generates deterministic STRIDE threats with AND/OR attack trees, and validates exploits in a simulated HIL/QEMU testbed.

> **Current Branch:** `frontend-backend` — Full-stack integration combining the React 19 + Vite 6 Frontend and the FastAPI + Pydantic v2 + SQLAlchemy Backend.

---

## System Architecture

```mermaid
flowchart LR
    USER["Engineer / Reviewer"] --> FE["Frontend (React 19 + Vite 6)"]
    FE -->|"Axios (/api/v1)"| API["FastAPI Backend (main.py)"]
    FE -.->|"Auto-Fallback when Backend is Offline"| SIM["Local Simulation Engine (analyzer.js)"]

    subgraph BE["Backend Pipeline (Backend/app)"]
        API --> HEALTH["GET /api/v1/health"]
        API --> PIPE["POST /api/v1/pipeline/analyze"]
        API --> VAL["POST /api/v1/validation/run"]

        PIPE --> S1["Stage 1: ParserService (.arxml + C/C++ + Diagram)"]
        S1 --> S2["Stage 2: MatchingService (O(n^3) Hungarian)"]
        S2 --> S3["Stage 3: StrideService (STRIDE + Attack Trees)"]
        VAL --> S4["Stage 4: ValidationService (Virtual CAN-FD / QEMU)"]
    end

    S1 & S2 & S3 & S4 <--> SCHEMAS["Pydantic v2 Schemas"]
    DB["SQLAlchemy ORM (models/ & db/)"] -.->|"Schema & Persistence Layer"| BE
```

---

## Repository Structure

```text
Techgium/
├── README.md                              # Common full-stack documentation (this file)
├── Frontend/                              # React 19 + Vite 6 + Tailwind CSS v4 web app
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   ├── README.md
│   └── src/
│       ├── main.jsx                       # App entrypoint
│       ├── App.jsx                        # Router, workspace state, pipeline orchestration
│       ├── index.css                      # Editorial Light Theme & typography
│       ├── api/
│       │   └── threatforgeClient.js       # Axios client + Local Simulation fallback
│       ├── pages/
│       │   └── WelcomePage.jsx            # Interactive landing page & 4-stage showcase
│       ├── components/
│       │   ├── Sidebar.jsx                # Navigation, project switcher, backend status
│       │   ├── OverviewCanvas.jsx         # ECU/bus topology graph & STRIDE breakdown
│       │   ├── ArchitectureReviewView.jsx # Human-in-the-loop architecture confirmation
│       │   ├── HungarianMatchingView.jsx  # Bipartite component-to-function matching view
│       │   ├── StrideAttackTreeView.jsx   # Filterable STRIDE threats & AND/OR trees
│       │   ├── SecurityValidationView.jsx # Simulated HIL/QEMU exploit runner
│       │   ├── ExportView.jsx             # Traceability matrix & multi-format exporter
│       │   ├── IngestArtifactsView.jsx    # Artifact upload & Zone ECU sample loader
│       │   ├── NewModelModal.jsx          # New project creation modal
│       │   ├── AnimatedNumber.jsx         # Count-up metrics animation
│       │   └── Badges.jsx                 # Severity, status, and STRIDE badges
│       ├── data/
│       │   ├── embeddedModels.js          # Embedded domain presets & models
│       │   └── mockProject.js             # Default project & fallback dataset
│       └── utils/
│           └── analyzer.js                # Deterministic local simulation engine
└── Backend/                               # FastAPI + SQLAlchemy + Pydantic v2 API
    ├── README.md
    └── app/
        ├── main.py                        # FastAPI entrypoint & CORSMiddleware
        ├── api/v1/
        │   ├── router.py                  # Aggregates v1 routes under /api/v1
        │   ├── health.py                  # Liveness check endpoint
        │   ├── pipeline.py                # End-to-end 3-stage analysis endpoint
        │   └── validation.py              # Exploit simulation endpoint
        ├── core/
        │   ├── config.py                  # Settings & CORS origins
        │   └── security.py                # Random hex IDs, SHA-256, HMAC verify
        ├── db/
        │   ├── base.py                    # SQLAlchemy declarative Base
        │   └── session.py                 # Engine, SessionLocal, get_db()
        ├── models/                        # SQLAlchemy ORM tables
        │   ├── artifact.py                # Project, Artifact, Component, FirmwareFunction, HungarianMatch
        │   ├── threat.py                  # Threat
        │   └── validation.py              # Validation, ValidationResult
        ├── schemas/                       # Pydantic v2 contracts
        │   ├── health.py
        │   ├── pipeline.py
        │   ├── threat.py
        │   └── validation.py
        └── services/                      # Stateless 4-stage domain pipeline
            ├── parser_service.py
            ├── matching_service.py
            ├── stride_service.py
            └── validation_service.py
```

---

## Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend Framework** | React 19 + Vite 6 | Fast SPA rendering and modular workspace views |
| **Routing & HTTP** | `react-router-dom` v7, `axios` | Client-side routes (`/`, `/app`, `/app/:tab`) and API calls |
| **Styling & Icons** | Tailwind CSS v4, `lucide-react` | Editorial Light Theme, Merriweather + JetBrains Mono fonts |
| **Backend Framework** | FastAPI + Uvicorn | High-performance async REST API with OpenAPI docs |
| **Validation & ORM** | Pydantic v2 + SQLAlchemy | Strict request/response contracts and relational models |
| **Algorithms** | XML ElementTree, Regex AST, Kuhn-Munkres | `.arxml` parsing, C/C++ CWE scanning, `O(n^3)` bipartite matching |

---

## Frontend Deep Dive (`Frontend/`)

The frontend provides an interactive security engineering workspace with automatic resilience: on load, `threatforgeClient.checkBackendHealth()` pings `/api/v1/health`. If the FastAPI server is running, requests go to the live backend; if offline, the UI seamlessly switches to **Local Simulation Engine** mode (`utils/analyzer.js`).

### Workspace Views & Routes

| Route | Component | What It Does |
| :--- | :--- | :--- |
| `/` | `WelcomePage` | Single-scenario OTA buffer overflow flowchart (`See Error Path` vs `How ThreatForge Fixes It`), interactive 4-stage pipeline inspector, and live animated metrics. |
| `/app` | `OverviewCanvas` | Interactive ECU and bus topology graph paired with a **Component Traceability Inspector** and **STRIDE Coverage Breakdown**. |
| `/app/review` | `ArchitectureReviewView` | Step 1 human-in-the-loop review to inspect and confirm extracted components and interfaces before running STRIDE analysis. |
| `/app/matching` | `HungarianMatchingView` | Visualizes optimal 1-to-1 bipartite assignments (`O(n^3)`) between architectural/AUTOSAR components and C/C++ firmware functions with confidence scores. |
| `/app/stride` | `StrideAttackTreeView` | Filterable threat register by STRIDE category, severity, and status (`Open` / `Mitigated`) with expandable AND/OR attack trees and mitigations. |
| `/app/validation` | `SecurityValidationView` | Runs individual tests or the full validation suite against virtual CAN-FD / QEMU targets and verifies fixes once threats are marked `Mitigated`. |
| `/app/export` | `ExportView` | Full engineering traceability matrix with a **Download Preview Modal** supporting Formatted HTML (`.html`), Print/Save PDF, Markdown (`.md`), and JSON (`.json`). |
| `/app/ingest` | `IngestArtifactsView` | Single-screen artifact ingestion form (includes a **Load Zone ECU Sample** preset) for `.arxml`, C/C++ firmware, and diagram summaries. |

<details>
<summary><strong>Click to expand: How Frontend State & API Fallback Work</strong></summary>

1. **Health Check**: `App.jsx` calls `threatforgeClient.checkBackendHealth()` on mount (`GET /api/v1/health` with a `1800ms` timeout).
2. **Pipeline Execution**: `threatforgeClient.runArtifactPipeline(payload)` sends `POST /api/v1/pipeline/analyze` with `name`, `target_mcu`, `description`, `arxml_content`, `firmware_content`, and `diagram_summary`, then normalizes `firmware_functions` and `hungarian_matches` into the workspace state.
3. **Validation Execution**: `threatforgeClient.executeValidationTest(testCase, threatStatus)` sends `POST /api/v1/validation/run` with `{ testId, threatId, threatStatus }` and normalizes `verdict`, `logs`, and `execution_time_ms`.
4. **Offline Fallback**: If any API call fails or the backend is unreachable, `threatforgeClient` returns `null` and `App.jsx` executes `mockExtractArchitecture`, `mockAnalyzeProject`, and `mockValidateProject` from `utils/analyzer.js`.

</details>

---

## Backend Deep Dive (`Backend/`)

The backend powers the deterministic 4-stage threat modeling and validation pipeline, structured cleanly into `api/`, `core/`, `db/`, `models/`, `schemas/`, and `services/`.

### End-to-End Pipeline Flow

```mermaid
flowchart TD
    REQ(["POST /api/v1/pipeline/analyze"]) --> S1

    subgraph S1["Stage 1: ParserService.parse_artifacts()"]
        P1["Parse .arxml -> ComponentSchema list"]
        P2["Enrich from diagram_summary -> trust_boundaries"]
        P3["Scan C/C++ code -> FirmwareFunctionSchema list (Complexity + CWEs)"]
    end

    S1 --> S2

    subgraph S2["Stage 2: MatchingService.match_components_to_functions()"]
        M1["Score similarity (Jaccard + Domain Groups + Name Tokens)"]
        M2["Run O(n^3) Hungarian assignment -> HungarianMatchSchema list"]
        M1 --> M2
    end

    S2 --> S3

    subgraph S3["Stage 3: StrideService.generate_threats()"]
        T1["Map CWE findings to STRIDE categories & Risk Score"]
        T2["Build AND/OR Attack Trees -> ThreatResponse list"]
        T1 --> T2
    end

    S3 --> RESP(["PipelineAnalyzeResponse"])

    VAL_REQ(["POST /api/v1/validation/run"]) --> S4

    subgraph S4["Stage 4: ValidationService.run_validation()"]
        V1["Simulate exploit against virtual AURIX / CAN-FD testbed"]
        V2["Return PASS (Mitigated) or FAIL (Open)"]
        V1 --> V2
    end
```

### API Endpoints (`api/v1/`)

| Method | Endpoint | Handler | Request / Response |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | `health.py` | Returns `HealthResponse` (`status: "ok"`, `service`, `version`, UTC `timestamp`). |
| `POST` | `/api/v1/pipeline/analyze` | `pipeline.py` | Accepts `PipelineAnalyzeRequest`; runs Stages 1–3; returns `PipelineAnalyzeResponse` with `proj-<hex>` ID. |
| `POST` | `/api/v1/validation/run` | `validation.py` | Accepts `ValidationRunRequest` (`testId`, `threatId`, `threatStatus`); runs Stage 4; returns `ValidationRunResponse`. |

<details>
<summary><strong>Click to expand: Stage-by-Stage Service Logic (Parser, Matching, STRIDE, Validation)</strong></summary>

- **Stage 1 — `ParserService` (`services/parser_service.py`)**:
  - Parses AUTOSAR XML (`APPLICATION-SW-COMPONENT-TYPE`, `SERVICE-SW-COMPONENT-TYPE`, `ECU-ABSTRACTION-SW-COMPONENT-TYPE`, `COMPLEX-DEVICE-DRIVER-SW-COMPONENT-TYPE`, `SW-COMPONENT-TYPE`) and classifies zones/buses (`DoIP`/`OBD` -> `Untrusted`, `UDS`/`DCM` -> `Internal Mesh`, `OTA`/`Boot` -> `Privileged Mesh`, `HSM`/`Crypto` -> `Restricted Data Tier`, `CAN`/`Gateway` -> `DMZ`). Falls back to a 3-component topology if no valid ARXML nodes exist.
  - Scans C/C++ functions via regex and brace-depth tracking, computes cyclomatic complexity, and detects `CWE-120` (`memcpy`, `strcpy`, `sprintf`, `gets`), `CWE-798` (`STATIC_*_KEY`, `0x27`), `CWE-345` (`Crc32_Calc`), `CWE-287` (`g_SecurityUnlocked = 1`), `Flash_Write`, and unauthenticated CAN writes.
- **Stage 2 — `MatchingService` (`services/matching_service.py`)**:
  - Tokenizes camelCase/snake_case names, computes similarity using base score (`0.25`) + weighted Jaccard overlap (`0.45 * jaccard`) + domain-group bonus (`+0.45`) + exact name-token bonus (`+0.35`, capped at `0.98`), then solves `cost = 1.0 - similarity` with `O(n^3)` Kuhn-Munkres assignment.
  - Classifies matches: `>= 0.75` (`MATCHED`), `>= 0.50` (`REVIEW`), `< 0.50` (`UNMATCHED`).
- **Stage 3 — `StrideService` (`services/stride_service.py`)**:
  - Maps CWEs to STRIDE threats: `CWE-120` -> **Elevation of Privilege** (`Critical`, score `25`), `CWE-798` -> **Spoofing** (`Critical`, score `20`), `CWE-345` -> **Tampering** (`Critical`, score `20`), `secoc`/`can` -> **Denial of Service** (`High`, score `16`), fallback -> **Repudiation** (`Medium`, score `9`).
  - Generates nested `AttackTreeSchema` objects with `AND`/`OR` gates and concrete leaf steps.
- **Stage 4 — `ValidationService` (`services/validation_service.py`)**:
  - Evaluates `threatStatus`: `"Mitigated"` returns `PASS` with simulated `DCM NRC 0x33 / MPU fault trapped` logs; `"Open"` returns `FAIL` showing exploit reproduction logs, along with `execution_time_ms` and UTC `executed_at`.

</details>

<details>
<summary><strong>Click to expand: Database Models (models/) & Pydantic Schemas (schemas/)</strong></summary>

- **ORM Models (`Backend/app/models/`)**:
  - `artifact.py`: `Project`, `Artifact`, `Component`, `FirmwareFunction`, `HungarianMatch` (with `CASCADE` foreign keys).
  - `threat.py`: `Threat` (stores STRIDE category, severity, status, CWE, `risk_score`, mitigation, and `attack_tree` JSON).
  - `validation.py`: `Validation` and `ValidationResult` (tracks `PASS` / `FAIL` / `ERROR` verdicts, logs, and execution time).
- **Pydantic v2 Schemas (`Backend/app/schemas/`)**:
  - `health.py`: `HealthResponse`
  - `pipeline.py`: `Status`, `ComponentSchema`, `FirmwareFunctionSchema`, `HungarianMatchSchema`, `PipelineAnalyzeRequest`, `PipelineAnalyzeResponse`
  - `threat.py`: `StrideCategory`, `Severity`, `Threat_Status`, `AttackTreeBranchSchema`, `AttackTreeSchema`, `ThreatResponse`, `ThreatStatusUpdate`
  - `validation.py`: `Verdict`, `ValidationRunRequest`, `ValidationRunResponse`

</details>

---

## How to Run Locally

### 1. Start the Backend (FastAPI)

From `Backend/app/`:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

- API Base URL: `127.0.0.1:8000/api/v1`
- Interactive OpenAPI Docs: `127.0.0.1:8000/docs`

### 2. Start the Frontend (React + Vite)

From `Frontend/`:

```bash
npm install
npm run dev
```

- Open `localhost:5173` in your browser.
- To point to a custom backend URL, set `VITE_API_BASE_URL` (defaults to `localhost:8000/api/v1`).
- For a production bundle, run `npm run build` inside `Frontend/`.

---

## Branch Overview & Next Steps (Teammate Integration)

### Current Repository Branches

| Branch | Focus |
| :--- | :--- |
| `frontend-backend` | Current branch — React 19 UI + FastAPI 4-stage pipeline + Axios bridge |
| `ai-extraction` | Teammate module for AI / Computer Vision hardware diagram extraction |
| `t3-t4` | Teammate module for isolated virtual ECU communication, event recording, and offline simulation monitor |
| `integration` | Shared integration branch where teammate modules converge |
| `main` | Stable baseline branch |

### Next Steps for Integrating Teammate Modules

1. **Integrate AI / CV Extraction (`ai-extraction` -> `ParserService`)**:
   - Connect the teammate's CV/LLM diagram extraction output directly into `POST /api/v1/pipeline/analyze` (`diagram_summary` or structured component JSON) so uploaded hardware block diagrams automatically populate `ComponentSchema` nodes and trust boundaries instead of relying solely on keyword enrichment.
2. **Integrate Virtual ECU & Simulation Monitor (`t3-t4` -> `ValidationService`)**:
   - Replace the deterministic stub in `ValidationService.run_validation()` with calls to the `t3-t4` isolated virtual ECU communication and event-recording engine, streaming real CAN-FD / QEMU execution logs and verdicts back to `/app/validation`.
3. **Wire Database Persistence (`models/` & `db/session.py` -> `api/v1/`)**:
   - Inject `get_db()` into `pipeline.py` and `validation.py` so analyzed `Project`, `Artifact`, `Component`, `FirmwareFunction`, `HungarianMatch`, `Threat`, and `ValidationResult` records are persisted to the database and survive server restarts.
   - Add `GET /api/v1/projects` and `PATCH /api/v1/threats/{threat_id}` endpoints so threat status toggles (`Open` <-> `Mitigated`) persist across sessions.
4. **End-to-End Merge & Verification (`integration` -> `main`)**:
   - Merge `frontend-backend`, `ai-extraction`, and `t3-t4` into `integration`, verify schema alignment across all 4 stages, and run full-stack smoke tests before merging to `main`.
