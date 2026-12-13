# BriefReady — AI-Powered Project Requirement Analysis Platform

**Transform vague project ideas into clear, structured, and actionable project requirements.**

BriefReady is an AI-powered project requirement analysis platform that converts unstructured natural-language project descriptions into structured, evidence-based project briefs.

It helps users understand what a project actually requires by extracting requirements, identifying ambiguities, highlighting missing decisions, detecting potential contradictions, and generating structured deliverables and clarification questions.

Instead of manually interpreting lengthy or unclear project descriptions, users can use BriefReady to organise project information into a more understandable and actionable format.

---

## Table of Contents

1. [Overview](#1-overview)
2. [Problem Statement](#2-problem-statement)
3. [Solution](#3-solution)
4. [Features](#4-features)
5. [Technology Stack](#5-technology-stack)
6. [System Architecture](#6-system-architecture)
7. [Application Workflow](#7-application-workflow)
8. [Project Structure](#8-project-structure)
9. [Installation and Setup](#9-installation-and-setup)
10. [Environment Configuration](#10-environment-configuration)
11. [API Documentation](#11-api-documentation)
12. [AI Analysis and Validation](#12-ai-analysis-and-validation)
13. [Testing and Quality Assurance](#13-testing-and-quality-assurance)
14. [Deployment](#14-deployment)
15. [Limitations](#15-limitations)
16. [Future Roadmap](#16-future-roadmap)
17. [Contributing](#17-contributing)
18. [License](#18-license)

---

## 1. Overview

Project requirements are often communicated through informal conversations, lengthy descriptions, or incomplete documentation. Such descriptions may contain vague statements, missing information, conflicting expectations, and decisions that have not yet been finalised.

BriefReady addresses this challenge using artificial intelligence.

Users provide a natural-language project description, and the platform analyses it to produce structured requirements, an editable project brief, project deliverables, and prioritised clarification questions.

The platform focuses on making project requirements easier to understand, review, validate, and communicate before development begins.

**Live Application:** https://brief-ready-eta.vercel.app/

**Backend:** https://briefready-uivz.onrender.com

---

## 2. Problem Statement

Unclear project requirements are one of the common challenges in software development and project management.

Project descriptions frequently contain:

- Ambiguous or vague statements.
- Incomplete functional requirements.
- Missing technical and business decisions.
- Contradictory expectations.
- Unspecified deliverables.
- Unclear project constraints.
- Requirements that need further clarification.

Manually identifying these issues can be time-consuming and may lead to misunderstandings between clients, developers, and project teams.

There is a need for a system that can analyse unstructured project descriptions and transform them into organised, traceable, and actionable information.

---

## 3. Solution

BriefReady provides an AI-powered workflow for analysing project descriptions and organising their requirements.

The user submits a project description through the web application. The backend processes the request using the Gemini AI model and converts the response into a structured format.

The application then presents the extracted information, allowing users to review and edit requirements, resolve unclear items, and generate project documentation.

BriefReady aims to reduce ambiguity, improve requirement understanding, and make early-stage project planning more systematic.

---

## 4. Features

### AI-Powered Requirement Analysis
- Accepts natural-language project descriptions.
- Uses Google Gemini AI to analyse project information.
- Extracts individual project requirements.
- Classifies requirements into structured categories.
- Identifies vague and unclear requirements.
- Detects missing decisions and incomplete information.

### Requirement Traceability and Validation
- Links extracted requirements to evidence from the original description.
- Identifies potential contradictions between requirements.
- Analyses relationships and dependencies between requirements.
- Validates AI-generated responses against a defined response schema.
- Normalises unexpected response structures.
- Marks unresolved decisions for confirmation rather than inventing answers.

### Interactive Project Brief
- Generates structured project briefs.
- Allows users to edit extracted requirements.
- Allows users to resolve unclear requirements.
- Keeps unresolved information identifiable.
- Organises project information into a more understandable format.

### Project Planning Outputs
- Generates structured project deliverables.
- Generates prioritised clarification questions.
- Helps identify information that should be confirmed before development.

### Document Export
- Exports generated project documentation as PDF.
- Exports generated project documentation as DOCX.
- Supports copying generated content.

### Reliability and Error Handling
- Validates API inputs.
- Validates structured AI responses.
- Handles malformed and unexpected AI output.
- Provides API error handling and diagnostic logging.

---

## 5. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React 18 | User interface |
| Frontend language | TypeScript | Type-safe application development |
| Build tool | Vite | Frontend development and production builds |
| Styling | Tailwind CSS | Responsive UI styling |
| Routing | React Router | Frontend navigation |
| Backend | Python | Backend implementation |
| Backend framework | Flask | REST API development |
| AI model | Google Gemini | Natural-language requirement analysis |
| AI SDK | Google Gen AI Python SDK | Gemini API integration |
| Backend testing | pytest | Automated backend testing |
| Frontend testing | Vitest | Frontend unit testing |
| Frontend hosting | Vercel | Frontend deployment |
| Backend hosting | Render | Backend deployment |

---

## 6. System Architecture

BriefReady follows a frontend-backend architecture in which the React application communicates with a Flask REST API. The backend coordinates AI-based requirement analysis, response validation, and document generation.

### Architecture Diagram

```mermaid
flowchart TB
    U["User"]

    subgraph FRONTEND["Frontend Layer - Vercel"]
        UI["React 18 Application"]
        ROUTER["React Router"]
        COMPONENTS["TypeScript UI Components"]
        API["Frontend API Service"]
        UI --> ROUTER
        ROUTER --> COMPONENTS
        COMPONENTS --> API
    end

    subgraph BACKEND["Backend Layer - Render"]
        FLASK["Flask Application"]
        ROUTES["REST API Routes"]
        VALIDATION["Input Validation"]
        ANALYSIS["Analysis Service"]
        DISPATCHER["LLM Dispatcher"]
        PROVIDER["Gemini Provider"]

        FLASK --> ROUTES
        ROUTES --> VALIDATION
        VALIDATION --> ANALYSIS
        ANALYSIS --> DISPATCHER
        DISPATCHER --> PROVIDER
    end

    subgraph AI["AI Processing Layer"]
        GEMINI["Google Gemini AI"]
        EXTRACTION["Response Extraction"]
        NORMALISATION["JSON Normalisation"]
        SCHEMA["Analysis Response Schema Validation"]
        EVIDENCE["Evidence Verification"]
        CONTRADICTIONS["Contradiction and Relationship Analysis"]

        GEMINI --> EXTRACTION
        EXTRACTION --> NORMALISATION
        NORMALISATION --> SCHEMA
        SCHEMA --> EVIDENCE
        EVIDENCE --> CONTRADICTIONS
    end

    subgraph OUTPUT["Application Outputs"]
        REQUIREMENTS["Structured Requirements"]
        BRIEF["Editable Project Brief"]
        DELIVERABLES["Project Deliverables"]
        QUESTIONS["Clarification Questions"]
        PDF["PDF Export"]
        DOCX["DOCX Export"]
    end

    U --> UI
    API -->|"HTTP REST API"| FLASK
    PROVIDER -->|"Gemini API Request"| GEMINI
    CONTRADICTIONS --> ANALYSIS
    ANALYSIS --> REQUIREMENTS
    REQUIREMENTS --> BRIEF
    REQUIREMENTS --> DELIVERABLES
    REQUIREMENTS --> QUESTIONS
    BRIEF --> PDF
    BRIEF --> DOCX
    BRIEF --> API
    DELIVERABLES --> API
    QUESTIONS --> API
```

### Architecture Components

**1. Frontend Layer**

The React frontend provides the user interface for submitting project descriptions, viewing analysis results, editing requirements, resolving unclear items, and accessing generated documents.

**2. Backend Layer**

The Flask backend exposes REST API endpoints and coordinates the application's processing logic. It receives requests, validates inputs, invokes the analysis service, and returns structured responses.

**3. Analysis Service**

The analysis service coordinates the requirement analysis workflow and communicates with the configured LLM provider through the LLM dispatcher.

**4. Gemini Provider**

The Gemini provider integrates with Google's Gemini AI through the official Google Gen AI Python SDK.

**5. Validation Layer**

The response validation pipeline extracts and normalises AI responses, validates them against the expected schema, and performs evidence and contradiction checks.

**6. Output Layer**

The application produces structured requirements, project briefs, deliverables, clarification questions, and downloadable PDF and DOCX documents.

### Infrastructure

- Frontend application: Vercel.
- Backend application: Render.
- AI processing: Google Gemini API.

---

## 7. Application Workflow

The application follows this workflow:

1. The user opens the BriefReady web application.
2. The user enters a natural-language project description.
3. The frontend sends the description to the Flask backend.
4. The backend validates the incoming request.
5. The analysis service invokes the LLM dispatcher.
6. The Gemini provider sends the analysis request to Google Gemini.
7. Gemini generates a structured response.
8. The backend extracts and normalises the response.
9. The response is validated against the analysis schema.
10. Evidence verification and contradiction analysis are performed.
11. Structured results are returned to the frontend.
12. The user reviews and edits requirements.
13. The user resolves unclear information where possible.
14. The application generates project briefs, deliverables, and clarification questions.
15. Users can export supported documents as PDF or DOCX.

---

## 8. Project Structure

The following is a high-level representation of the project organisation. Refer to the repository for the exact files and directories.

```text
BriefReady/
│
├── frontend/
│   ├── src/
│   │   ├── services/
│   │   │   └── api.ts
│   │   ├── components/
│   │   ├── pages/
│   │   └── ...
│   │
│   ├── package.json
│   ├── vite.config.ts
│   └── ...
│
├── backend/
│   ├── app/
│   │   ├── schemas/
│   │   │   └── analysis_response.py
│   │   ├── services/
│   │   │   ├── providers/
│   │   │   │   └── gemini.py
│   │   │   └── analysis_service.py
│   │   ├── ...
│   │   └── __init__.py
│   │
│   ├── config/
│   │   └── settings.py
│   ├── tests/
│   ├── requirements.txt
│   └── run.py
│
├── .gitignore
└── README.md
```

**Frontend:** Contains the React application, UI components, pages, and API communication services.

**Backend:** Contains Flask application logic, REST API routes, analysis services, AI provider integration, schemas, configuration, and tests.

**Tests:** Contains automated backend and frontend tests.

---

## 9. Installation and Setup

Follow these instructions to run BriefReady locally.

### Prerequisites

Install the following:

- Git
- Python (compatible with the backend project configuration)
- Node.js and npm
- A Google Gemini API key

### Step 1: Clone the repository

```bash
git clone <YOUR_PUBLIC_GITHUB_REPOSITORY_URL>
```

Navigate into the project:

```bash
cd BriefReady
```

### Step 2: Set up the backend

Navigate to the backend directory:

```bash
cd backend
```

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate the environment on Windows CMD:

```cmd
.venv\Scripts\activate
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

Install backend dependencies:

```bash
pip install -r requirements.txt
```

Configure the backend environment variables as described in the next section.

Start the backend:

```bash
python run.py
```

The local backend is expected to be available at:

```text
http://127.0.0.1:5000
```

### Step 3: Set up the frontend

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Create the frontend environment file and configure:

```env
VITE_API_BASE_URL=http://127.0.0.1:5000/api
```

Start the development server:

```bash
npm run dev
```

The frontend is generally available at:

```text
http://localhost:5173
```

Keep both the backend and frontend development servers running while using the local application.

---

## 10. Environment Configuration

BriefReady uses environment variables to configure backend services and frontend API communication.

### Backend Configuration

Configure the following variables in the backend environment, according to the application's settings:

| Variable | Purpose | Example |
|---|---|---|
| `LLM_PROVIDER` | Selects the AI provider | `gemini` |
| `LLM_MODEL` | Configures the Gemini model | `gemini-3.5-flash-lite` |
| `LLM_API_KEY` | Authenticates with the Gemini API | `your_gemini_api_key` |
| `FLASK_DEBUG` | Controls Flask debug mode | `false` |
| `FRONTEND_ORIGINS` | Allowed frontend origins for CORS | `http://localhost:5173` |

### Frontend Configuration

| Variable | Purpose | Example |
|---|---|---|
| `VITE_API_BASE_URL` | Backend API base URL | `http://127.0.0.1:5000/api` |

The actual environment variables should be verified against the current backend configuration before deployment.

### Security Notes

- Never commit `.env` files to GitHub.
- Never expose Gemini API keys in frontend code.
- Never use `VITE_` variables for private credentials.
- Store production secrets in the backend hosting environment.
- Keep `.env.example` files limited to placeholder values.

---

## 11. API Documentation

BriefReady exposes REST API endpoints through its Flask backend.

The following endpoints represent the application's implemented API surface.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Checks backend health |
| POST | `/api/analyze` | Analyses project descriptions |
| POST | `/api/brief` | Generates a structured project brief |
| POST | `/api/deliverables` | Generates project deliverables |
| POST | `/api/questions` | Generates clarification questions |
| POST | `/api/requirements/resolve` | Resolves unclear requirements |
| POST | `/api/exports/pdf` | Generates PDF exports |
| POST | `/api/exports/docx` | Generates DOCX exports |

### Health Check

```http
GET /api/health
```

Used to check backend availability.

### Requirement Analysis

```http
POST /api/analyze
```

Processes a project description and returns structured requirement analysis.

### Project Brief Generation

```http
POST /api/brief
```

Generates a structured project brief.

### Deliverables Generation

```http
POST /api/deliverables
```

Generates a structured list of project deliverables.

### Clarification Questions

```http
POST /api/questions
```

Generates questions to clarify missing or ambiguous requirements.

### Requirement Resolution

```http
POST /api/requirements/resolve
```

Processes user-provided clarification or resolution information.

### PDF Export

```http
POST /api/exports/pdf
```

Generates a PDF document.

### DOCX Export

```http
POST /api/exports/docx
```

Generates a DOCX document.

Request and response fields are defined by the backend implementation. Refer to the Flask route handlers and schemas for the exact payload structures.

---

## 12. AI Analysis and Validation

BriefReady uses Google Gemini to interpret natural-language project descriptions.

The AI analysis workflow is designed to produce structured information rather than simply returning a general text summary.

### Analysis Process

**1. Natural-Language Input**

The user provides a project description containing the project's goals, requirements, constraints, and unresolved decisions.

**2. AI Processing**

The backend sends the description to the configured Gemini model through the LLM dispatcher and Gemini provider.

**3. Structured Response Generation**

The model is instructed to generate information following a defined analysis response schema.

**4. Response Extraction and Normalisation**

The backend extracts the generated response and normalises supported response structures and values.

**5. Schema Validation**

The response is checked against the expected structure. Missing required fields, invalid values, and unexpected structures are handled through validation.

**6. Evidence Verification**

Extracted requirements are checked against the original project description to improve traceability and reduce unsupported assumptions.

**7. Contradiction and Relationship Analysis**

Potential conflicts and relationships between requirements are identified.

**8. Frontend Presentation**

Validated results are returned to the frontend for review and further interaction.

### Reliability Considerations

AI-generated responses can be incomplete or inconsistent. BriefReady therefore uses structured response handling, validation, and evidence checks to improve reliability.

The system does not guarantee that every AI-generated requirement is correct. Users should review important requirements before using them for actual development decisions.

---

## 13. Testing and Quality Assurance

BriefReady uses automated testing to validate frontend and backend behaviour.

### Backend Testing

The backend uses pytest.

Testing areas include:

- Flask API routes.
- Analysis service behaviour.
- Gemini provider integration.
- Response extraction and normalisation.
- Structured schema validation.
- Missing and invalid response fields.
- Malformed JSON handling.
- Evidence verification.
- Error handling.

### Frontend Testing

The frontend uses Vitest.

Testing areas include:

- API service behaviour.
- Frontend error handling.
- Application service logic.
- Expected response handling.

### Integration and Deployment Testing

Additional checks have included:

- Backend health endpoint checks.
- Production API connectivity.
- CORS preflight requests.
- API validation responses.
- Production analysis requests.
- Cold-start timeout investigation.

### Previously Recorded Test Results

| Test Area | Previously Recorded Result |
|---|---:|
| Backend pytest | 180 passed |
| Frontend Vitest | 67 passed |
| Frontend production build | Successful |

These are previously recorded local results, not a claim that tests have been rerun against every current deployment.

Production AI analysis must be tested separately because successful local tests do not guarantee successful production operation.

---

## 14. Deployment

BriefReady uses separate hosting services for the frontend and backend.

### Frontend Deployment — Vercel

Production URL:

https://brief-ready-eta.vercel.app/

The React application is deployed on Vercel.

Configure the frontend environment variable:

```env
VITE_API_BASE_URL=https://briefready-uivz.onrender.com/api
```

This allows the frontend to communicate with the deployed backend.

### Backend Deployment — Render

Production URL:

https://briefready-uivz.onrender.com

The Flask backend is deployed on Render.

Configure backend environment variables, including:

```env
LLM_PROVIDER=gemini
LLM_MODEL=gemini-3.5-flash-lite
LLM_API_KEY=your_gemini_api_key
FLASK_DEBUG=false
FRONTEND_ORIGINS=https://brief-ready-eta.vercel.app
```

Use the actual production configuration and never publish secret values.

### Deployment Considerations

- The frontend API URL must point to the production backend.
- The backend CORS configuration must allow the deployed frontend origin.
- Gemini credentials must remain on the backend.
- Frontend environment changes require a new Vite production build and deployment.
- Render free-tier services may experience cold starts, which can increase initial response times.

---

## 15. Limitations

The current implementation has the following known limitations:

- Project information is maintained in frontend application state rather than persistent database-backed storage.
- Project data may be lost when the page is fully reloaded.
- User authentication and account management are not currently implemented.
- Persistent project history is not available.
- AI analysis depends on the availability and behaviour of the external Gemini API.
- AI-generated results require user review.
- Production reliability must be verified independently of local testing.

The production Gemini response-format issue observed during the latest testing must be resolved and verified before claiming that the complete AI analysis workflow is operational.

---

## 16. Future Roadmap

### 1. Production AI Reliability and Monitoring

Complete production verification of the Gemini analysis pipeline.

Planned work:
- Improve production error monitoring.
- Test different project description complexities.
- Improve recovery from invalid AI responses.
- Monitor API availability and response times.

**Beneficiaries:** All BriefReady users.

### 2. User Accounts and Persistent Project Storage

Introduce authentication and database-backed storage.

Planned work:
- User registration and login.
- Save and reopen projects.
- Maintain project history.
- Continue editing previously generated briefs.

**Beneficiaries:** Students, freelancers, project managers, and development teams.

### 3. Team Collaboration

Introduce collaborative project review.

Planned work:
- Multiple project participants.
- Comments and feedback on requirements.
- Requirement approval workflows.
- Change tracking.

**Beneficiaries:** Clients, developers, and project coordinators.

### 4. Advanced Requirement Management

Extend requirement tracking.

Planned work:
- Requirement priority management.
- Requirement ownership.
- Status tracking.
- Stronger requirement-to-deliverable traceability.

**Beneficiaries:** Project managers and software development teams.

### 5. Additional Exports and Integrations

Improve document and workflow interoperability.

Planned work:
- Additional document export formats.
- Customisable project brief templates.
- Project-management tool integrations.
- Improved sharing and collaboration options.

**Beneficiaries:** Teams that use existing project-management platforms.

---

## 17. Contributing

Contributions and suggestions that improve BriefReady are welcome.

A general contribution workflow:

1. Fork the repository.
2. Create a feature branch.
3. Implement your changes.
4. Add appropriate tests.
5. Verify the application locally.
6. Submit a pull request describing your changes.

Please ensure that no API keys, credentials, or private environment files are included in contributions.

---

## 18. License

No license is specified in this documentation. Refer to the repository's LICENSE file, if available, for the applicable licensing terms.

---

**BriefReady — Making project requirements clearer, more structured, and easier to act upon.**