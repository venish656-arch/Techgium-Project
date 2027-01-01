# ThreatForge AI — Frontend

The **ThreatForge AI** frontend is an editorial light-theme React application for embedded systems threat modeling, architecture-to-firmware traceability, STRIDE risk analysis (`1–25`), and simulated policy validation. Built with **React 19**, **Vite 6**, **Tailwind CSS v4**, **React Router v7**, and **Axios**, it supports both live FastAPI backend integration and standalone mock simulation mode.

---

## Directory Structure

```text
Frontend/
├── README.md
├── index.html                        # Light-theme shell + Merriweather & JetBrains Mono fonts
├── package.json
├── vite.config.js
├── public/
│   └── images/                       # Local hardware, architecture, and HIL lab visuals
└── src/
    ├── main.jsx                      # React root + BrowserRouter
    ├── index.css                     # Tailwind v4 theme tokens, editorial shadows & animations
    ├── App.jsx                       # Route definitions (/ and /app/:tab) & project stage state
    ├── api/
    │   └── threatforgeClient.js      # Axios client targeting http://127.0.0.1:8000/api/v1
    ├── data/
    │   └── mockProject.js            # Contract-aligned mock project & STRIDE/policy constants
    ├── utils/
    │   └── analyzer.js               # 1–25 risk scoring, metrics, mock T2/T3/T4 & report builders
    ├── pages/
    │   └── WelcomePage.jsx           # Interactive landing page, flowchart & 4-stage preview
    └── components/
        ├── Sidebar.jsx               # Locked sidebar navigation with stage-gated workflow tabs
        ├── IngestArtifactsView.jsx   # Two-section drag-and-drop file upload (.arxml/.png + .c/.cpp/.h)
        ├── ArchitectureReviewView.jsx# Editable T2 component & interface review tables
        ├── OverviewCanvas.jsx        # Dynamic SVG topology (source_id -> target_id) & KPI dashboard
        ├── HungarianMatchingView.jsx # Interface-to-function matching (MATCHED / REVIEW / UNMATCHED)
        ├── StrideAttackTreeView.jsx  # STRIDE filtering, 1–25 risk breakdown & attack tree inspector
        ├── SecurityValidationView.jsx# T4 policy verdicts (PASS / FAIL / ERROR / UNTESTED) & evidence
        ├── ExportView.jsx            # Traceability matrix & HTML/MD/JSON/PDF report preview modal
        ├── Badges.jsx                # Semantic severity, zone, matching & verdict badges
        └── AnimatedNumber.jsx        # Smooth count-up animation for dashboard & landing metrics
```

---

## Interactive Architecture & Workflow Diagrams

### 1. Component & Data Flow

```mermaid
flowchart LR
    WELCOME["WelcomePage (/)"] -->|Enter App| APP["WorkspaceApp (/app/:tab)"]
    APP --> SIDEBAR["Sidebar (Projects & Stage-Gated Nav)"]
    APP --> CLIENT["threatforgeClient.js (Axios)"]
    CLIENT -->|Live Mode| API["FastAPI Backend (127.0.0.1:8000/api/v1)"]
    CLIENT -.->|Offline Fallback| MOCK["analyzer.js + mockProject.js"]

    APP --> INGEST["IngestArtifactsView"]
    APP --> REVIEW["ArchitectureReviewView (T2)"]
    APP --> GRAPH["OverviewCanvas (SVG + KPIs)"]
    APP --> MATCH["HungarianMatchingView (T3)"]
    APP --> STRIDE["StrideAttackTreeView (T3)"]
    APP --> VAL["SecurityValidationView (T4)"]
    APP --> EXPORT["ExportView (HTML / MD / JSON / PDF)"]
```

### 2. End-to-End User Workflow & Stage Gating

```mermaid
flowchart TD
    S1["Step 1–2: Create Project & Upload Files\n(1 Architecture + up to 10 C/C++/H Sources)"] --> S2["Step 3–4: Review & Edit Architecture (Stage: REVIEW)\nComponents, Interfaces, Protocols, Directions & Confidence"]
    S2 -->|Confirm & Run Source Analysis| S3["Step 5–7: Source Analysis (Stage: ANALYZED)\nHungarian Matching + STRIDE + Risk (Likelihood × Impact = 1–25)"]
    S3 -->|Run Simulated Validation| S4["Step 8–9: Policy Validation (Stage: VALIDATED)\nPASS / FAIL / ERROR / UNTESTED + Evidence"]
    S4 --> S5["Step 10: Preview & Download Report\nHTML, Markdown, JSON & Print/Save PDF"]
    S2 -.->|Editing Architecture| CLEAR["Clears Prior Plan & Validation Results\nResets Stage to REVIEW"]
    CLEAR --> S2
```

---

## Routes & Views

| Route | Component | Purpose |
|---|---|---|
| `/` | `WelcomePage` | Branded landing page with single-scenario Threat & Fix flowchart and interactive 4-stage pipeline preview |
| `/app` | `OverviewCanvas` | Dynamic SVG architecture graph (`source_id → target_id`), zoom controls, and live project statistics |
| `/app/ingest` | `IngestArtifactsView` | Two-section drag-and-drop uploader (Architecture + up to 10 Firmware files) with validation |
| `/app/review` | `ArchitectureReviewView` | Editable tables for T2 extracted components, interfaces, data types, fields, and warnings |
| `/app/matching` | `HungarianMatchingView` | Interface-to-function matching (`MATCHED ≥75%`, `REVIEW 50–74%`, `UNMATCHED <50%`) |
| `/app/stride` | `StrideAttackTreeView` | Filterable STRIDE design reviews, `Likelihood × Impact` (1–25) scoring, and AND/OR attack trees |
| `/app/validation` | `SecurityValidationView` | T4 policy verification table (`PASS`, `FAIL`, `ERROR`, `UNTESTED`) with expected vs. actual outcomes |
| `/app/export` | `ExportView` | Full traceability matrix and formatted modal preview for HTML, Markdown, JSON, and PDF export |

---

## Key Frontend Specifications

### Risk Scoring (`1–25` Scale)
$$\text{Risk Score} = \text{Likelihood}\ (1\text{–}5) \times \text{Impact}\ (1\text{–}5)$$

| Score Range | Severity |
|---|---|
| `1 – 4` | **Low** |
| `5 – 9` | **Medium** |
| `10 – 16` | **High** |
| `17 – 25` | **Critical** |

### Backend API Compatibility (`src/api/threatforgeClient.js`)
- **Base URL**: `VITE_API_BASE_URL` (defaults to `http://127.0.0.1:8000`)
- `GET /api/v1/health` — Checks live backend availability
- `POST /api/v1/projects` — Creates project & returns T2 extracted architecture (`REVIEW`)
- `GET /api/v1/projects/{project_id}` — Fetches project state (`version`, `revision`, `stage`, `modes`, `architecture`, `plan`, `validation`)
- `POST /api/v1/projects/{project_id}/analyze` — Runs T3 analysis & returns `plan` (`ANALYZED`)
- `POST /api/v1/projects/{project_id}/validate` — Runs T4 policy checks & returns `validation` (`VALIDATED`)
- `GET /api/v1/projects/{project_id}/report` — Retrieves full project report data

> When connected to a live backend, failed API calls display an inline error banner with a **Retry** action rather than silently substituting mock results.

---

## Running Locally

```bash
cd Frontend
npm install
npm run dev
```

Open **http://localhost:5173/** in your browser.

### Production Build

```bash
cd Frontend
npm run build
```
