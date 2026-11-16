import httpx

from reconx.core.plugin_interface import PluginInterface


class ToolAdapter(PluginInterface):
    async def execute(self, config: dict, context: dict) -> dict:
        target = context.get("target", "localhost")
        findings = []
        urls = []
        technologies = []

        # If network_discovery found ports 80/443, we'll try those. Otherwise default to 80/443.
        ports = [80, 443]
        if "network_discovery" in context and context["network_discovery"]:
            discovered = context["network_discovery"].get("open_ports", [])
            ports = [p for p in discovered if p in (80, 443, 8080, 8443)] or ports

        async with httpx.AsyncClient(verify=True, follow_redirects=False, timeout=3.0) as client:
            for port in ports:
                scheme = "https" if port in (443, 8443) else "http"
                url = f"{scheme}://{target}:{port}"
                if port == 80 and scheme == "http":
                    url = f"http://{target}"
                elif port == 443 and scheme == "https":
                    url = f"https://{target}"

                try:
                    response = await client.get(url, headers={"User-Agent": "ReconX-WebRecon"})
                    urls.append(url)
                    server = response.headers.get("server", "Unknown")
                    if server != "Unknown":
                        technologies.append(server)

                    findings.append(
                        {
                            "type": "web_service",
                            "url": url,
                            "status": response.status_code,
                            "server": server,
                        }
                    )
                except Exception as e:
                    findings.append({"type": "web_error", "url": url, "error": str(e)})

        return {
            "plugin": "web_recon",
            "urls": urls,
            "technologies": list(set(technologies)),
            "findings": findings,
        }
