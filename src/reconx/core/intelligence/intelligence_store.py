from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.database.models import (
    Asset,
    AssetHistory,
    AssetRelationship,
    Finding,
    SeverityEnum,
)
from reconx.core.intelligence.asset_correlator import AssetCorrelator
from reconx.core.intelligence.deduplicator import Deduplicator
from reconx.core.intelligence.relationship_engine import RelationshipEngine
from reconx.core.intelligence.schemas import AssetSchema


class IntelligenceStore:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def ingest_plugin_result(self, project_id: str, results: dict[str, Any]):
        # Pipeline: Normalizer -> Deduplicator -> Relationship -> Intelligence Store
        raw_assets = results.get("assets", [])
        raw_findings = results.get("findings", [])

        normalized_assets = []
        for a in raw_assets:
            try:
                asset = AssetSchema(
                    asset_type=a.get("type", a.get("asset_type", "DOMAIN")).upper(),
                    value=a.get("value", ""),
                    source=a.get("source", "unknown"),
                    project_id=project_id,
                )
                normalized_assets.append(asset.model_dump())
            except ValidationError:
                continue

        deduped_assets = Deduplicator.deduplicate_assets(normalized_assets)

        asset_id_map = {}
        for a in deduped_assets:
            query = select(Asset).filter(
                Asset.project_id == project_id,
                Asset.value == a["value"],
                Asset.asset_type == a["asset_type"],
            )
            res = await self.db.execute(query)
            existing = res.scalars().first()
            if not existing:
                new_asset = Asset(
                    project_id=project_id,
                    asset_type=a["asset_type"],
                    value=a["value"],
                    source=a["source"],
                )
                self.db.add(new_asset)
                await self.db.flush()
                self.db.add(AssetHistory(asset_id=new_asset.id, event="Discovered"))
                asset_id_map[a["value"]] = new_asset.id
            else:
                asset_id_map[a["value"]] = existing.id
                self.db.add(
                    AssetHistory(asset_id=existing.id, event=f"Seen again via {a['source']}")
                )

        # Relationships
        rels = RelationshipEngine.infer_parent_child(deduped_assets)
        for r in rels:
            p_id = asset_id_map.get(r["parent_value"])
            c_id = asset_id_map.get(r["child_value"])
            if p_id and c_id and p_id != c_id:
                res = await self.db.execute(
                    select(AssetRelationship).filter(
                        AssetRelationship.parent_asset_id == p_id,
                        AssetRelationship.child_asset_id == c_id,
                    )
                )
                if not res.scalars().first():
                    self.db.add(
                        AssetRelationship(
                            parent_asset_id=p_id,
                            child_asset_id=c_id,
                            relationship_type=r["relationship_type"],
                        )
                    )

        # Findings
        deduped_findings = Deduplicator.deduplicate_findings(raw_findings)
        correlated = AssetCorrelator.correlate_findings(deduped_findings)

        scan_id = results.get("scan_id")
        for f in correlated:
            target_scan_id = f.get("scan_id") or scan_id
            if target_scan_id:
                sev_str = str(f.get("severity", "info")).lower()
                try:
                    sev_enum = SeverityEnum(sev_str)
                except ValueError:
                    sev_enum = SeverityEnum.info
                self.db.add(
                    Finding(
                        scan_id=target_scan_id,
                        title=str(f.get("title", "Discovered Finding"))[:255],
                        description=str(f.get("description", "")),
                        severity=sev_enum,
                        evidence=str(f.get("evidence", "")) if f.get("evidence") else None,
                    )
                )

        await self.db.commit()

    async def get_assets(self, project_ids: list[str] | None = None) -> list[dict[str, Any]]:
        if project_ids is not None and len(project_ids) == 0:
            return []
        query = select(Asset)
        if project_ids is not None:
            query = query.filter(Asset.project_id.in_(project_ids))
        result = await self.db.execute(query)
        return [
            {"id": a.id, "type": a.asset_type, "value": a.value, "source": a.source}
            for a in result.scalars().all()
        ]

    async def get_asset_graph(self, project_ids: list[str] | None = None) -> dict[str, Any]:
        if project_ids is not None and len(project_ids) == 0:
            return {"nodes": [], "edges": []}
        query = select(Asset)
        if project_ids is not None:
            query = query.filter(Asset.project_id.in_(project_ids))
        assets_res = await self.db.execute(query)
        assets = {a.id: a for a in assets_res.scalars().all()}
        asset_ids = set(assets.keys())

        if asset_ids:
            rels_res = await self.db.execute(
                select(AssetRelationship).filter(
                    AssetRelationship.parent_asset_id.in_(asset_ids),
                    AssetRelationship.child_asset_id.in_(asset_ids),
                )
            )
            rels = list(rels_res.scalars().all())
        else:
            rels = []

        graph = {
            "nodes": [
                {"id": a.id, "value": a.value, "type": a.asset_type} for a in assets.values()
            ],
            "edges": [
                {
                    "source": r.parent_asset_id,
                    "target": r.child_asset_id,
                    "type": r.relationship_type,
                }
                for r in rels
            ],
        }
        return graph
