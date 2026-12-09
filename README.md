# BriefReady

BriefReady is an AI-assisted project requirement analysis and brief generation platform. It is intended to turn vague, incomplete, and informal client requests into structured project briefs.

## Purpose

Informal project requests often omit important decisions or use ambiguous language. Treating guesses as agreed scope can lead to rework and misaligned expectations. BriefReady helps teams separate source-supported requirements from unclear wording, missing information, contradictions, and unsupported interpretations.

The workspace identifies confirmed and unclear requirements, missing details, evidence quotations, deliverables, constraints, deadlines, responsibilities, and prioritised client clarification questions.

## Technology stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, React Router, and Lucide React
- **Backend:** Python, Flask, Flask-CORS, ReportLab (PDF), and python-docx (DOCX)
- **AI analysis:** Configurable OpenAI or OpenAI-compatible API with backend-only credentials and validated structured JSON responses
- **Testing:** Vitest for the frontend and Pytest for the backend

## Architecture

The frontend and backend are separate applications. The React app validates input locally, then sends the original description to Flask through `POST /api/analyze`. The backend validates the request, calls a configured LLM provider through a provider adapter, validates the returned analysis structure, independently checks evidence against the original text, classifies findings, and responds with JSON. Evidence matching and contradiction analysis are separate validators; routes, analysis orchestration, provider access, response schemas, prompts, and API response helpers remain modular. Request bodies are capped at 256 KiB, individual project descriptions at 10,000 characters, and API successes and errors use consistent JSON envelopes.

All frontend requests use one API client configured by `VITE_API_BASE_URL`. It validates response structures, reports backend and network errors, and applies request timeouts; the dashboard uses `GET /api/health` to show backend connectivity. Evidence verification is part of `POST /api/analyze` and is not exposed as a separate endpoint.

After analysis, the frontend keeps the original request and verified response in in-memory application state for the current browser session. `POST /api/brief` receives that pair, reconstructs the supported analysis input, and independently reruns evidence verification before producing a deterministic brief. It does not call the LLM or treat the client-supplied verification metadata as authoritative. The `/brief` editor keeps the generated brief separate from user edits, provides section-level resets and clipboard copying, and does not persist edits to a database or `localStorage`.

The `/deliverables` and `/questions` pages use the same original request and analysis. Their `POST /api/deliverables` and `POST /api/questions` endpoints independently rerun verification before generating checklist items or clarification questions; neither endpoint makes another LLM call. Only verified confirmed requirements can produce generated checklist items, while questions are derived from verified missing or unclear information, source-supported contradictions, and source-backed unsupported interpretations. Generated data remains separate from checklist status and user-added items, as well as question resolution and notes. All of these states are held in application memory for the current session.

LLM credentials are read only by the backend. No database, authentication, project history, or mock analysis fallback is included. A request is sent to the provider configured by the operator; do not submit confidential client information unless permitted by the provider and your organization's data-handling requirements.

## Folder structure

```text
BriefReady/
├── .github/
│   └── copilot-instructions.md
├── .gitignore
├── frontend/
│   ├── .env.example
│   ├── vercel.json
│   ├── package.json
│   ├── package-lock.json
│   ├── public/
│   └── src/
│       ├── assets/
│       ├── components/
│       │   ├── common/
│       │   │   └── AppErrorBoundary.tsx
│       │   ├── layout/
│       │   ├── analysis/
│       │   ├── brief/
│       │   └── checklist/
│       ├── pages/
│       ├── layouts/
│       ├── contexts/
│       ├── hooks/
│       ├── services/
│       │   └── analysisArtifactsApi.ts
│       ├── types/
│       ├── utils/
│       └── styles/
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── run.py
│   ├── app/
│   │   ├── routes/
│   │   │   └── document_exports.py
│   │   ├── services/
│   │   │   └── document_export_service.py
│   │   ├── validators/
│   │   ├── prompts/
│   │   ├── schemas/
│   │   │   └── document_export.py
│   │   └── utils/
│   ├── tests/
│   └── config/
├── render.yaml
└── README.md
```

## Initial setup (Windows CMD)

Prerequisites: Node.js/npm and Python installed and available on `PATH`.

### Frontend

```cmd
cd /d C:\Users\Bhagya123\Documents\GitHub\BriefReady\frontend
npm install
copy .env.example .env
npm run dev
```

Vite starts the frontend development server and prints its local URL.

