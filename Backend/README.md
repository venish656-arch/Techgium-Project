# ThreatForge AI — Backend

The **ThreatForge AI** backend powers the embedded systems threat modeling and security validation pipeline. Built around **FastAPI**, **SQLAlchemy**, and **Pydantic v2**, it ingests AUTOSAR XML (`.arxml`), hardware architecture diagram summaries, and C/C++ firmware source code, maps architectural components to firmware functions using the Hungarian algorithm, generates deterministic STRIDE threats with AND/OR attack trees, and runs simulated HIL/QEMU validation checks.

---

## Directory Structure

```text
Backend/
├── README.md
└── app/
    ├── __init__.py
    ├── main.py                  # FastAPI application entrypoint
    ├── api/
    │   └── v1/
    │       ├── router.py        # Aggregates v1 route modules
    │       ├── health.py        # GET /api/v1/health
    │       ├── pipeline.py      # POST /api/v1/pipeline/analyze
    │       └── validation.py    # POST /api/v1/validation/run
    ├── core/
    │   ├── config.py            # Environment & application settings
    │   └── security.py          # Security utilities & CORS/auth helpers
    ├── db/
    │   ├── base.py              # SQLAlchemy declarative Base
    │   └── session.py           # Engine & SessionLocal dependency
    ├── models/                  # SQLAlchemy ORM database models
    │   ├── artifact.py
    │   ├── threat.py
    │   └── validation.py
    ├── schemas/                 # Pydantic v2 request/response schemas
    │   ├── health.py
    │   ├── pipeline.py
    │   ├── threat.py
    │   └── validation.py
    └── services/                # Core domain logic & 4-stage pipeline
        ├── parser_service.py
        ├── matching_service.py
        ├── stride_service.py
        └── validation_service.py
```

---

## Architecture Diagram

```mermaid
flowchart LR
    FE["Frontend (React + Axios)"] -->|HTTP / JSON| MAIN["main.py (FastAPI + CORSMiddleware)"]
    MAIN -->|/api/v1| ROUTER["api/v1/router.py"]

    ROUTER --> HEALTH["health.py (GET /health)"]
    ROUTER --> PIPE["pipeline.py (POST /pipeline/analyze)"]
    ROUTER --> VAL["validation.py (POST /validation/run)"]

    PIPE --> S1["ParserService"]
    S1 --> S2["MatchingService"]
    S2 --> S3["StrideService"]
    VAL --> S4["ValidationService"]

    S1 & S2 & S3 & S4 <--> SCHEMAS["schemas/ (Pydantic v2)"]
    CORE["core/ (config & security)"] --> MAIN & PIPE & HEALTH
    DB["db/ (Base & Session)"] <--> MODELS["models/ (SQLAlchemy ORM)"]
    MODELS -.->|from_attributes=True| SCHEMAS
```

---

## How the Backend Works (`main.py`, `api/`, `core/`, `db/`)

### 1. Application Entrypoint (`app/main.py`)
- Instantiates the `FastAPI` app with `title=settings.PROJECT_NAME` (`"ThreatForge AI"`) and `version="1.0.0"`.
- Attaches `CORSMiddleware` allowing requests from `settings.CORS_ORIGINS` (`http://localhost:5173` and `http://127.0.0.1:5173`).
- Mounts `api_router` from `api/v1/router.py` under `settings.API_V1_PREFIX` (`/api/v1`).

### 2. API Routing Layer (`app/api/v1/`)
- **`router.py`**: Combines `health_router`, `pipeline_router`, and `validation_router` into a single `api_router`.
- **`health.py`** (`GET /api/v1/health`): Returns `HealthResponse` with `"ok"`, service name, version, and current UTC timestamp. Used by `threatforgeClient.checkBackendHealth()` to detect whether FastAPI is live.
- **`pipeline.py`** (`POST /api/v1/pipeline/analyze`):
  1. Generates a unique `project_id` (`proj-<12-hex>`) via `core.security.generate_id("proj")`.
  2. Runs `ParserService.parse_artifacts(...)` to extract `components`, `firmware_functions`, and `trust_boundaries`.
  3. Runs `MatchingService.match_components_to_functions(...)` to compute `hungarian_matches`.
  4. Runs `StrideService.generate_threats(...)` to produce `threats`.
  5. Returns a validated `PipelineAnalyzeResponse`.
