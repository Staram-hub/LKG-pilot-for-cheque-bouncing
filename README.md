# LKG Pilot for Cheque Bouncing Case Analysis

An AI-assisted legal judgement system that analyses cheque bouncing cases under India's **Negotiable Instruments Act, 1881** (Sections 138–143). This project is released as part of a **Corporate Social Responsibility (CSR)** initiative for **research purposes only**.

---

## Overview

LKG Pilot automates the end-to-end workflow of a cheque bouncing case — from complaint filing through cross-examination, evidence analysis, precedent retrieval, and final judgement drafting. It uses a multi-agent agentic pipeline powered by LLMs and a Neo4j knowledge graph of legal precedents.

### Key Capabilities

- **Complaint Processing** — Extracts structured facts (parties, cheques, demand notices, proof of delivery) from uploaded complaint documents via OCR.
- **Evidence Validation** — Automatically validates extracted evidence for completeness and consistency (e.g., cheque amounts vs. demand notice, dishonour memo matching).
- **Cross-Examination** — Identifies doubtful elements when cross-examination documents challenge existing evidence.
- **Accused Evidence Processing** — Extracts and stores the accused's counter-evidence.
- **Arguments Analysis** — Extracts legal arguments from both parties and frames issues of law.
- **Precedent Retrieval** — Uses vector similarity search over a Neo4j knowledge graph to find relevant precedent cases for each issue of law.
- **Issue Resolution** — Resolves issues of law using precedent cases and applicable legislation, and determines if issues of fact are proven beyond reasonable doubt.
- **Judgement Drafting** — Generates a structured draft judgement including sentencing (for conviction) or acquittal reasoning, with sentence mitigation support.

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   FastAPI Backend                     │
│                                                       │
│  ┌──────────────┐    ┌──────────────────────────┐    │
│  │   Routers    │───▶│   Agentic Pipeline (v2)  │    │
│  │  (REST API)  │    │                          │    │
│  └──────────────┘    │  Complaint Runner        │    │
│                      │  Cross-Exam Runner       │    │
│                      │  Accused Facts Runner    │    │
│                      │  Arguments Runner        │    │
│                      │  Evidence Resolution     │    │
│                      │  Judgement Runner         │    │
│                      └──────────┬───────────────┘    │
│                                 │                     │
│            ┌────────────────────┼──────────────┐     │
│            ▼                    ▼               ▼     │
│     ┌────────────┐    ┌──────────────┐  ┌──────────┐│
│     │  OpenAI    │    │   Neo4j      │  │  Local   ││
│     │  LLM API   │    │ Graph DB     │  │  Storage ││
│     └────────────┘    └──────────────┘  └──────────┘│
└─────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Component | Technology |
|---|---|
| **Framework** | FastAPI (Python 3.11+) |
| **LLM** | OpenAI GPT-4o / GPT-4o-mini |
| **Knowledge Graph** | Neo4j (precedent cases, legislation) |
| **PDF/OCR** | pdf2image + pytesseract |
| **Data Validation** | Pydantic v2 |
| **Storage** | Local file-based (JSON) |

---

## Project Structure

```
src/
├── main.py                          # FastAPI entry point
├── configurations/
│   └── config.py                    # Environment settings (OpenAI, Neo4j)
├── routers/
│   ├── get_judgement_agentic.py    # API endpoints
│   └── ping_neo4j.py               # Database health check
├── modules/
│   ├── llm_api.py                   # OpenAI LLM abstraction layer
│   ├── retrieve_neo4j.py            # Neo4j graph operations & vector search
│   ├── preprocessing_models.py      # PDF extraction & local storage
│   ├── cypher_queries.py            # Neo4j Cypher queries
│   └── agentic_2/                   # Core agentic pipeline
│       ├── extraction.py            # Fact extraction & validation agents
│       ├── agents_judgement.py       # Sentencing & judgement agents
│       ├── runner_2.py              # Pipeline runners (complaint, cross-exam, etc.)
│       └── judgement_runner.py       # Judgement drafting pipeline
├── models/
│   ├── data_models.py               # Base Pydantic schemas
│   └── models_2/
│       └── data_models.py           # v2 extended schemas
├── prompts/
│   └── prompts_2/
│       ├── prompts.py               # LLM prompt templates
│       └── summary_prompts.py       # Step summary prompts
└── helper/
    └── helper.py                    # Logging & utility functions
```

