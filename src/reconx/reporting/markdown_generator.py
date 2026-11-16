from datetime import datetime, timezone
from typing import Any


class MarkdownGenerator:
    @staticmethod
    def generate(data: dict[str, Any], output_path: str) -> str:
        if ".." in output_path or "\x00" in output_path:
            raise ValueError("Unsafe output path")

        lines = [
            "# Executive Security Assessment Report",
            f"\nGenerated: {datetime.now(timezone.utc).isoformat()}",
            "\n## Overview\n",
        ]

        if "metrics" in data:
            metrics = data["metrics"]
            lines.append("### Key Metrics\n")
            lines.append(f"- **Total Assets:** {metrics.get('total_assets', 0)}")
            lines.append(f"- **Total Findings:** {metrics.get('total_findings', 0)}")
            lines.append(f"- **Critical Vulnerabilities:** {metrics.get('critical_findings', 0)}")
            lines.append(f"- **High Vulnerabilities:** {metrics.get('high_findings', 0)}")
            lines.append(f"- **Medium Vulnerabilities:** {metrics.get('medium_findings', 0)}")
            lines.append(f"- **Low Vulnerabilities:** {metrics.get('low_findings', 0)}\n")

        if "findings" in data and data["findings"]:
            lines.append("## Findings Summary\n")
            lines.append("| Title | Severity | Asset | Tool | Status |")
            lines.append("| :--- | :--- | :--- | :--- | :--- |")
            for f in data["findings"]:
                title = str(f.get("title", "Unknown")).replace("|", "\\|")
                sev = str(f.get("severity", "Info")).replace("|", "\\|")
                asset = str(f.get("asset", "N/A")).replace("|", "\\|")
                tool = str(f.get("tool", "N/A")).replace("|", "\\|")
                status = str(f.get("status", "Open")).replace("|", "\\|")
                lines.append(f"| {title} | {sev} | {asset} | {tool} | {status} |")
            lines.append("")

        if "assets" in data and data["assets"]:
            lines.append("## Discovered Assets\n")
            lines.append("| Type | Value | First Seen | Last Seen |")
            lines.append("| :--- | :--- | :--- | :--- |")
            for a in data["assets"]:
                atype = str(a.get("type", "unknown")).replace("|", "\\|")
                val = str(a.get("value", "N/A")).replace("|", "\\|")
                fs = str(a.get("first_seen", "N/A")).replace("|", "\\|")
                ls = str(a.get("last_seen", "N/A")).replace("|", "\\|")
                lines.append(f"| {atype} | {val} | {fs} | {ls} |")
            lines.append("")

        content = "\n".join(lines) + "\n"
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

        return output_path