- **`validation.py`** (`POST /api/v1/validation/run`): Accepts `ValidationRunRequest` (`testId`, `threatId`, `threatStatus`) and delegates to `ValidationService.run_validation(payload)` to return `ValidationRunResponse`.

### 3. Core & Database (`app/core/`, `app/db/`)
- **`core/config.py`**: `Settings` class loading `PROJECT_NAME`, `API_V1_PREFIX`, `BACKEND_HOST`, `BACKEND_PORT`, `DATABASE_URL`, `SECRET_KEY`, and `CORS_ORIGINS` from environment variables with local defaults.
- **`core/security.py`**: Provides `generate_id(prefix)` (cryptographically random hex IDs), `hash_text(content)` (SHA-256), and `verify_secret(provided, expected)` (constant-time HMAC comparison).
- **`db/base.py` & `db/session.py`**: Defines the SQLAlchemy declarative `Base`, `engine`, `Sessionlocal`, and `get_db()` generator dependency for database sessions.

---

## Running Locally

From `Backend/app/`:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

Interactive OpenAPI docs are available at **http://127.0.0.1:8000/docs**.

---

## End-to-End Data Flow

```mermaid
flowchart TD
    REQ(["Input: PipelineAnalyzeRequest (ARXML, C/C++ Firmware, Diagram Summary)"]) --> S1

    subgraph S1["Stage 1: ParserService.parse_artifacts()"]
        P1["Parse .arxml -> ComponentSchema list"]
        P2["Enrich from diagram_summary -> trust_boundaries"]
        P3["Scan C/C++ code -> FirmwareFunctionSchema list (Complexity + CWEs)"]
    end

    S1 --> S2

    subgraph S2["Stage 2: MatchingService.match_components_to_functions()"]
        M1["Score component-function similarity (Jaccard + Domain + Name)"]
        M2["Run O(n^3) Hungarian assignment -> HungarianMatchSchema list"]
        M1 --> M2
    end

    S2 --> S3

    subgraph S3["Stage 3: StrideService.generate_threats()"]
        T1["Map CWE findings to STRIDE categories & Risk Score"]
        T2["Build AND/OR Attack Trees -> ThreatResponse list"]
        T1 --> T2
    end

    S3 --> RESP(["Output: PipelineAnalyzeResponse"])

    VAL_REQ(["Input: ValidationRunRequest (testId, threatId, Open or Mitigated)"]) --> S4

    subgraph S4["Stage 4: ValidationService.run_validation()"]
        V1["Simulate exploit against virtual AURIX / CAN-FD testbed"]
        V2["Return PASS (Mitigated) or FAIL (Open) -> ValidationRunResponse"]
        V1 --> V2
    end
```

---

## 1. `models/` — SQLAlchemy ORM Layer

The `models/` package defines the relational database tables inheriting from `db.base.Base`. Relationships use explicit `ForeignKey` constraints with `ON DELETE CASCADE` (or `SET NULL` for optional links) to maintain referential integrity across projects, artifacts, threats, and validation runs.

### `models/artifact.py`

