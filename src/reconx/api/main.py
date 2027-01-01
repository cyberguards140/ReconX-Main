import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from reconx.api.routes import (
    admin,
    api_intel,
    api_parameters,
    api_schema,
    app_communication,
    app_structure,
    archive,
    assets,
    auth,
    backups,
    certificates,
    cloud,
    content,
    correlation,
    crawl,
    dedup,
    dns,
    domains,
    email,
    evolution,
    executions,
    external_intel,
    graph_explorer,
    http_intel,
    infra_intel,
    intelligence,
    js,
    js_discovery,
    js_endpoints,
    network,
    network_config,
    parameters,
    permutations,
    plugins,
    ports,
    recon,
    repo_intel,
    reports,
    services,
    subdomains,
    tech_intel,
    tech_lifecycle,
    tls,
    topology,
    tools,
    tool_health,
    unified_workflow,
    users,
    versions,
    vhost,
    visual_intel,
    web_assets,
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
    import logging
    from reconx.core.database.session import inspect_database_schema_status

    run_startup_checks()
    schema_info = inspect_database_schema_status()
    _log = logging.getLogger("reconx.api.startup")
    if schema_info.get("status") == "uninitialized":
        _log.error(
            "Database schema is uninitialized (missing tables: %s). "
            "Existing data is preserved; initialize with: %s (or ./install.sh --setup).",
            ", ".join(schema_info.get("missing_tables") or []),
            schema_info.get("remediation"),
        )
    elif schema_info.get("status") == "outdated":
        _log.warning(
            "Database schema revision %s is behind head %s. Back up DB and run: %s.",
            schema_info.get("current_revision"),
            schema_info.get("expected_head"),
            schema_info.get("remediation"),
        )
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

from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError as SAOperationalError


@app.exception_handler(SAOperationalError)
async def _handle_uninitialized_db(_, exc: SAOperationalError):
    msg = str(exc).lower()
    if "no such table" in msg:
        from reconx.core.paths import ALEMBIC_INI_PATH

        rem = (
            f"alembic -c {ALEMBIC_INI_PATH} upgrade head"
            if ALEMBIC_INI_PATH.exists()
            else "alembic upgrade head"
        )
        return JSONResponse(
            status_code=503,
            content={
                "detail": (
                    f"Database schema is not initialized ({str(exc).splitlines()[0]}). "
                    f"Run: {rem} (or ./install.sh --setup)."
                ),
                "remediation": rem,
            },
        )
    return JSONResponse(status_code=500, content={"detail": "Database operational error"})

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
app.include_router(executions.router, prefix="/api/v1", tags=["executions"])
app.include_router(parameters.router, prefix="/api/v1", tags=["parameters"])
app.include_router(assets.router, prefix="/api/v1", tags=["assets"])
app.include_router(reports.router, prefix="/api/v1", tags=["reports"])
app.include_router(backups.router, prefix="/api/v1", tags=["backups"])
app.include_router(plugins.router, prefix="/api/v1", tags=["plugins"])
app.include_router(workflows.router, prefix="/api/v1", tags=["workflows"])
app.include_router(intelligence.router, prefix="/api/v1", tags=["intelligence"])
app.include_router(intelligence.router, prefix="/api", tags=["intelligence"])
app.include_router(domains.router, prefix="/api/v1/domains", tags=["domains"])
app.include_router(domains.router, prefix="/api/domains", tags=["domains"])
app.include_router(subdomains.router, prefix="/api/v1/subdomains", tags=["subdomains"])
app.include_router(subdomains.router, prefix="/api/subdomains", tags=["subdomains"])
app.include_router(permutations.router, prefix="/api/v1/permutations", tags=["permutations"])
app.include_router(permutations.router, prefix="/api/permutations", tags=["permutations"])
app.include_router(dns.router, prefix="/api/v1/dns", tags=["dns"])
app.include_router(dns.router, prefix="/api/dns", tags=["dns"])
app.include_router(network.router, prefix="/api/v1/network", tags=["network"])
app.include_router(network.router, prefix="/api/network", tags=["network"])
app.include_router(cloud.router, prefix="/api/v1/cloud", tags=["cloud"])
app.include_router(cloud.router, prefix="/api/cloud", tags=["cloud"])
app.include_router(email.router, prefix="/api/v1/email", tags=["email"])
app.include_router(email.router, prefix="/api/email", tags=["email"])
app.include_router(certificates.router, prefix="/api/v1/certificates", tags=["certificates"])
app.include_router(certificates.router, prefix="/api/certificates", tags=["certificates"])
app.include_router(certificates.router, prefix="/api/v1/cert", tags=["certificates"])
app.include_router(certificates.router, prefix="/api/cert", tags=["certificates"])
app.include_router(ports.router, prefix="/api/v1/ports", tags=["ports"])
app.include_router(ports.router, prefix="/api/ports", tags=["ports"])
app.include_router(ports.router, prefix="/api/v1/port", tags=["ports"])
app.include_router(ports.router, prefix="/api/port", tags=["ports"])
app.include_router(services.router, prefix="/api/v1/services", tags=["services"])
app.include_router(services.router, prefix="/api/services", tags=["services"])
app.include_router(services.router, prefix="/api/v1/service", tags=["services"])
app.include_router(services.router, prefix="/api/service", tags=["services"])
app.include_router(versions.router, prefix="/api/v1/versions", tags=["versions"])
app.include_router(versions.router, prefix="/api/versions", tags=["versions"])
app.include_router(versions.router, prefix="/api/v1/version", tags=["versions"])
app.include_router(versions.router, prefix="/api/version", tags=["versions"])
app.include_router(tls.router, prefix="/api/v1/tls", tags=["tls"])
app.include_router(tls.router, prefix="/api/tls", tags=["tls"])
app.include_router(topology.router, prefix="/api/v1/topology", tags=["topology"])
app.include_router(topology.router, prefix="/api/topology", tags=["topology"])
app.include_router(network_config.router, prefix="/api/v1/network-config", tags=["network-config"])
app.include_router(network_config.router, prefix="/api/network-config", tags=["network-config"])
app.include_router(network_config.router, prefix="/api/v1/netcfg", tags=["network-config"])
app.include_router(network_config.router, prefix="/api/netcfg", tags=["network-config"])
app.include_router(http_intel.router, prefix="/api/v1/http", tags=["http-intelligence"])
app.include_router(http_intel.router, prefix="/api/http", tags=["http-intelligence"])
app.include_router(crawl.router, prefix="/api/v1/crawl", tags=["crawling"])
app.include_router(crawl.router, prefix="/api/crawl", tags=["crawling"])
app.include_router(js.router, prefix="/api/v1/js", tags=["javascript"])
app.include_router(js.router, prefix="/api/js", tags=["javascript"])
app.include_router(archive.router, prefix="/api/v1/archive", tags=["archive"])
app.include_router(archive.router, prefix="/api/archive", tags=["archive"])
app.include_router(archive.router, prefix="/api/v1/historical", tags=["archive"])
app.include_router(content.router, prefix="/api/v1/content", tags=["content"])
app.include_router(content.router, prefix="/api/content", tags=["content"])
app.include_router(content.router, prefix="/api/v1/dir", tags=["content"])
app.include_router(vhost.router, prefix="/api/v1/vhost", tags=["vhost"])
app.include_router(vhost.router, prefix="/api/vhost", tags=["vhost"])
app.include_router(vhost.router, prefix="/api/v1/virtualhost", tags=["vhost"])
app.include_router(app_structure.router, prefix="/api/v1/app", tags=["application-structure"])
app.include_router(app_structure.router, prefix="/api/app", tags=["application-structure"])
app.include_router(app_structure.router, prefix="/api/v1/structure", tags=["application-structure"])
app.include_router(web_assets.router, prefix="/api/v1/web-assets", tags=["web-assets"])
app.include_router(web_assets.router, prefix="/api/web-assets", tags=["web-assets"])
app.include_router(web_assets.router, prefix="/api/v1/static-assets", tags=["web-assets"])
app.include_router(js_discovery.router, prefix="/api/v1/js-discovery", tags=["javascript-discovery"])
app.include_router(js_discovery.router, prefix="/api/js-discovery", tags=["javascript-discovery"])
app.include_router(js_endpoints.router, prefix="/api/v1/js-endpoints", tags=["javascript-endpoints"])
app.include_router(js_endpoints.router, prefix="/api/js-endpoints", tags=["javascript-endpoints"])
app.include_router(api_intel.router, prefix="/api/v1/api-intel", tags=["api-intelligence"])
app.include_router(api_intel.router, prefix="/api/api-intel", tags=["api-intelligence"])
app.include_router(api_intel.router, prefix="/api/v1/api-endpoints", tags=["api-intelligence"])
app.include_router(api_intel.router, prefix="/api/api-endpoints", tags=["api-intelligence"])
app.include_router(api_schema.router, prefix="/api/v1/api-schema", tags=["api-schema"])
app.include_router(api_schema.router, prefix="/api/api-schema", tags=["api-schema"])
app.include_router(api_parameters.router, prefix="/api/v1/api-parameters", tags=["api-parameters"])
app.include_router(api_parameters.router, prefix="/api/api-parameters", tags=["api-parameters"])
app.include_router(app_communication.router, prefix="/api/v1/app-communication", tags=["app-communication"])
app.include_router(app_communication.router, prefix="/api/app-communication", tags=["app-communication"])
app.include_router(tech_intel.router, prefix="/api/v1/tech-intel", tags=["tech-intel"])
app.include_router(tech_intel.router, prefix="/api/tech-intel", tags=["tech-intel"])
app.include_router(infra_intel.router, prefix="/api/v1/infra-intel", tags=["infra-intel"])
app.include_router(infra_intel.router, prefix="/api/infra-intel", tags=["infra-intel"])
app.include_router(external_intel.router, prefix="/api/v1/external-intel", tags=["external-intel"])
app.include_router(external_intel.router, prefix="/api/external-intel", tags=["external-intel"])
app.include_router(tech_lifecycle.router, prefix="/api/v1/tech-lifecycle", tags=["tech-lifecycle"])
app.include_router(tech_lifecycle.router, prefix="/api/tech-lifecycle", tags=["tech-lifecycle"])
app.include_router(tool_health.router, prefix="/api/v1/tool-health", tags=["tool-health"])
app.include_router(tool_health.router, prefix="/api/tool-health", tags=["tool-health"])
app.include_router(dedup.router, prefix="/api/v1/dedup", tags=["deduplication"])
app.include_router(dedup.router, prefix="/api/dedup", tags=["deduplication"])
app.include_router(correlation.router, prefix="/api/v1/correlation", tags=["correlation"])
app.include_router(correlation.router, prefix="/api/correlation", tags=["correlation"])
app.include_router(evolution.router, prefix="/api/v1/evolution", tags=["evolution"])
app.include_router(evolution.router, prefix="/api/evolution", tags=["evolution"])
app.include_router(graph_explorer.router, prefix="/api/v1/graph-explorer", tags=["graph-explorer"])
app.include_router(graph_explorer.router, prefix="/api/graph-explorer", tags=["graph-explorer"])
app.include_router(repo_intel.router, prefix="/api/v1/repo-intel", tags=["repo-intel"])
app.include_router(repo_intel.router, prefix="/api/repo-intel", tags=["repo-intel"])
app.include_router(visual_intel.router, prefix="/api/v1/visual-intel", tags=["visual-intel"])
app.include_router(visual_intel.router, prefix="/api/visual-intel", tags=["visual-intel"])
app.include_router(unified_workflow.router, prefix="/api/v1/stage49", tags=["stage49-unified-workflow"])
app.include_router(unified_workflow.router, prefix="/api/stage49", tags=["stage49-unified-workflow"])
app.include_router(unified_workflow.router, prefix="/api/v1/unified-workflow", tags=["stage49-unified-workflow"])
app.include_router(unified_workflow.router, prefix="/api/unified-workflow", tags=["stage49-unified-workflow"])
app.include_router(recon.router, prefix="/api/v1", tags=["reconnaissance"])
app.include_router(recon.router, prefix="/api", tags=["reconnaissance"])

# Removed silent try/except around nonexistent legacy `horizon.apps.api.routers` (EXT-006):
# all active ReconX routers are explicitly imported and registered above, including `backups`.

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
    from fastapi.responses import JSONResponse
    for p in (v2_dashboard_file, theme_v2_file):
        if p.exists():
            return FileResponse(str(p))
    return JSONResponse(
        status_code=503,
        content={"error": "ReconX V2 Dashboard UI not found"},
    )

@app.get("/", tags=["ui"], include_in_schema=False)
async def root_v2_redirect():
    return RedirectResponse(url="/dashboard")

# Optional secondary mount for legacy static assets if needed
frontend_dist = Path(__file__).resolve().parent.parent / "dashboard" / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/dist", StaticFiles(directory=str(frontend_dist), html=True), name="frontend_dist")

