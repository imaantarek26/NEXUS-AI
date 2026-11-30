# NEXUS AI — System Architecture

## 1. Overview

NEXUS AI is a Multi-Agent Business Operations Intelligence System built with FastAPI, LangChain, and LangGraph.

It processes business complaint data through coordinated AI agents to generate analytical insights, strategic recommendations, verification results, and executive reports.

The system uses parallel agent execution, retry policies, human approval, and PostgreSQL-backed checkpoint persistence.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Backend API | FastAPI |
| Agent orchestration | LangGraph |
| LLM integration | LangChain + Ollama |
| Language model | Llama 3.2 |
| Database | PostgreSQL |
| Checkpoint persistence | LangGraph PostgresSaver |
| Data analysis | Pandas |
| Research retrieval | DuckDuckGo Search + Trafilatura |
| Frontend | HTML, CSS, JavaScript |
| Testing | Pytest |

## 3. High-Level System Architecture

```mermaid
flowchart TD
    U[User] --> UI[Web Dashboard]
    UI --> API[FastAPI Backend]

    API --> ORCH[LangGraph Orchestrator]

    ORCH --> RA[Research Agent]
    ORCH --> DA[Data Analyst Agent]

    RA --> SA[Strategy Agent]
    DA --> SA

    SA --> VA[Verification Agent]
    VA --> HA[Human Approval]
    HA --> RE[Reporting Agent]

    RE --> DB[(PostgreSQL)]
    API --> DB

    RE --> OUT[Executive Report]
    OUT --> UI
```

## 4. Multi-Agent Architecture

### Orchestrator Agent
Receives the workflow objective and coordinates the execution of downstream agents.

### Research Agent
Retrieves relevant external information, extracts useful content, and produces research evidence.

### Data Analyst Agent
Cleans complaint datasets and performs sentiment analysis, category analysis, trend analysis, and recurring issue detection.

### Strategy Agent
Combines research and analytical results to generate business insights and actionable recommendations.

### Verification Agent
Evaluates workflow outputs before they can proceed to human approval.

### Approval Agent
Introduces a human approval checkpoint before executive reporting.

### Reporting Agent
Produces the final executive report containing findings, analytical results, and recommendations.

## 5. LangGraph Execution Workflow

```mermaid
flowchart TD
    START([START]) --> O[Orchestrator]
    O --> R[Research Agent]
    O --> A[Data Analyst Agent]

    R --> S[Strategy Agent]
    A --> S

    S --> V[Verification Agent]

    V -->|Passed| H[Human Approval]
    V -->|Failed| F([END])

    H -->|Approved| P[Executive Reporting]
    H -->|Rejected| E([END])

    P --> END([END])
```

Research and Data Analyst execute in parallel after orchestration. Strategy runs after both agents complete.

Verification controls whether the workflow can proceed. Human approval determines whether executive reporting is generated.

## 6. Reliability and Fault Tolerance

### Parallel Execution
Research and Data Analyst agents execute concurrently, reducing sequential processing overhead.

### Retry Policies
Main agent retry policy:
- Maximum attempts: 3
- Initial retry interval: 1 second
- Exponential backoff factor: 2
- Maximum interval: 5 seconds
- Jitter enabled

Verification and Reporting retry policy:
- Maximum attempts: 2
- Initial retry interval: 1 second
- Exponential backoff factor: 2
- Maximum interval: 5 seconds
- Jitter enabled

Retries are configured for selected transient exceptions.

### Persistent Checkpointing
Production FastAPI startup initializes `PostgresSaver`, creates the checkpoint tables, and compiles the LangGraph workflow using the PostgreSQL checkpointer.

This supports workflow state persistence and recovery.

The in-memory `MemorySaver` is retained as a fallback for imports and isolated tests.

### Human-in-the-Loop
The Approval Agent introduces an explicit approval checkpoint. Reporting only proceeds when approval status is `approved`.

## 7. Application Lifecycle

```mermaid
flowchart TD
    A[FastAPI Startup] --> B[Configure PostgreSQL Checkpointer]
    B --> C[Initialize Checkpoint Tables]
    C --> D[Compile LangGraph Workflow]
    D --> E[Serve API Requests]
    E --> F[FastAPI Shutdown]
    F --> G[Close Checkpointer Connection]
```

## 8. Key Design Principles

- Modular agent responsibilities.
- Parallel processing where dependencies permit.
- Persistent workflow state.
- Controlled retries for transient failures.
- Verification before approval.
- Human oversight before final reporting.
- Separation of analysis, strategy, and reporting.

## 9. Project Status

NEXUS AI has completed its core multi-agent implementation, advanced analytics, reliability mechanisms, executive reporting, and backend validation.

The backend test suite has 86 passing tests at the time of portfolio documentation.

---

**Repository:** https://github.com/imaantarek26/NEXUS-AI