The Vite build performs TypeScript project checks and creates the production site in `frontend\dist`. Run the build and test suite from the `frontend` directory with:

```cmd
npm run build
npm test -- --run
```

### Backend

Open a second CMD window:

```cmd
cd /d C:\Users\Bhagya123\Documents\GitHub\BriefReady\backend
py -m venv ..\.venv
..\.venv\Scripts\activate.bat
py -m pip install -r requirements.txt
copy .env.example .env
py run.py
```

The Flask development API defaults to `http://127.0.0.1:5000`; its endpoints are `GET /api/health`, `POST /api/analyze`, `POST /api/brief`, `POST /api/deliverables`, `POST /api/questions`, `POST /api/exports/pdf`, and `POST /api/exports/docx`. `py run.py` uses Flask's development server and is for local development only. Review `backend\.env` and configure the provider settings below before making analysis requests. The health endpoint checks API availability; it does not expose or validate provider configuration.

Run the backend tests from the `backend` directory with:

```cmd
py -m pytest
```

## Environment configuration

Set `VITE_API_BASE_URL` in `frontend/.env` to the backend API prefix, for example `http://127.0.0.1:5000/api`. This public URL is compiled into the frontend build and is not a secret. Use `frontend/.env.example` as the template and `backend/.env.example` for server settings. Never put LLM credentials in frontend variables; Vite variables are exposed to browser code. Do not commit populated `.env` files.

### LLM provider configuration

Set these variables in `backend\.env`:

| Variable | Required | Purpose |
| --- | --- | --- |
| `LLM_PROVIDER` | Yes | `openai` or `openai_compatible` |
| `LLM_API_KEY` | Yes | API credential for the provider; backend only |
| `LLM_MODEL` | Yes | Model identifier supported by the selected provider |
| `LLM_BASE_URL` | For `openai_compatible` | Provider's OpenAI-compatible API base URL |
| `LLM_TIMEOUT_SECONDS` | No | Positive request timeout up to 300 seconds; defaults to 30 |

Obtain the API key from the account/dashboard for the provider you choose, and use that provider's documentation to select a model identifier. For an OpenAI-compatible service, set its API base URL and ensure the service supports Chat Completions with JSON-object response format. Use HTTPS for remote endpoints; HTTP is accepted only for local loopback services. The backend uses the official OpenAI Python SDK; provider-specific requests stay behind the backend adapter. Do not put keys in `frontend/.env`, `VITE_*` variables, source files, or documentation.

The `.env.example` intentionally contains an empty key and model. Copy it to `.env`, then fill in the values locally. With no valid provider configuration, `/api/analyze` returns a configuration error; it never substitutes mock analysis. Provider errors are returned as safe, user-facing API errors without raw provider responses, credentials, or stack traces.

### Analysis response

A successful `POST /api/analyze` response uses the standard envelope:

```json
{
  "success": true,
  "message": "Project request analyzed successfully.",
  "data": {
    "projectOverview": "Short summary grounded in the request",
    "confirmedRequirements": [
      {
        "id": "REQ-001",
        "requirement": "A website is requested",
        "evidence": "Build a website",
        "category": "functional",
        "status": "confirmed",
        "verification": {
          "quoteFound": true,
          "matchType": "exact",
          "interpretationSupported": true,
          "matchedEvidence": "Build a website",
          "status": "confirmed",
          "reason": "The source quotation is present and the requirement's key terms are supported."
        }
      }
    ],
    "unclearRequirements": [],
    "missingInformation": [],
    "unverifiedRequirements": [],
    "contradictions": [],
    "constraints": [],
    "deadlines": [],
    "responsibilities": [],
    "potentialDeliverables": [],
    "clarificationQuestions": []
  }
}
```

All response arrays are present, including `unverifiedRequirements`. Confirmed and unclear requirements include source-mapped evidence and verification metadata. Missing information is kept separate from unclear findings. Contradictions are returned only when source-based date, quantity, or opposing-instruction checks support them; unsupported LLM-proposed contradictions are placed in `unverifiedRequirements`. Non-empty entries use the ID prefixes and fields enforced by `backend/app/schemas/analysis_response.py`. Input must contain at least 20 non-whitespace characters and be no longer than 10,000 characters; the original description is preserved for the provider request.

### Evidence verification and classification