---

## Getting Started

### Prerequisites

- **Python 3.11+**
- **Tesseract OCR** — Install via your system package manager:
  ```bash
  # Ubuntu/Debian
  sudo apt-get install tesseract-ocr poppler-utils

  # macOS
  brew install tesseract poppler
  ```
- **Neo4j** — A running Neo4j instance (local or cloud). The graph should be pre-populated with precedent cases and legislation data.
- **OpenAI API Key** — A valid API key with access to GPT-4o or GPT-4o-mini.

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd <repo_name>

# Create a virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your actual values
```

### Running the Server

```bash
fastapi dev src/main.py --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Health check |
| `GET` | `/ping_db` | Neo4j database connectivity check |
| `POST` | `/upload_complaint_file` | Upload and process complaint document |
| `POST` | `/cross_examination_file` | Cross-examine complainant/accused evidence |
| `POST` | `/upload_accused_file` | Upload and process accused's evidence |
| `POST` | `/upload_arguments_file` | Process arguments for either party |
| `POST` | `/draft_judgement` | Generate draft judgement (convict/acquit) |
| `POST` | `/upload_mitigating_document` | Upload mitigating circumstances document |

### Typical Workflow

1. **Upload Complaint** → `/upload_complaint_file` (extracts facts, validates evidence)
2. **Cross-Examine Complainant** → `/cross_examination_file` (identifies doubtful elements)
3. **Upload Accused Evidence** → `/upload_accused_file` (extracts counter-evidence)
4. **Cross-Examine Accused** → `/cross_examination_file` (identifies doubtful elements)
5. **Upload Arguments** → `/upload_arguments_file` (both parties — triggers precedent retrieval and issue analysis)
6. **Upload Mitigating Document** *(optional)* → `/upload_mitigating_document`
7. **Draft Judgement** → `/draft_judgement` (generates final judgement with sentencing)

---

## Neo4j Knowledge Graph Schema

The system uses a property graph with the following node types and relationships:

**Node Types:** `CaseDetails`, `Petitioner`, `Respondent`, `Case` (precedent), `Facts`, `HeadNote`, `extractedCaseRecord`, `RPC`, `Court`, `BenchCoram`, `section` (legislation), `issue_of_law`

**Key Relationships:** `HAS_FACT`, `HAS_RPC`, `HAS_SECTION`, `HAS_SUBSECTION`, `CASE_REFERRED`

Pre-populating the graph with precedent cases and NIA legislation (Sections 138–143) is required for the precedent retrieval and issue analysis features to function.

---

## Configuration

All configuration is via environment variables. See `.env.example` for the full list:

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | Your OpenAI API key |
| `OPENAI_MODEL_NAME` | Model for structured extraction (e.g., `gpt-4o-mini`) |
| `OPENAI_MODEL_NAME_4o` | Model for advanced reasoning (e.g., `gpt-4o`) |
| `OPENAI_EMBEDDINGS_MODEL_NAME` | Embeddings model for vector search |
| `NEO4J_URI` | Neo4j connection URI |
| `NEO4J_USERNAME` | Neo4j username |
| `NEO4J_PASSWORD` | Neo4j password |
| `PDF_TO_IMAGE` | PDF extraction method (default: `PYTESSERACT`) |

---

## Research Notes

This codebase is released for **research and educational purposes**. Some considerations:

- **Prompts** are simplified generic versions. Production deployments would benefit from domain-specific prompt engineering.
- **Storage** uses local files instead of cloud blob storage. For production, consider integrating a proper object store.
- **Authentication** is not implemented. Add appropriate auth middleware before any non-research deployment.
- **Precedent data** is not included. You will need to populate the Neo4j graph with your own legal precedent dataset.

