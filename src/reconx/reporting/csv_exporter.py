import csv
from typing import Any

from reconx.core.unified_workflow.security import sanitize_csv_cell


class CSVExporter:
    @staticmethod
    def export_assets(assets: list[dict[str, Any]], output_path: str) -> str:
        if ".." in output_path or "\x00" in output_path:
            raise ValueError("Unsafe output path")

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Type", "Value", "Source"])
            for a in assets:
                writer.writerow([
                    sanitize_csv_cell(a.get("id")),
                    sanitize_csv_cell(a.get("type")),
                    sanitize_csv_cell(a.get("value")),
                    sanitize_csv_cell(a.get("source")),
                ])
        return output_path