The backend first looks for an exact evidence substring. Only if that fails does it compare case-folded text with collapsed whitespace; punctuation is not normalized, and normalized matches are mapped back to the original source span. Unsupported quotations or interpretations are kept out of the confirmed section. Subjective language is classified as unclear; when a known field is mentioned only vaguely, it is moved to unclear rather than reported as absent. Fields without a matching specific value or relevant date can remain missing.

This independent layer uses conservative lexical rules; it is not a semantic entailment engine and cannot guarantee that every supported-looking interpretation is correct or detect every possible contradiction. A quote match proves only that the words appear in the request. Users must review findings and confirm their meaning with the client. The UI distinguishes matched source evidence from quotations supplied by the AI that were not confirmed.

### Editable project brief

Open `/brief` after completing an analysis. The endpoint returns a structured project brief with an overview, objectives, re-verified requirements, potential deliverables, constraints, deadlines, responsibilities, acceptance criteria, unclear requirements, and missing information. Unsupported AI findings are excluded, potential deliverables remain explicitly potential, and fields without source support are marked `To be confirmed`. The brief is a deterministic projection of verified analysis rather than a second AI-generated interpretation.

The editor allows the title, overview, and list-item wording to be changed, supports adding user-created entries and removing those entries, and can reset an individual section to its generated version. Evidence quotations remain visible for source-backed items. Editing a confirmed item does not re-verify the edited wording, and new user-created entries are marked as unverified. The copy action includes all sections, notes, statuses, and available evidence. Edits live only in application memory; leaving the page keeps them for this session, while reload/close warns if edits are unsaved. Starting another analysis asks before replacing edited brief, deliverables, or question data.

`POST /api/brief` accepts the original request in `projectDescription` and the complete Phase 5 response in `analysis`; abbreviated analysis data is rejected. A successful response places `projectBrief` inside the standard `data` envelope. Its fields are `title`, `overview`, `objectives`, `confirmedRequirements`, `functionalRequirements`, `potentialDeliverables`, `constraints`, `deadlines`, `milestones`, `responsibilities`, `acceptanceCriteria`, `unclearRequirements`, and `missingInformation`. Each list item contains an ID, optional source ID, text, status (`confirmed`, `unclear`, `potential`, or `missing`), optional evidence quotation, and optional note.

### Deliverables checklist and clarification questions

After analysis, `/deliverables` calls `POST /api/deliverables` with the original `projectDescription` and complete verified `analysis`. The endpoint rebuilds candidate findings without trusting client verification fields and reruns the evidence verifier. It creates one pending item per confirmed requirement with its source requirement ID and matched original quotation. Potential deliverables and unverified findings are never promoted to checklist entries. The page supports completion tracking, adding/editing/removing user-created items, dynamic progress, and copying the checklist; user items are labeled unconfirmed.

The `/questions` page calls `POST /api/questions` with the same analysis input and verification safeguards. It generates deduplicated questions from missing fields, unclear requirements, contradictions independently detected in the source, and unsupported interpretations only when their evidence quotation is present in the source. Priority is assigned using the question's actual field or wording. The page supports priority filters, resolution status, session-only notes, and copying questions.

Both endpoints return the standard JSON success/error envelope and reject incomplete or invalid analysis. Checklist items, completion states, generated questions, resolution states, and notes are shared between routes through in-memory application state; they are not saved to a database or browser storage and are cleared when a new analysis is started.

The Brief page can export the current session as PDF or editable DOCX through `POST /api/exports/pdf` and `POST /api/exports/docx`. If the checklist or questions have not yet been generated in this session, the page calls their existing deterministic endpoints before exporting; existing completion states, user-added items, question resolutions, and notes are retained. The backend independently re-verifies the original analysis and uses it as the trusted baseline: changed brief wording is marked unverified, user-created checklist entries remain unconfirmed, and generated evidence is included only when it still matches. Files are created in memory and returned as attachments; no export files are retained on the server.

### API endpoints

All endpoints are under the configured API base URL (locally, `http://127.0.0.1:5000/api`). Successful responses use `{ "success": true, "message": "...", "data": ... }`; failures use `{ "success": false, "message": "...", "errors": [...] }`.