| Model Class | Table Name | Key Columns & Types | Purpose |
| :--- | :--- | :--- | :--- |
| **`Project`** | `Projects` | `id` (`String(64)`, PK), `name` (`String(200)`), `target_mcu` (`String(150)`), `environment` (`String(100)`, nullable), `description` (`Text`, nullable), `created_at` / `updated_at` (`DateTime(timezone=True)`) | Top-level container for an ECU/embedded security analysis project. |
| **`Artifact`** | `Artifacts` | `id` (`String(64)`, PK), `project_id` (`FK -> Projects.id`, CASCADE), `diagram_summary` (`Text`), `arxml_file` / `arxml_content` (`String(255)` / `Text`), `firmware_file` / `firmware_content` (`String(255)` / `Text`), `trust_boundaries` (`JSON`), `created_at` (`DateTime`) | Stores raw uploaded inputs (`.arxml`, `.c`, CV diagram summary) and derived trust boundaries. |
| **`Component`** | `Components` | `id` (`String(64)`, PK), `project_id` (`FK -> Projects.id`, CASCADE), `name` (`String(150)`), `source` (`String(100)`), `type` (`String(100)`), `zone` (`String(100)`), `bus` (`String(150)`, nullable), `summary` (`Text`, nullable) | Represents an ECU, AUTOSAR SWC, external interface, bootloader, or HSM block. |
| **`FirmwareFunction`** | `Firmware_Functions` | `id` (`String(64)`, PK), `project_id` (`FK -> Projects.id`, CASCADE), `name` (`String(150)`), `file_location` (`String(255)`), `complexity` (`Integer`, default `1`), `findings` (`JSON`) | Represents a parsed C/C++ firmware function with cyclomatic complexity and static analysis findings. |
| **`HungarianMatch`** | `Hungarian_Matches` | `id` (`String(64)`, PK), `project_id` (`FK -> Projects.id`, CASCADE), `component_id` (`FK -> Components.id`, CASCADE), `function_id` (`FK -> Firmware_Functions.id`, CASCADE), `confidence` (`Float`), `signal_link` (`String(255)`), `method` (`String(150)`), `status` (`SQLEnum(Status)`) | Stores 1-to-1 optimal bipartite assignments between `Component` and `FirmwareFunction`. Uses `values_callable` so DB enum values match `"MATCHED"`, `"REVIEW"`, `"UNMATCHED"`. |

### `models/threat.py`

| Model Class | Table Name | Key Columns & Types | Purpose |
| :--- | :--- | :--- | :--- |
| **`Threat`** | `Threats` | `id` (`String(32)`, PK, e.g. `TF-E01`), `project_id` (`FK -> Projects.id`, CASCADE), `component_id` (`FK -> Components.id`, CASCADE), `function_id` (`FK -> Firmware_Functions.id`, SET NULL), `title` (`String(255)`), `stride_category` (`SQLEnum(StrideCategory)`), `severity` (`SQLEnum(Severity)`), `status` (`SQLEnum(Threat_Status)`), `cwe` (`String(32)`), `likelihood` (`Integer`), `impact` (`Integer`), `risk_score` (`Integer`), `description` (`Text`), `mitigation` (`Text`), `control_code` (`String(150)`), `attack_tree` (`JSON`), `created_at` (`DateTime`) | Persists STRIDE threats, risk scores (`likelihood * impact`), mitigation controls, and nested AND/OR `attack_tree` JSON structures. |

### `models/validation.py`

| Model Class | Table Name | Key Columns & Types | Purpose |
| :--- | :--- | :--- | :--- |
| **`Validation`** | `Validations` | `id` (`String(64)`, PK), `project_id` (`FK -> Projects.id`), `threat_id` (`FK -> Threats.id`), `name` (`String(200)`), `target` (`String(150)`), `command` (`Text`, nullable), `expected_result` (`Text`, nullable) | Defines a security validation test case targeting a specific modeled threat. |
| **`ValidationResult`** | `Validation_Results` | `id` (`String(64)`, PK), `case_id` (`FK -> Validations.id`, CASCADE), `threat_id` (`FK -> Threats.id`, CASCADE), `verdict` (`SQLEnum(Verdict)`), `logs` (`Text`, nullable), `execution_time_ms` (`Integer`, nullable), `executed_at` (`DateTime`) | Records each simulated HIL/QEMU test execution verdict (`PASS`, `FAIL`, `ERROR`), console logs, and timing. |

---

## 2. `schemas/` — Pydantic v2 Validation & Serialization Layer

The `schemas/` package defines API request/response contracts and shared `str, Enum` types used across both `models/` and `services/`. Response schemas use `model_config = ConfigDict(from_attributes=True)` so SQLAlchemy ORM instances can be serialized directly.

### `schemas/health.py`
- **`HealthResponse`**: Returns API liveness metadata (`status: str`, `service: str`, `version: str`, `timestamp: datetime`).

