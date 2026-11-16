from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.intelligence.intelligence_store import IntelligenceStore
from reconx.reporting.dashboard_service import DashboardService
from reconx.reporting.executive_summary import ExecutiveSummaryGenerator


class ReportBuilder:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.store = IntelligenceStore(db)
        self.dashboard = DashboardService(db)

    async def build_executive_data(self, project_ids: list[str] | None = None) -> dict[str, Any]:
        from sqlalchemy import select
        from reconx.core.database.models import Finding, Job, Project, Scan

        assets = await self.store.get_assets(project_ids=project_ids)
        metrics = await self.dashboard.get_metrics(project_ids=project_ids)

        # Query real findings associated with the project(s)
        finding_query = select(Finding).join(Scan, Finding.scan_id == Scan.id)
        if project_ids:
            finding_query = finding_query.filter(Scan.project_id.in_(project_ids))

        findings_records = (await self.db.scalars(finding_query)).all()
        findings_list = [
            {
                "id": f.id,
                "title": f.title,
                "severity": (f.severity.value if hasattr(f.severity, "value") else str(f.severity)).upper(),
                "description": f.description,
                "evidence": f.evidence or "",
                "scan_id": f.scan_id,
            }
            for f in findings_records
        ]

        exec_summary = ExecutiveSummaryGenerator.generate(
            assets, findings_list, metrics.get("risk_score", 0)
        )

        project_name = "Default Project"
        if project_ids and len(project_ids) == 1:
            proj = await self.db.scalar(select(Project).where(Project.id == project_ids[0]))
            if proj:
                project_name = proj.name

        # Query jobs to extract tool execution transparency disclosures
        job_query = select(Job).join(Scan, Job.scan_id == Scan.id)
        if project_ids:
            job_query = job_query.filter(Scan.project_id.in_(project_ids))

        job_results = (await self.db.scalars(job_query)).all()
        tool_disclosures = []
        for j in job_results:
            mode = j.execution_mode or "native"
            cap = j.capability_level or "full"
            if mode != "native" or cap != "full":
                reason = f": {j.fallback_reason}" if j.fallback_reason else ""
                tool_disclosures.append(
                    f"Tool '{j.tool_id}' ran in {mode.upper()} mode ({cap.upper()} capability){reason}."
                )

        if tool_disclosures:
            exec_summary["tool_disclosures"] = tool_disclosures
            exec_summary["Tool Execution Disclosures"] = tool_disclosures

        return {
            "project": project_name,
            "executive_summary": exec_summary,
            "assets": assets,
            "findings": findings_list,
            "findings_count": len(findings_list),
            "tool_disclosures": tool_disclosures,
        }
