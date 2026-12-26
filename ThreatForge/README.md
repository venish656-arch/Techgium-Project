# ThreatForge 07300 | Parallel starter v1.0

This is the team's starting repository. Each prompt is a separate message for a fresh ChatGPT conversation. All examples are fictional. A passing mock check only means the pieces can exchange data.

## Start here

Use [Techgium-Project](https://github.com/venish656-arch/Techgium-Project). The previous frontend stays outside the new ThreatForge/ folder. All commands below run inside that folder.

1. The T3/T4 lead opens prompts/ThreatForge_T3_T4_Combined_Prompt.txt in a fresh ChatGPT chat with this ZIP attached. Follow Phase 0 once. Confirm the default branch and permissions, back up the existing frontend, add this folder by pull request and create four branches at the merged commit.
2. T1 and T2 paste their respective prompts from prompts/ into separate chats with the ZIP attached. Each person uses one clone and their own branch. T1 also uses a second clone to check integration.
3. Use Windows PowerShell, Python 3.12 and VS Code. Follow your own prompt for exact installation commands. The example below is for the combined role.

| Person | Development branch | Allowed folders |
|---|---|---|
| T1 | frontend-backend | t1/ |
| T2 | ai-extraction | t2/ |
| Lead | t3-t4 | t3/ and t4/ |

Each branch opens pull requests into integration. T1 checks and merges them, then opens the final pull request into the default branch. Never commit directly to the default branch.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r t3/requirements.txt -r t4/requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe check.py t3
.\.venv\Scripts\python.exe check.py t4
~~~

For just the shared data checks, install requirements.txt alone and run check.py shared. T2 also needs a local Tesseract 5 executable and English trained data for actual OCR. Check with tesseract --version and tesseract --list-langs. Mock checks use neither. T1 can start the API with the next command and visit http://127.0.0.1:8000/docs for the interactive API during development. Serve all final UI assets locally, including any chart libraries. Swagger's page may need internet.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn t1.app:app --host 127.0.0.1 --port 8000 --workers 1
~~~

## Ownership

| Owner | Only edit | Starting input | Return |
|---|---|---|---|
| T1 | t1/ | demo.png + demo.c and the three supplied adapters | UI, API, SQLite, PDF |
| T2 | t2/ | demo.png or demo.pdf | Architecture |
| T3 (team lead) | t3/ | architecture.json + demo.c | Plan |
| T4 (same lead) | t4/ | plan.json | Results |

Keep the signatures, modes, IDs, models and filenames stable. Write tests under your own folder. Work from the initial commit to keep all other modules mocked. Run check.py with your role before each push. Never copy implementations across folders. Runtime files, databases, generated reports and virtual environments stay local.

## How to combine the work

- T1 also owns integration. Use a separate clone or Git worktree for the integration branch. Merge one role branch at a time there. Do an early trial merge as soon as each role has one small working example. The others keep developing from their own branches.
- Keep shared/, fixtures/, all dependency lists, check.py and prompts/ unchanged. If an internal library produces different names or units, translate inside that owner's adapter. Only a genuine blocker gets a separately agreed contract revision with updated samples and tests.
- Direct Python package versions are pinned. Before deeper work, T1 should install all.txt once on the actual demo laptop, run pip check, run all and save its successful pip freeze output in t1/windows-lock.txt. Use that same Windows lock for the combined build. The starter is not an offline wheel bundle or a verified transitive Windows lock.
- For each merge run the commands below in a fresh integration environment. Do not mix environments. If one check fails, run just that role, compare its output with fixtures and fix that adapter. No need for three teammates to wait.

~~~powershell
py -3.12 -m venv .venv-integration
.\.venv-integration\Scripts\python.exe -m pip install -r all.txt
.\.venv-integration\Scripts\python.exe -m pip check
.\.venv-integration\Scripts\python.exe check.py all
.\.venv-integration\Scripts\python.exe -m pip freeze > t1/windows-lock.txt
~~~

The default is deliberately mock. Switch each adapter's MODE to 'implemented' only when the public function uses real module logic. check.py release must fail on the untouched starter. Run it on the merged build, then manually test a second diagram, renamed source functions, an unmatched interface, a failed simulated control and PDF download. Verify inputs genuinely change outputs. A green check cannot measure algorithm quality.

## Demo contract

Use the diagram and C file in fixtures. It contains two arrows pointing into Gateway ECU. I1 comes from Sensor ECU and I2 from Debug Console. The JSON includes two mappings, eight synthetic review items covering STRIDE and six case kinds. The extra review items have no automated case. Show them as untested. Never infer six real tests passed from results.json.

The starter API holds projects in memory until restart. It has no UI or durable database yet. The PDF is a one-page summary. All three adapters are placeholders. The T2 mock only accepts the bundled diagram bytes, and the T3 mock only accepts the supplied C source plus I1 and I2. It returns a fixed example even if a label changes. T4 mock follows supplied expectations. Keep mock banners visible. Replace these inside the assigned folders. The supplied reference is for trusted team-created samples on localhost.

See CONTRACT.md for precise API and data conventions. shared/models.py and the route definitions are authoritative. shared/openapi.json is the initial reference. The PDF route returns raw application/pdf.