### `schemas/pipeline.py`
- **`Status`** (`str, Enum`): `"MATCHED"`, `"REVIEW"`, `"UNMATCHED"`.
- **`ComponentSchema`**: Serialized architecture component (`id`, `name`, `source`, `type`, `zone`, `bus`, `summary`).
- **`FirmwareFunctionSchema`**: Serialized firmware function (`id`, `name`, `file`, `complexity`, `findings: List[str]`).
- **`HungarianMatchSchema`**: Bipartite match result (`component_id`, `function_id`, `confidence`, `signal_link`, `method`, `status: Status`).
- **`PipelineAnalyzeRequest`**: Input payload for `POST /api/v1/pipeline/analyze` (`name`, `target_mcu`, optional `description`, `arxml_content`, `firmware_content`, `diagram_summary`).
- **`PipelineAnalyzeResponse`**: Full pipeline output (`project_id`, `name`, `target_mcu`, `trust_boundaries`, `components`, `firmware_functions`, `hungarian_matches`, `threats: List[ThreatResponse]`).

### `schemas/threat.py`
- **`StrideCategory`** (`str, Enum`): `"Spoofing"`, `"Tampering"`, `"Repudiation"`, `"Information Disclosure"`, `"Denial of Service"`, `"Elevation of Privilege"`.
- **`Severity`** (`str, Enum`): `"Critical"`, `"High"`, `"Medium"`, `"Low"`.
- **`Threat_Status`** (`str, Enum`): `"Open"`, `"Mitigated"`.
- **`AttackTreeBranchSchema`**: Attack step node (`step: str`, `gate: Literal["AND", "OR"]`, `leaves: List[str]`).
- **`AttackTreeSchema`**: Root attack tree (`rootgoal: str`, `gate: Literal["AND", "OR"]`, `branches: List[AttackTreeBranchSchema]`).
- **`ThreatResponse`**: Complete threat object including `stride`, `severity`, `status`, `component_id`, `component_name`, `function_name`, `cwe`, `likelihood`, `impact`, `risk_score`, `description`, `mitigation`, `control_code`, and `attack_tree`.
- **`ThreatStatusUpdate`**: Minimal patch payload (`status: Threat_Status`) for toggling a threat between `"Open"` and `"Mitigated"`.

### `schemas/validation.py`
- **`Verdict`** (`str, Enum`): `"PASS"`, `"FAIL"`, `"ERROR"`.
- **`ValidationRunRequest`**: Input payload for `POST /api/v1/validation/run` using camelCase fields (`testId`, `threatId`, `threatStatus: Threat_Status`) to match the frontend Axios client.
- **`ValidationRunResponse`**: Execution output (`test_id`, `threat_id`, `verdict: Verdict`, `logs`, `execution_time_ms`, `executed_at`).

---

## 3. `services/` — Domain Logic & Pipeline Engine

All business logic is isolated in stateless `@classmethod` / `@staticmethod` service classes inside `Backend/app/services/`.

### `services/parser_service.py` — `ParserService`
Orchestrates artifact ingestion via `parse_artifacts(project_name, target_mcu, arxml_content, firmware_content, diagram_summary)`:
1. **AUTOSAR XML Parsing (`parse_arxml`)**:
   - Parses `arxml_content` with `xml.etree.ElementTree`, extracting `APPLICATION-SW-COMPONENT-TYPE`, `SERVICE-SW-COMPONENT-TYPE`, `ECU-ABSTRACTION-SW-COMPONENT-TYPE`, `COMPLEX-DEVICE-DRIVER-SW-COMPONENT-TYPE`, and `SW-COMPONENT-TYPE` nodes.
   - Reads `SHORT-NAME` and child `R-PORT-PROTOTYPE` / `P-PORT-PROTOTYPE` ports.
   - Classifies each component into `(zone, type, bus)` via `_classify_component` (e.g., `DoIP`/`OBD` → `Untrusted` / `External Interface`, `UDS`/`DCM` → `Internal Mesh` / `Diagnostic Service`, `OTA`/`Boot` → `Privileged Mesh` / `Bootloader`, `HSM`/`Crypto` → `Restricted Data Tier` / `Hardware Security`, `CAN`/`Gateway` → `DMZ` / `AUTOSAR SWC`).
   - Falls back to a default 3-component topology if no valid ARXML components are found.
2. **Diagram Enrichment & Trust Boundaries (`_enrich_from_diagram`, `_derive_trust_boundaries`)**:
   - Inspects `diagram_summary` keywords (`obd`/`doip`/`external` and `hsm`/`crypto`/`security module`) to inject missing `ecu-doip` or `ecu-hsm` blocks.
   - Derives trust boundary strings based on the security zones present.
