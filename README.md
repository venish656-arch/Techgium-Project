# ThreatForge AI — Frontend

**ThreatForge AI** is an embedded systems threat modeling and security validation platform. It connects hardware architecture diagrams and AUTOSAR XML (`.arxml`) topologies to C/C++ firmware functions, generates deterministic STRIDE attack trees, and validates exploits in a simulated testbed.

---

## Key Features

- **Interactive Welcome Page (`/`)**:
  - **Single-Scenario Threat & Fix Flowchart**: Walks through an OTA buffer overflow scenario (`OTA Update Port → Central Zonal ECU → Safety Braking MCU`) with a toggle between **See Error Path** and **How ThreatForge Fixes It**.
  - **Interactive 4-Stage Pipeline**: Hover or touch any stage (**CV & ARXML Parser → Hungarian Matching → STRIDE Attack Trees → Simulation Validation**) to inspect live outputs, hardware visuals, and simulated HIL terminal results.
  - **Live Refreshing Metrics**: Animated count-up metrics on load and replay.
- **Architecture & Pipeline Workspace (`/app`)**:
  - Interactive ECU and bus topology graph paired with a **Component Traceability Inspector** and **STRIDE Coverage Breakdown**.
- **Hungarian Matching (`/app/matching`)**:
  - Displays optimal 1-to-1 bipartite assignments (`O(n³)`) between architectural/AUTOSAR components and C/C++ firmware functions, along with ingested `.c`, `.arxml`, and CV extraction previews.
- **STRIDE & Attack Trees (`/app/stride`)**:
  - Filterable threat list by STRIDE category, severity, and status, with expandable AND/OR attack trees and recommended mitigations.
- **Security Validation (`/app/validation`)**:
  - Run individual tests or the full simulation suite against virtual CAN-FD / QEMU targets and verify fixes once threats are marked **Mitigated**.
- **Traceability & Report Export (`/app/export`)**:
  - Full engineering traceability matrix with a **Download Preview Modal** supporting **Formatted HTML Report (`.html`)**, **Print / Save PDF**, **Markdown (`.md`)**, and **JSON (`.json`)**.
- **Ingest Artifacts (`/app/ingest`)**:
  - Dedicated single-screen form (with a **Load Zone ECU Sample** preset) to ingest new ECU diagrams, `.arxml` snippets, and C/C++ firmware.

---

## Tech Stack

- **Framework**: React 19 + Vite 6
- **Styling & Typography**: Tailwind CSS v4, Editorial Light Theme, **Merriweather** (headings & body), **JetBrains Mono** (technical labels & code)
- **Routing**: `react-router-dom` (`/`, `/app`, `/app/:tab`)
- **API Client**: `axios` (`src/api/threatforgeClient.js`) with automatic fallback to the local deterministic simulation engine when FastAPI is offline
- **Icons**: `lucide-react`

---

## How to Run Locally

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

### Optional Backend Configuration

By default, the Axios client connects to `http://localhost:8000/api/v1` (configurable via `VITE_API_BASE_URL`). If no backend is running, the app automatically runs in **Local Simulation Engine** mode.
