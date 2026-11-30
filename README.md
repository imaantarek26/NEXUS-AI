
# NEXUS AI
### Multi-Agent Business Operations Intelligence System

NEXUS AI is an AI-powered business operations intelligence platform designed to transform customer complaint data into actionable business insights through an orchestrated multi-agent architecture.

Built with Python, FastAPI, LangChain, LangGraph, PostgreSQL, and Ollama, the system combines research, data analytics, strategic reasoning, verification, human approval, and executive reporting into a coordinated workflow.

## Key Features

- **Multi-Agent Architecture:** Specialized agents collaborate to process business objectives and complaint datasets.
- **LLM Integration:** Local LLM execution through Ollama and LangChain.
- **Research and Information Retrieval:** Web search, webpage extraction, source validation, and evidence-based research synthesis.
- **Advanced Sentiment Analytics:** Lexicon-based sentiment scoring, severity classification, emotion detection, and confidence analysis.
- **Business Analytics:** Complaint trends, category-level analysis, recurring patterns, and emerging issue detection.
- **Strategic Recommendations:** Prioritized business recommendations based on analytical findings.
- **Parallel Execution:** LangGraph coordinates independent research and analytical tasks.
- **Fault Tolerance:** Retry policies, error handling, and workflow recovery.
- **Persistent Checkpointing:** PostgreSQL-backed LangGraph state persistence.
- **Human-in-the-Loop Approval:** Explicit approval before a workflow can be completed.
- **Executive Reporting:** Consolidated analytical findings and strategic recommendations in generated reports.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| API Framework | FastAPI |
| Agent Framework | LangChain |
| Workflow Orchestration | LangGraph |
| Language Model Runtime | Ollama |
| Language Model | Llama 3.2 |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Data Processing | Pandas |
| Web Research | DDGS |
| Web Content Extraction | Trafilatura |
| Report Generation | ReportLab |
| Frontend | HTML, CSS, JavaScript, Jinja2 |
| Package and Environment Management | uv |
| Testing | Pytest |

## System Architecture

NEXUS AI uses a modular multi-agent architecture. Each specialized agent performs a defined responsibility while LangGraph manages workflow execution and shared state.

### Agent Responsibilities

| Agent | Responsibility |
|---|---|
| Research Agent | Retrieves external information and validates research evidence. |
| Data Analyst Agent | Cleans complaint data and performs sentiment, trend, and pattern analysis. |
| Strategy Agent | Converts analytical findings into prioritized business recommendations. |
| Verification Agent | Checks analytical outputs and recommendations for validity. |
| Approval Agent | Requests explicit human approval before workflow completion. |
| Reporting Agent | Consolidates findings into an executive report. |

### Workflow Execution

1. A business objective and complaint dataset enter the workflow.
2. The orchestrator coordinates research and data analysis.
3. Research and analytical tasks execute in parallel where appropriate.
4. The Strategy Agent develops business recommendations.
5. The Verification Agent evaluates the results.
6. The Approval Agent requests human authorization.
7. The Reporting Agent generates the final executive report.
8. PostgreSQL-backed checkpoints support persistence and recovery.

## Advanced Analytics

### Sentiment Analytics
- Positive, negative, and neutral classification.
- Normalized sentiment scores.
- Sentiment severity classification.
- Emotion detection.
- Category-level sentiment risk.
- Confidence distribution.

### Complaint Trend Analysis
- Monthly complaint trends.
- Category-level trend direction.
- Percentage changes.
- High-volume category identification.
- Missing category-month handling.

### Recurring and Emerging Issues
- Keyword and bigram pattern detection.
- Recurring complaint identification.
- Category associations.
- Emerging issue detection using recent monthly activity.

### Strategic Intelligence
- Rule-based business recommendations.
- Priority escalation based on analytical risk.
- Trend-aware recommendations.
- Recurring and emerging issue actions.
- Consolidated strategic summaries.

## Project Structure

```text
backend/
├── app/
│   ├── agents/
│   │   ├── analyst.py
│   │   ├── approval.py
│   │   ├── orchestrator.py
│   │   ├── reporting.py
│   │   ├── research.py
│   │   ├── research_retrieval.py
│   │   ├── strategy.py
│   │   └── verification.py
│   ├── database/
│   ├── graph/
│   │   ├── state.py
│   │   └── workflow.py
│   ├── routes/
│   ├── services/
│   ├── static/
│   ├── templates/
│   ├── cli.py
│   ├── llm.py
│   ├── main.py
│   └── schemas.py
├── tests/
├── pyproject.toml
├── uv.lock
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.13 or later
- uv package manager
- PostgreSQL
- Ollama

### 1. Clone the Repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd NEXUS-AI/backend
```

### 2. Install Dependencies

```bash
uv sync
```


### 3. Configure Environment Variables

Create your local environment file from the provided template:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure the following PostgreSQL settings:

- `DB_USER`
- `DB_PASSWORD`
- `DB_HOST`
- `DB_PORT`
- `DB_NAME`

Make sure the PostgreSQL database specified by `DB_NAME` exists and is accessible.

Configure the Ollama settings if needed:

- `OLLAMA_MODEL` (default: `llama3.2:1b`)
- `NEXUS_AI_OFFLINE_MODE` (set to `true` to disable LLM inference)

Keep `.env` private. Never commit database credentials or other secrets to Git.


### 4. Prepare Ollama

Install Ollama and pull the configured model:

```bash
ollama pull llama3.2:1b
```

Ensure Ollama is running before executing workflows that require the local LLM.

### 5. Run the Application

```bash
uv run nexus-ai
```

Alternatively:

```bash
uv run python -m uvicorn app.main:app
```

The application runs at:

http://127.0.0.1:8000

API documentation:

http://127.0.0.1:8000/docs

## Running Tests

Execute the complete backend test suite:

```bash
uv run python -m pytest -q
```

The project has previously passed **86 automated tests** covering its agents, analytics, research, workflow orchestration, verification, reporting, and recovery functionality.

## Design Considerations and Limitations

- Sentiment scores and emotion classifications use lexicon-based heuristics rather than a separately trained sentiment model.
- Emotion categories may overlap.
- Sarcasm and complex contextual language may not be interpreted accurately.
- Research quality depends on source availability and retrieved content.
- Business recommendations combine analytical signals with predefined strategic rules.
- Human approval is required before a workflow is marked completed.

## Future Improvements

- Context-aware and model-assisted sentiment analysis.
- Expanded research source evaluation.
- More advanced predictive analytics.
- Additional business performance indicators.
- Improved recommendation evaluation and benchmarking.

## Project Status

Core development phases are complete, including LLM integration, research retrieval, advanced analytics, multi-agent orchestration, fault tolerance, checkpoint recovery, verification, approval, and executive reporting.

Portfolio preparation and final project validation are in progress.
