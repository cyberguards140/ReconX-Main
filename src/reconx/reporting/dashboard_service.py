from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.database.models import Asset, Finding
from reconx.core.intelligence.risk_scoring import RiskScoring
from reconx.reporting.trend_analyzer import TrendAnalyzer


class DashboardService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_metrics(self, project_ids: list[str] | None = None) -> dict[str, Any]:
        if project_ids is not None and len(project_ids) == 0:
            return {
                "total_assets": 0,
                "risk_score": 0,
                "critical_findings": 0,
                "high_findings": 0,
                "medium_findings": 0,
                "low_findings": 0,
                "info_findings": 0,
                "trends": TrendAnalyzer.compare_scans(
                    {"assets": [], "findings": [], "risk_score": 0},
                    {"assets": [], "findings": [], "risk_score": 0},
                ),
            }

        asset_q = select(Asset)
        finding_q = select(Finding)
        if project_ids is not None:
            from reconx.core.database.models import Scan

            asset_q = asset_q.filter(Asset.project_id.in_(project_ids))
            finding_q = finding_q.join(Scan, Finding.scan_id == Scan.id).filter(
                Scan.project_id.in_(project_ids)
            )

        assets_res = await self.db.execute(asset_q)
        assets = assets_res.scalars().all()

        findings_res = await self.db.execute(finding_q)
        findings = findings_res.scalars().all()

        f_dicts = [
            {
                "severity": (
                    f.severity.name
                    if hasattr(f.severity, "name")
                    else str(f.severity or "INFO").upper()
                ),
                "asset_value": getattr(f, "asset_value", "Unknown"),
            }
            for f in findings
        ]
        risk_score = RiskScoring.calculate_project_score(f_dicts)

        critical_count = len([f for f in f_dicts if f["severity"] == "CRITICAL"])
        high_count = len([f for f in f_dicts if f["severity"] == "HIGH"])
        medium_count = len([f for f in f_dicts if f["severity"] == "MEDIUM"])
        low_count = len([f for f in f_dicts if f["severity"] == "LOW"])
        info_count = len([f for f in f_dicts if f["severity"] == "INFO"])

        # Fake trend for demonstration
        trend = TrendAnalyzer.compare_scans(
            {"assets": assets, "findings": findings, "risk_score": risk_score},
            {"assets": [], "findings": [], "risk_score": 0},
        )

        return {
            "total_assets": len(assets),
            "risk_score": risk_score,
            "critical_findings": critical_count,
            "high_findings": high_count,
            "medium_findings": medium_count,
            "low_findings": low_count,
            "info_findings": info_count,
            "trends": trend,
        }
