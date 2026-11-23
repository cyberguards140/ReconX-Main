"""ReconX — Unified Cyber Reconnaissance, Enumeration & Attack Surface Intelligence CLI.

Authoritative CLI entrypoint providing comprehensive configuration-driven technical
reconnaissance capabilities, single-GUI web dashboard orchestration, and artifact intelligence.
"""

from __future__ import annotations

import typer
from rich.console import Console

from reconx.cli.api_intel import app as api_intel_app
from reconx.cli.app_structure import app as app_structure_app
from reconx.cli.archive import app as archive_app
from reconx.cli.asset import app as asset_app
from reconx.cli.assets import app as assets_app
from reconx.cli.capability import app as capability_app
from reconx.cli.cert import app as cert_app
from reconx.cli.cloud import app as cloud_app
from reconx.cli.config import app as config_app
from reconx.cli.content import app as content_app
from reconx.cli.crawl import app as crawl_app
from reconx.cli.dashboard import app as dashboard_app
from reconx.cli.dns import app as dns_app
from reconx.cli.doctor import app as doctor_app
from reconx.cli.domain import app as domain_app
from reconx.cli.email import app as email_app
from reconx.cli.enum import app as enum_app
from reconx.cli.evidence import app as evidence_app
from reconx.cli.fuzz import app as fuzz_app
from reconx.cli.history import app as history_app
from reconx.cli.http_intel import app as http_intel_app
from reconx.cli.intel import app as intel_app
from reconx.cli.js import app as js_app
from reconx.cli.js_discovery import app as js_discovery_app
from reconx.cli.js_endpoints import app as js_endpoints_app
from reconx.cli.network import app as network_app
from reconx.cli.network_config import app as network_config_app
from reconx.cli.parameters import app as parameters_app
from reconx.cli.port import app as port_app
from reconx.cli.permutation import app as permutation_app
from reconx.cli.plugins import app as plugins_app
from reconx.cli.project import app as project_app
from reconx.cli.recon import app as recon_app
from reconx.cli.report import app as report_app
from reconx.cli.reports import app as reports_alias_app
from reconx.cli.scan import app as scan_app
from reconx.cli.service import app as service_app
from reconx.cli.subdomain import app as subdomain_app
from reconx.cli.target import app as target_app
from reconx.cli.tls import app as tls_app
from reconx.cli.topology import app as topology_app
from reconx.cli.version import app as version_app
from reconx.cli.vhost import app as vhost_app
from reconx.cli.web import app as web_app
from reconx.cli.workflow import app as workflow_app

__version__ = "3.0.0"

console = Console()

app = typer.Typer(
    help="ReconX Reconnaissance, Enumeration & Attack Surface Intelligence Platform",
    no_args_is_help=True,
)


def version_callback(value: bool):
    if value:
        console.print(f"[bold cyan]ReconX Platform[/bold cyan] version [bold green]{__version__}[/bold green]")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        None,
        "--version",
        "-v",
        help="Show ReconX platform version and exit.",
        callback=version_callback,
        is_eager=True,
    ),
):
    """ReconX: Pure technical personal reconnaissance, OSINT, network discovery & fuzzing platform."""
    pass


