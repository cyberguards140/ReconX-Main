import os

from sqlalchemy.ext.asyncio import AsyncSession

from reconx.reporting.csv_exporter import CSVExporter
from reconx.reporting.html_generator import HTMLGenerator
from reconx.reporting.json_exporter import JSONExporter
from reconx.reporting.markdown_generator import MarkdownGenerator
from reconx.reporting.pdf_generator import PDFGenerator
from reconx.reporting.report_builder import ReportBuilder


class ReportEngine:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.builder = ReportBuilder(db)

    async def export_report(
        self, format_type: str, output_dir: str = "reports", project_ids: list[str] | None = None
    ) -> str:
        if ".." in output_dir or "\x00" in output_dir:
            raise ValueError(f"Unsafe output directory path: {output_dir}")
        if not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        data = await self.builder.build_executive_data(project_ids=project_ids)

        if format_type.lower() == "pdf":
            out = os.path.join(output_dir, "report.pdf")
            return PDFGenerator.generate(data, out)
        elif format_type.lower() == "html":
            out = os.path.join(output_dir, "report.html")
            html_gen = HTMLGenerator()
            return html_gen.generate("executive", data, out)
        elif format_type.lower() == "csv":
            out = os.path.join(output_dir, "assets.csv")
            return CSVExporter.export_assets(data.get("assets", []), out)
        elif format_type.lower() == "json":
            out = os.path.join(output_dir, "report.json")
            return JSONExporter.export(data, out)
        elif format_type.lower() in ("markdown", "md"):
            out = os.path.join(output_dir, "report.md")
            return MarkdownGenerator.generate(data, out)
        else:
            raise ValueError(f"Unsupported format: {format_type}")
