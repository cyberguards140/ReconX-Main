import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from reconx.api.routes import (
    admin,
    assets,
    auth,
    intelligence,
    plugins,
    recon,
    reports,
    tools,
    users,
    workflows,
    workspace,
)
from reconx.api.websocket import router as ws_router
from reconx.config.settings import settings
from reconx.config.startup_checks import run_startup_checks
from reconx.core.database.session import engine
from reconx.core.jobs.worker import job_worker
from reconx.observability.health import router as health_router
from reconx.observability.monitoring import router as monitoring_router
from reconx.observability.tracing import TracingMiddleware


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Manage database-engine lifecycle and background job worker."""
    run_startup_checks()
    worker_task = asyncio.create_task(job_worker.start())
    yield
    job_worker.stop()
    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass
    await engine.dispose()


app = FastAPI(
    title="ReconX API",
    version="3.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# CORS middleware for local frontend dashboard communication (configuration-driven)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.security.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(TracingMiddleware)

# V1 API Routes
app.include_router(auth.router, prefix="/api/v1", tags=["auth"])
app.include_router(users.router, prefix="/api/v1", tags=["users"])
app.include_router(admin.router, prefix="/api/v1", tags=["admin"])
app.include_router(workspace.router, prefix="/api/v1", tags=["workspace"])
app.include_router(tools.router, prefix="/api/v1", tags=["tools"])
app.include_router(assets.router, prefix="/api/v1", tags=["assets"])
app.include_router(reports.router, prefix="/api/v1", tags=["reports"])
app.include_router(plugins.router, prefix="/api/v1", tags=["plugins"])
app.include_router(workflows.router, prefix="/api/v1", tags=["workflows"])
app.include_router(intelligence.router, prefix="/api/v1", tags=["intelligence"])
app.include_router(intelligence.router, prefix="/api", tags=["intelligence"])
app.include_router(recon.router, prefix="/api/v1", tags=["reconnaissance"])
app.include_router(recon.router, prefix="/api", tags=["reconnaissance"])

# Horizon Core Subsystem Routers
try:
    from horizon.apps.api.routers import (
        admin_router,
        agents_router,
        analysis_router,
        approvals_router,
        assessment_planning_router,
        assessments_router,
        assets_router,
        assurance_router,
        attack_paths_router,
        automation_router,
        bug_bounty_router,
        campaigns_router,
        cases_router,
        changes_router,
        copilot_router,
        crawls_router,
        decision_router,
        discoveries_router,
        events_router,
        exposure_router,
        findings_router,
        intelligence_federation_router,
        intelligence_router,
        investigations_router,
        knowledge_router,
        operations_router,
        organizations_router,
        policies_router,
        portfolio_router,
        programs_router,
        projects_router,
        queues_router,
        research_router,
        research_intelligence_router,
        search_router,
        security_research_router,
        submissions_router,
        validation_router,
        verification_router,
        web_surface_router,
        workers_router,
        workflows_router,
    )
    for r in (
        projects_router, assets_router, discoveries_router, crawls_router, web_surface_router,
        analysis_router, findings_router, verification_router, attack_paths_router,
        assessments_router, changes_router, workflows_router, cases_router, approvals_router,
        automation_router, intelligence_federation_router, intelligence_router, knowledge_router,
        investigations_router, copilot_router, operations_router, validation_router,
        decision_router, exposure_router, assessment_planning_router, policies_router,
        programs_router, bug_bounty_router, campaigns_router, portfolio_router, assurance_router, research_router,
        submissions_router, workers_router, queues_router, events_router, organizations_router,
        search_router, security_research_router, research_intelligence_router, agents_router, admin_router,
    ):
        app.include_router(r, prefix="/api/v1")
        app.include_router(r, prefix="/api")
except Exception as _router_err:
    pass

# WebSockets and Observability
app.include_router(ws_router)
app.include_router(health_router)
app.include_router(monitoring_router)

# Mount Primary Authoritative V2 Dashboard UI
from fastapi.responses import FileResponse, RedirectResponse

v2_dashboard_file = Path(__file__).resolve().parent.parent / "dashboard" / "reconx-dashboard-v2.html"
theme_v2_file = Path(__file__).resolve().parent.parent.parent.parent / "ReconX theme" / "reconx-dashboard-v2.html"
dashboard_static = Path(__file__).resolve().parent.parent / "dashboard" / "static"
if dashboard_static.exists():
    app.mount("/static", StaticFiles(directory=str(dashboard_static)), name="dashboard_static")

@app.get("/dashboard", tags=["ui"])
async def serve_v2_dashboard():
    """Serve the canonical ReconX V2 Dashboard."""
    for p in (v2_dashboard_file, theme_v2_file):
        if p.exists():
            return FileResponse(str(p))
    return {"error": "ReconX V2 Dashboard UI not found"}

@app.get("/", tags=["ui"], include_in_schema=False)
async def root_v2_redirect():
    return RedirectResponse(url="/dashboard")

# Optional secondary mount for legacy static assets if needed
frontend_dist = Path(__file__).resolve().parent.parent / "dashboard" / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/dist", StaticFiles(directory=str(frontend_dist), html=True), name="frontend_dist")