3. **C/C++ Firmware Static Scanner (`_parse_firmware`)**:
   - Matches C function definitions using `_C_FUNC_PATTERN` and extracts function bodies via brace-depth tracking (`_extract_brace_block`).
   - Computes cyclomatic complexity (`1 + count of if/else if/for/while/switch/case/&&/||/?`).
   - Evaluates `_FINDING_RULES` regex patterns for `CWE-120` (`memcpy`, `strcpy`, `strcat`, `sprintf`, `gets`), `CWE-798` (`STATIC_*_KEY`, `0x27`), `CWE-345` (`Crc32_Calc`), `CWE-287` (`g_SecurityUnlocked = 1`), `Flash_Write`, and unauthenticated `CanIf_`/`CanGw_`/`Can_Write` calls.

### `services/matching_service.py` — `MatchingService`
Performs optimal 1-to-1 bipartite matching via `match_components_to_functions(components, functions)`:
1. **Tokenization (`_tokenize`)**: Splits camelCase/snake_case identifiers, strips stop words (`swc`, `ecu`, `internal`, etc.), and builds token sets for each component and firmware function.
2. **Similarity Scoring (`_compute_similarity`)**: Combines:
   - Base score (`0.25`) + weighted Jaccard overlap (`0.45 * jaccard`)
   - Domain-group bonus (`+0.45`) when both sides share terms in `_DOMAIN_GROUPS` (e.g., `doip/isotp/soad`, `can/gateway/pdu`, `uds/0x27/dcm`, `ota/boot/flash`, `hsm/cmac/secoc`)
   - Exact name-token overlap bonus (`+0.35`), capped at `0.98`.
3. **Hungarian Assignment (`_hungarian_assignment`)**: Runs $O(n^3)$ Jonker-Volgenant / Kuhn-Munkres minimum-cost bipartite matching on `cost = 1.0 - similarity` (padded to a square matrix).
4. **Status Classification (`classify_status`)**:
   - `confidence >= 0.75` → `Status.matched`
   - `confidence >= 0.50` → `Status.review`
   - `< 0.50` → `Status.unmatched`

### `services/stride_service.py` — `StrideService`
Generates deterministic threats and AND/OR attack trees via `generate_threats(components, functions, matches)`:
1. **Rule-to-STRIDE Mapping**: Inspects each matched `(Component, FirmwareFunction)` pair's findings:
   - `CWE-120` / `memcpy` → **Elevation of Privilege** (`TF-E##`, likelihood `5` × impact `5` = `25`, `Critical`)
   - `CWE-798` / `hardcoded` / `0x27` → **Spoofing** (`TF-S##`, `4 × 5 = 20`, `Critical`)
   - `CWE-345` / `crc32` → **Tampering** (`TF-T##`, `4 × 5 = 20`, `Critical`)
   - `secoc` / `can` component → **Denial of Service** (`TF-D##`, `4 × 4 = 16`, `High`)
   - Fallback when no CWE triggers → **Repudiation** (`TF-R01`, `3 × 3 = 9`, `Medium`)
2. **Severity Classification (`classify_severity`)**:
   - `>= 17` → `Critical`
   - `>= 10` → `High`
   - `>= 5` → `Medium`
   - `< 5` → `Low`
3. **Attack Tree Generation**: Builds structured `AttackTreeSchema` objects with `AND`/`OR` gates, intermediate `step`s, and concrete `leaves` referencing the matched component's bus/name and firmware function.

### `services/validation_service.py` — `ValidationService`
Simulates security validation execution via `run_validation(request: ValidationRunRequest)`:
- Checks `request.threatStatus`:
  - **`Threat_Status.mitigated`**: Returns `Verdict.passed` with simulated HIL/QEMU logs confirming the exploit payload was rejected (`DCM NRC 0x33 / MPU fault trapped`).
  - **`Threat_Status.open`**: Returns `Verdict.failed` with logs indicating the exploit succeeded against the unmitigated target.
- Measures elapsed runtime and returns a `ValidationRunResponse` with `execution_time_ms` and UTC `executed_at`.