# Register all sub-command applications
app.add_typer(config_app, name="config", help="Manage modular YAML configurations and profiles")
app.add_typer(project_app, name="project", help="Manage multi-tenant reconnaissance workspaces")
app.add_typer(target_app, name="target", help="Manage targets and strict scope boundaries")
app.add_typer(domain_app, name="domain", help="Advanced domain discovery, PSL normalization & intelligence")
app.add_typer(domain_app, name="domains", help="Domain intelligence alias", hidden=True)
app.add_typer(subdomain_app, name="subdomain", help="Advanced multi-source subdomain enumeration & CT discovery")
app.add_typer(subdomain_app, name="subdomains", help="Subdomain enumeration alias", hidden=True)
app.add_typer(permutation_app, name="permutation", help="Subdomain permutation, alteration & candidate generation")
app.add_typer(permutation_app, name="permutations", help="Permutation alias", hidden=True)
app.add_typer(dns_app, name="dns", help="Advanced DNS record intelligence & relationship analysis")
app.add_typer(network_app, name="network", help="IP address, ASN, CIDR prefix & network ownership intelligence")
app.add_typer(network_app, name="ip", help="IP and network intelligence alias", hidden=True)
app.add_typer(network_config_app, name="network-config", help="Network tool configuration, advanced parameter parity & unified workflow controls")
app.add_typer(network_config_app, name="netcfg", help="Network configuration alias", hidden=True)
app.add_typer(cloud_app, name="cloud", help="Cloud assets, hosting providers, CDN platforms & infrastructure discovery")
app.add_typer(cloud_app, name="hosting", help="Cloud and hosting discovery alias", hidden=True)
app.add_typer(email_app, name="email", help="Email infrastructure intelligence, mail routing & security posture")
app.add_typer(email_app, name="mail", help="Email intelligence alias", hidden=True)
app.add_typer(cert_app, name="cert", help="Certificate Transparency, TLS certificate discovery & certificate intelligence")
app.add_typer(cert_app, name="certificate", help="Certificate intelligence alias", hidden=True)
app.add_typer(port_app, name="port", help="Port discovery, TCP/UDP scanning & network service enumeration")
app.add_typer(port_app, name="ports", help="Port discovery alias", hidden=True)
app.add_typer(service_app, name="service", help="Service identification, protocol recognition & network service classification")
app.add_typer(service_app, name="services", help="Service identification alias", hidden=True)
app.add_typer(version_app, name="version", help="Service version, product fingerprinting & banner intelligence")
app.add_typer(version_app, name="versions", help="Service version alias", hidden=True)
app.add_typer(tls_app, name="tls", help="Advanced TLS intelligence, configuration analysis & cryptographic profiling")
app.add_typer(topology_app, name="topology", help="Network relationship mapping, infrastructure topology & asset graph intelligence")
app.add_typer(topology_app, name="topo", help="Topology intelligence alias", hidden=True)
app.add_typer(recon_app, name="recon", help="Domain, DNS, WHOIS, ASN & infrastructure intelligence")
app.add_typer(enum_app, name="enum", help="Network host, port, service & banner enumeration")
app.add_typer(http_intel_app, name="http", help="HTTP intelligence, advanced web response analysis & web technology discovery")
app.add_typer(web_app, name="web", help="Web probing, headers, cookies, redirects & metadata")
app.add_typer(crawl_app, name="crawl", help="Web crawling, URL discovery, forms & parameters")
app.add_typer(js_app, name="js", help="JavaScript bundle inspection, routes & source maps")
app.add_typer(fuzz_app, name="fuzz", help="Content, directory, extension & parameter fuzzing")
app.add_typer(intel_app, name="intel", help="Attack surface graph, asset topology & correlation")
app.add_typer(history_app, name="history", help="Historical snapshots, timeline & differential deltas")
app.add_typer(evidence_app, name="evidence", help="Evidence artifacts and provenance tracking")
app.add_typer(report_app, name="report", help="Multi-format technical reconnaissance dossiers")
app.add_typer(reports_alias_app, name="reports", help="Legacy reports and metric summaries", hidden=True)
app.add_typer(workflow_app, name="workflow", help="Automated reconnaissance workflows and pipelines")
app.add_typer(dashboard_app, name="dashboard", help="Manage and launch authoritative Web Dashboard V2")
app.add_typer(doctor_app, name="doctor", help="Run comprehensive system health diagnostics")
app.add_typer(scan_app, name="scan", help="Scan execution and job lifecycle management")
app.add_typer(capability_app, name="capability", help="Tool capability registry and adapters")
app.add_typer(capability_app, name="tool", help="Universal tool execution, registry, and health")
app.add_typer(capability_app, name="tools", help="Universal tool execution alias", hidden=True)
app.add_typer(parameters_app, name="parameter", help="Universal tool parameter registry and argument construction")
app.add_typer(parameters_app, name="parameters", help="Universal tool parameter registry alias", hidden=True)
app.add_typer(plugins_app, name="plugins", help="Extensible scanner plugin subsystem")
app.add_typer(assets_app, name="assets", help="Asset exploration and findings queries")
app.add_typer(archive_app, name="archive", help="Historical URL discovery, web archive intelligence & temporal reconstruction")
app.add_typer(archive_app, name="historical", help="Archive intelligence alias", hidden=True)
app.add_typer(content_app, name="content", help="Web content and directory discovery, resource enumeration & web structure intelligence")
app.add_typer(content_app, name="dir", help="Content and directory discovery alias", hidden=True)
app.add_typer(vhost_app, name="vhost", help="Virtual host discovery, Host-header intelligence & web hosting relationship mapping")
app.add_typer(vhost_app, name="virtualhost", help="Virtual host intelligence alias", hidden=True)
app.add_typer(app_structure_app, name="app", help="Web application structure mapping, architecture discovery & resource relationship intelligence")
app.add_typer(app_structure_app, name="application", help="Web application structure mapping alias", hidden=True)
app.add_typer(asset_app, name="asset", help="Web asset discovery, resource classification & static asset intelligence")
app.add_typer(asset_app, name="webasset", help="Web asset intelligence alias", hidden=True)
app.add_typer(asset_app, name="static", help="Web asset intelligence alias", hidden=True)
app.add_typer(app_structure_app, name="structure", help="Application structure intelligence alias", hidden=True)
app.add_typer(js_discovery_app, name="js-discovery", help="JavaScript asset discovery, deep script inventory, inline script auditing & manifest intelligence")
app.add_typer(js_discovery_app, name="js-inventory", help="JavaScript asset discovery alias", hidden=True)
app.add_typer(js_discovery_app, name="script", help="JavaScript asset discovery alias", hidden=True)
app.add_typer(js_endpoints_app, name="js-endpoints", help="JavaScript endpoint & reference extraction intelligence (Stage 33)")
app.add_typer(js_endpoints_app, name="endpoints", help="JavaScript endpoint extraction alias", hidden=True)
app.add_typer(js_endpoints_app, name="js-extract", help="JavaScript endpoint extraction alias", hidden=True)
app.add_typer(api_intel_app, name="api-intel", help="API Endpoint Intelligence, discovery, canonical normalization, method inference & service grouping (Stage 34)")
app.add_typer(api_intel_app, name="api-endpoints", help="API Endpoint Intelligence alias", hidden=True)
app.add_typer(api_intel_app, name="api-discovery", help="API Endpoint Intelligence alias", hidden=True)


@app.command("api")
def run_api(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host address for API"),
    port: int = typer.Option(8000, "--port", "-p", help="Port for API"),
    reload: bool = typer.Option(False, "--reload", "-r", help="Enable reload"),
):
    """Launch the ReconX REST API and authoritative Web Dashboard backend server."""
    import uvicorn
    from reconx.api.main import app as fastapi_app

    console.print(f"[bold green]Starting ReconX API & Web Dashboard at http://{host}:{port}[/bold green]")
    uvicorn.run(fastapi_app, host=host, port=port, reload=reload)


if __name__ == "__main__":
    app()