| Method | Path | Request | Response data |
| --- | --- | --- | --- |
| `GET` | `/health` | None | `{ "status": "ok" }`; confirms API availability only |
| `POST` | `/analyze` | `{ "projectDescription": string }` | Verified analysis categories and evidence; verification is part of this operation |
| `POST` | `/brief` | `{ "projectDescription": string, "analysis": ProjectAnalysis }` | `{ "projectBrief": ProjectBrief }` |
| `POST` | `/deliverables` | `{ "projectDescription": string, "analysis": ProjectAnalysis }` | `{ "deliverables": DeliverableItem[] }` |
| `POST` | `/questions` | `{ "projectDescription": string, "analysis": ProjectAnalysis }` | `{ "questions": ClientClarificationQuestion[] }` |
| `POST` | `/exports/pdf` | Original description, analysis, edited brief, current deliverables and question states | PDF attachment (`application/pdf`) |
| `POST` | `/exports/docx` | Same JSON payload as PDF export | Editable Word attachment (`application/vnd.openxmlformats-officedocument.wordprocessingml.document`) |

The frontend validates successful JSON response shapes before using them. Brief, artifact, and export operations reverify supplied analysis against the original description; export endpoints return binary attachments rather than the JSON success envelope. The frontend must send the original request and complete analysis object. Export dependencies are installed with the backend requirements command above.

## Testing

From Windows CMD, run the focused export tests with `npm test -- --run src/pages/BriefPage.test.tsx src/services/documentExportApi.test.ts` from `frontend` and `py -m pytest tests\test_document_exports.py` from `backend`. Run all frontend tests with `npm test -- --run`, the TypeScript/Vite production build with `npm run build`, and all backend tests with `py -m pytest`. Backend tests mock the LLM service and do not make paid provider calls. No test command or production build is run by the deployment configuration.

## Deployment preparation

No live service has been deployed. Test the deployment settings in staging and confirm provider, platform request-timeout, billing, and data-processing policies before launch.

### Frontend on Vercel

1. Import the repository into Vercel and set the project **Root Directory** to `frontend`.
2. Select the Vite framework preset, build command `npm run build`, and output directory `dist`.
3. Set `VITE_API_BASE_URL` in the Vercel project's build environment to the Render API origin plus `/api`, for example `https://briefready-api.onrender.com/api`. This is a public endpoint, not a credential.
4. `frontend/vercel.json` rewrites application routes to the Vite entry point so React Router routes such as `/results` and `/brief` can be loaded directly.
5. Redeploy after changing the environment variable because Vite embeds it at build time.

### Backend on Render

1. Connect the repository to Render and use the root `render.yaml` blueprint. It configures the `backend` root directory, health check, disabled automatic deploys, and a Gunicorn production start command.
2. Set `FRONTEND_ORIGINS` in the Render service environment to the exact deployed Vercel origin (scheme and host only, no path). Flask-CORS uses this configured allowlist for `/api/*`.
3. Set `LLM_PROVIDER`, `LLM_API_KEY`, and `LLM_MODEL` in Render's environment settings. Set `LLM_BASE_URL` only for an OpenAI-compatible provider. Do not add credentials to the repository or Vercel.
4. Keep `APP_ENV=production` and `FLASK_DEBUG=false`. The Render start command binds Gunicorn to the platform-provided `PORT`; do not use `py run.py` as the production server.
5. The blueprint sets `LLM_TIMEOUT_SECONDS=60` and Gunicorn's worker timeout to 120 seconds. Check the current Render request limits and provider latency for your plan; the synchronous analysis endpoint must finish within the platform's request window.
6. Confirm `GET /api/health` succeeds, then validate real analysis only with an approved provider configuration and non-sensitive test request.

The `render.yaml` uses `sync: false` for operator-supplied values, so no secrets are committed. The example environment files are for local development; production secrets belong in the hosting provider's environment settings. `FRONTEND_ORIGINS` must be changed from localhost for deployment.

### Current scope and limitations

Analysis, its generated brief, checklist, and clarification questions are kept in application state only and disappear when the browser session is reloaded or closed. Brief edits, checklist completion and user-added entries, and question resolution and notes are not persisted. Evidence is checked for traceability and basic lexical support, but not full semantic correctness. The contradiction detector recognizes only a limited set of explicit date, quantity, and opposing-instruction patterns. Model output can still be factually or semantically wrong, so review findings and confirm them with the client. Project titles, objectives, milestones, and acceptance criteria remain `To be confirmed` unless supported analysis provides them; this phase does not infer those details. The system does not include authentication or project history. Backend direct dependencies currently use version ranges and are not represented in a hash-pinned lock file; resolve and review a complete lock before production release.
