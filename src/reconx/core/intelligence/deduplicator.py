from typing import Any


class Deduplicator:
    @staticmethod
    def deduplicate_assets(assets: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen = set()
        deduped = []
        for asset in assets:
            key = f"{asset.get('asset_type')}:{asset.get('value')}"
            try:
                from reconx.core.deduplication.normalizers import UniversalNormalizerEngine
                from reconx.core.deduplication.models import DedupEntityType, RawObservationRecord
                atype_raw = str(asset.get("asset_type") or "hostname").strip().lower()
                et_map = {"domain": DedupEntityType.HOSTNAME, "ip": DedupEntityType.IPV4, "endpoint": DedupEntityType.API_ENDPOINT}
                et = et_map.get(atype_raw) or DedupEntityType(atype_raw)
                nrm = UniversalNormalizerEngine.normalize(
                    RawObservationRecord(
                        raw_obs_id="tmp",
                        entity_type=et,
                        raw_value=str(asset.get("value") or ""),
                        raw_payload=asset,
                    )
                )
                if nrm.norm_status.value in ("valid", "ambiguous"):
                    key = nrm.canonical_key
            except Exception:
                pass
            if key not in seen:
                seen.add(key)
                deduped.append(asset)
        return deduped

    @staticmethod
    def deduplicate_with_provenance(
        assets: list[dict[str, Any]],
        *,
        workspace_id: str = "default",
        service: Any = None,
    ) -> list[dict[str, Any]]:
        """Non-destructive deduplication preserving raw observations via Stage 43 DeduplicationService."""
        from reconx.core.deduplication.service import dedup_service as _default_svc

        svc = service or _default_svc
        out: list[dict[str, Any]] = []
        for a in assets:
            res = svc.ingest_observation(
                {
                    "workspace_id": workspace_id,
                    "source_stage": str(a.get("source_stage") or "stage7"),
                    "source_tool": str(a.get("source") or "stage7_dedup"),
                    "source_record_id": a.get("source_record_id"),
                    "entity_type": str(a.get("asset_type") or "hostname").lower(),
                    "raw_value": str(a.get("value") or ""),
                    "attributes": a.get("attributes") or {},
                    "evidence_ref": a.get("evidence_ref"),
                }
            )
            out.append(res)
        return out

    @staticmethod
    def deduplicate_findings(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen = set()
        deduped = []
        for finding in findings:
            key = (
                f"{finding.get('title')}:{finding.get('severity')}:{finding.get('asset_value', '')}"
            )
            if key not in seen:
                seen.add(key)
                deduped.append(finding)
        return deduped
