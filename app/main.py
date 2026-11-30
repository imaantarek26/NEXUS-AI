
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from langgraph.checkpoint.postgres import PostgresSaver

from app.routes.workflows import router as workflow_router
from app.routes.reports import router as reports_router
from app.database.connection import database_url
from app.graph.workflow import build_graph


BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and close PostgreSQL-backed LangGraph checkpointing."""

    checkpoint_url = database_url.set(
        drivername="postgresql"
    ).render_as_string(hide_password=False)

    with PostgresSaver.from_conn_string(checkpoint_url) as checkpointer:
        # Create LangGraph checkpoint tables if they do not exist.
        checkpointer.setup()

        # Compile the graph using persistent PostgreSQL checkpoints.
        app.state.nexus_graph = build_graph(checkpointer)

        yield


app = FastAPI(
    title="NEXUS AI",
    description="Multi-Agent Business Operations Intelligence System",
    version="0.1.0",
    lifespan=lifespan
)


# Serve CSS, JavaScript and images
app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)


# HTML templates
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/")
def dashboard(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"title": "NEXUS AI | Command Center"}
    )


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "NEXUS AI"
    }


# Existing API routes
app.include_router(workflow_router)
app.include_router(reports_router)
