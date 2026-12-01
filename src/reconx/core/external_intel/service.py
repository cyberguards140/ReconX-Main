"""
ReconX Stage 40 — End-to-End External Intelligence Service & Orchestrator (`ExternalIntelService`).

Coordinates provider discovery/registry, AES-256-GCM secret management, scope/privacy-enforced
query planning, bounded asynchronous execution, cache & quota control, cross-stage correlation,
Stage 22 graph projection, history tracking, persistence, and secret-free exports.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import uuid

from reconx.core.external_intel.cache import ExternalIntelCache
from reconx.core.external_intel.catalogue import STAGE40_PROFILES, resolve_stage40_config
from reconx.core.external_intel.correlator import ExternalIntelCorrelator
from reconx.core.external_intel.executor import ExternalExecutionEngine, HttpFetcherCallable
from reconx.core.external_intel.exporter import ExternalIntelExporter
from reconx.core.external_intel.history import ExternalHistoryTracker
from reconx.core.external_intel.models import (
    AuthScheme,
    CacheEntry,
    CredentialRef,
    ExternalDiffReport,
    ExternalIntelConfig,
    ExternalIntelSession,
    PrivacyDisclosureRecord,
    ProviderHealthState,
    ProviderProfile,
    QueryPlan,
    QueryType,
    QuotaStatus,
)
from reconx.core.external_intel.persistence import ExternalIntelRepository
from reconx.core.external_intel.planner import UnifiedQueryPlanner
from reconx.core.external_intel.providers.registry import ExternalProviderRegistry, external_provider_registry
from reconx.core.external_intel.quota import QuotaRateLimitManager
from reconx.core.external_intel.secrets_vault import LocalSecretVault, SecretVaultKeyError
from reconx.core.external_intel.security import redact_secrets_from_text, validate_safe_export_path


class ExternalIntelService:
    """High-level coordinator uniting all Stage 40 components cleanly."""

    def __init__(
        self,
        *,
        registry: Optional[ExternalProviderRegistry] = None,
        vault: Optional[LocalSecretVault] = None,
        cache: Optional[ExternalIntelCache] = None,
        quota_mgr: Optional[QuotaRateLimitManager] = None,
        repository: Optional[ExternalIntelRepository] = None,
    ) -> None:
        self.registry = registry or external_provider_registry
        self.vault = vault or LocalSecretVault()
        self.cache = cache or ExternalIntelCache()
        self.quota_mgr = quota_mgr or QuotaRateLimitManager()
        self.repository = repository or ExternalIntelRepository()

        self.planner = UnifiedQueryPlanner(self.registry, self.vault, self.cache, self.quota_mgr)
        self.executor = ExternalExecutionEngine(self.registry, self.vault, self.cache, self.quota_mgr)
        self.correlator = ExternalIntelCorrelator()
        self.history = ExternalHistoryTracker()

        self._sessions: Dict[str, ExternalIntelSession] = {}
        self._cancel_flags: Dict[str, bool] = {}
        self._hydrated = False

    def _hydrate_once(self) -> None:
        if self._hydrated:
            return
        self._hydrated = True
        try:
            self.repository.sync_provider_profiles(self.registry.list_profiles())
            saved_states = self.repository.load_provider_states()
            for pid, st in saved_states.items():
                prof = self.registry.get_profile(pid)
                if prof:
                    prof.enabled = bool(st["enabled"])
                    prof.api_version = st["api_version"] or prof.api_version
                    try:
                        prof.health_status = ProviderHealthState(st["health_status"])
                    except Exception:
                        pass
                    prof.last_success_at = st["last_success_at"]
                    prof.last_failure_at = st["last_failure_at"]
                    prof.last_error = st["last_error"]
                    cfg_d = st.get("config") or {}
                    if cfg_d.get("default_cache_ttl_seconds"):
                        prof.default_cache_ttl_seconds = int(cfg_d["default_cache_ttl_seconds"])
                    if cfg_d.get("config_overrides"):
                        prof.config_overrides.update(cfg_d["config_overrides"])

            for cred_ref, envelope in self.repository.load_credential_envelopes():
                self.vault.load_stored_envelope(cred_ref, envelope)

            for q in self.repository.load_quota_statuses():
                self.quota_mgr._quotas[q.provider_id] = q

            for ce in self.repository.load_cache_entries():
                self.cache.load_entry(ce)
        except Exception:
            # Allow offline / ephemeral unit usage cleanly without failing module import
            pass

    # ── Provider Directory & Configuration ────────────────────────────────────
    def list_providers(
        self,
        *,
        category: Optional[str] = None,
        query_type: Optional[str] = None,
        enabled_only: bool = False,
        operational_only: bool = False,
    ) -> List[ProviderProfile]:
        self._hydrate_once()
        return self.registry.list_profiles(
            category=category,
            query_type=query_type,
            enabled_only=enabled_only,
            operational_only=operational_only,
        )

    def get_provider(self, provider_id: str) -> Optional[ProviderProfile]:
        self._hydrate_once()
        return self.registry.get_profile(provider_id)

    def toggle_provider(self, provider_id: str, enabled: bool) -> ProviderProfile:
        self._hydrate_once()
        prof = self.registry.set_enabled(provider_id, enabled)
        if not prof:
            raise ValueError(f"Unknown external provider '{provider_id}'.")
        try:
            self.repository.sync_provider_profiles([prof])
        except Exception:
            pass
        return prof

    def configure_provider(self, provider_id: str, overrides: Dict[str, Any]) -> ProviderProfile:
        self._hydrate_once()
        prof = self.registry.configure_provider(provider_id, overrides)
        try:
            self.repository.sync_provider_profiles([prof])
        except Exception:
            pass
        return prof

    def export_provider_configs_without_secrets(self) -> List[Dict[str, Any]]:
        self._hydrate_once()
        return self.registry.export_config_without_secrets()

    # ── Credential Vault Management ───────────────────────────────────────────
    def set_credential(
        self,
        provider_id: str,
        fields: Dict[str, str],
        *,
        auth_scheme: Optional[AuthScheme] = None,
        label: str = "default",
    ) -> CredentialRef:
        self._hydrate_once()
        prof = self.registry.get_profile(provider_id)
        if not prof:
            raise ValueError(f"Cannot set credentials for unknown provider '{provider_id}'.")
        scheme = auth_scheme or prof.auth_scheme or AuthScheme.HEADER_KEY
        cred_ref, envelope = self.vault.set_credential(provider_id, fields, auth_scheme=scheme, label=label)
        self.repository.save_credential_ref(cred_ref, envelope, prof)
        return cred_ref

    def get_credential_status(self, provider_id: str) -> Optional[CredentialRef]:
        self._hydrate_once()
        return self.vault.get_masked_status(provider_id)

    def list_credential_statuses(self) -> List[Dict[str, Any]]:
        self._hydrate_once()
        statuses: List[Dict[str, Any]] = []
        for prof in self.registry.list_profiles():
            ref = self.vault.get_masked_status(prof.provider_id)
            statuses.append(
                {
                    "provider_id": prof.provider_id,
                    "display_name": prof.display_name,
                    "requires_credentials": prof.requires_credentials,
                    "configured": ref is not None and bool(ref.is_active),
                    "source_kind": ref.source_kind if ref else None,
                    "masked_preview": ref.masked_preview if ref else "[UNSET]",
                    "key_version": ref.key_version if ref else None,
                    "env_var_hints": prof.env_var_hints,
                    "rotated_at": ref.rotated_at.isoformat() if (ref and ref.rotated_at) else None,
                }
            )
        return statuses

    def validate_credential(self, provider_id: str) -> Dict[str, Any]:
        self._hydrate_once()
        prof = self.registry.get_profile(provider_id)
        if not prof:
            raise ValueError(f"Unknown provider '{provider_id}'.")
        try:
            fields, ref = self.vault.resolve_secret_fields(provider_id)
            if not fields or not ref:
                return {
                    "provider_id": provider_id,
                    "valid": not prof.requires_credentials,
                    "configured": False,
                    "reason": "No credential stored or exported in env." if prof.requires_credentials else "Keyless provider.",
                }
            return {
                "provider_id": provider_id,
                "valid": bool(ref.is_valid_format),
                "configured": True,
                "source_kind": ref.source_kind,
                "masked_preview": ref.masked_preview,
                "reason": "Decrypted and format-validated locally." if ref.is_valid_format else "Credential fails minimum format length.",
            }
        except SecretVaultKeyError as exc:
            return {
                "provider_id": provider_id,
                "valid": False,
                "configured": True,
                "error": redact_secrets_from_text(str(exc)),
                "reason": "Key decryption failed cleanly without plaintext fallback.",
            }

    def delete_credential(self, provider_id: str) -> bool:
        self._hydrate_once()
        removed_mem = self.vault.delete_credential(provider_id)
        removed_db = False
        try:
            removed_db = self.repository.delete_credential_ref(provider_id)
        except Exception:
            pass
        return removed_mem or removed_db

    # ── Provider Health Checks ────────────────────────────────────────────────
    async def health_check_provider_async(
        self,
        provider_id: str,
        *,
        probe_target: Optional[str] = None,
        http_fetcher: Optional[HttpFetcherCallable] = None,
    ) -> Dict[str, Any]:
        self._hydrate_once()
        prof = self.registry.get_profile(provider_id)
        adapter = self.registry.get_adapter(provider_id)
        if not prof or not adapter:
            raise ValueError(f"Provider '{provider_id}' is missing or reference-only.")
        if not prof.enabled:
            self.registry.mark_health(provider_id, ProviderHealthState.DISABLED)
            return {"provider_id": provider_id, "health_status": ProviderHealthState.DISABLED.value, "detail": "Disabled"}

        fields, _ = self.vault.resolve_secret_fields(provider_id)
        if prof.requires_credentials and not fields:
            self.registry.mark_health(provider_id, ProviderHealthState.NOT_CONFIGURED, error="Missing credential")
            self.repository.sync_provider_profiles([prof])
            return {
                "provider_id": provider_id,
                "health_status": ProviderHealthState.NOT_CONFIGURED.value,
                "detail": "Required credential not configured",
            }

        if http_fetcher is None and probe_target is None:
            # Passive readiness verification without unwarranted outbound probe
            st = ProviderHealthState.HEALTHY if (fields or not prof.requires_credentials) else ProviderHealthState.NOT_CONFIGURED
            self.registry.mark_health(provider_id, st)
            self.repository.sync_provider_profiles([prof])
            return {"provider_id": provider_id, "health_status": st.value, "detail": "Passive readiness verified"}

        qt = prof.supported_query_types[0] if prof.supported_query_types else QueryType.DOMAIN_INFO
        default_t = "8.8.8.8" if qt in (QueryType.IP_LOOKUP, QueryType.REPUTATION) else "example.com"
        sess = await self.enrich_target_async(
            probe_target or default_t,
            query_type=qt,
            explicit_overrides={
                "selected_providers": provider_id,
                "enable_cache": False,
                "enable_correlation": False,
                "enable_historical_comparison": False,
                "enable_graph_integration": False,
            },
            http_fetcher=http_fetcher,
            persist=False,
        )
        updated_prof = self.registry.get_profile(provider_id) or prof
        return {
            "provider_id": provider_id,
            "health_status": updated_prof.health_status.value,
            "last_error": updated_prof.last_error,
            "executions": len(sess.executions),
        }

    # ── Quota & Cache Control ─────────────────────────────────────────────────
    def list_quotas(self) -> List[QuotaStatus]:
        self._hydrate_once()
        out: List[QuotaStatus] = []
        for prof in self.registry.list_profiles(operational_only=True):
            q = self.quota_mgr.ensure_provider(
                prof.provider_id,
                rpm_limit=prof.default_rpm_limit,
                daily_limit=prof.default_daily_limit,
                monthly_limit=prof.default_monthly_limit,
            )
            out.append(q)
        return out

    def pause_provider_quota(self, provider_id: str, paused: bool) -> QuotaStatus:
        self._hydrate_once()
        q = self.quota_mgr.set_manual_pause(provider_id, paused)
        try:
            self.repository.save_quota_status(q)
        except Exception:
            pass
        return q

    def list_cache(self, *, provider_id: Optional[str] = None, limit: int = 200) -> List[CacheEntry]:
        self._hydrate_once()
        return self.cache.list_entries(provider_id=provider_id, limit=limit)

    def invalidate_cache(
        self,
        *,
        provider_id: Optional[str] = None,
        query_type: Optional[QueryType] = None,
        normalized_query: Optional[str] = None,
    ) -> int:
        self._hydrate_once()
        cnt_mem = self.cache.invalidate(provider_id=provider_id, query_type=query_type, normalized_query=normalized_query)
        cnt_db = 0
        try:
            cnt_db = self.repository.purge_cache_by_criteria(
                provider_id=provider_id,
                query_type=query_type.value if query_type else None,
                normalized_query=normalized_query,
            )
        except Exception:
            pass
        return max(cnt_mem, cnt_db)

    def purge_cache(self) -> int:
        self._hydrate_once()
        expired_keys = [
            e.cache_key
            for e in self.cache.list_entries(limit=5000)
            if (e.purge_after or e.expires_at) <= datetime.now(timezone.utc)
        ]
        purged_mem = self.cache.purge_expired_retention()
        purged_db = 0
        try:
            purged_db = self.repository.delete_cache_keys(expired_keys)
        except Exception:
            pass
        return max(purged_mem, purged_db)

    # ── Query Planning (Dry Run) ──────────────────────────────────────────────
    def plan_query(
        self,
        target: str,
        *,
        query_type: Optional[QueryType] = None,
        profile: Optional[str] = None,
        config: Optional[ExternalIntelConfig] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
    ) -> Tuple[QueryPlan, List[PrivacyDisclosureRecord], str, List[str]]:
        self._hydrate_once()
        ovr = dict(explicit_overrides or {})
        ovr["dry_run"] = True
        cfg, _, warn = resolve_stage40_config(config, profile=profile, explicit_overrides=ovr)
        qt = query_type or QueryType(cfg.query_type)
        sid = f"plan-{uuid.uuid4().hex[:10]}"
        plan, disclosures, norm_ident = self.planner.build_plan(
            session_id=sid,
            target=target,
            query_type=qt,
            config=cfg,
        )
        return plan, disclosures, norm_ident, warn + plan.disclosure_warnings

    # ── Execution & Unified Intelligence Enrichment ───────────────────────────
    async def enrich_target_async(
        self,
        target: str,
        *,
        query_type: Optional[QueryType] = None,
        profile: Optional[str] = None,
        config: Optional[ExternalIntelConfig] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        native_context: Optional[Dict[str, Any]] = None,
        http_fetcher: Optional[HttpFetcherCallable] = None,
        persist: bool = True,
        session_id: Optional[str] = None,
    ) -> ExternalIntelSession:
        self._hydrate_once()
        sid = session_id or f"ext-{uuid.uuid4().hex[:12]}"
        self._cancel_flags[sid] = False

        ovr = dict(explicit_overrides or {})
        if query_type is not None:
            ovr["query_type"] = query_type.value
        cfg, _, warn = resolve_stage40_config(config, profile=profile, explicit_overrides=ovr)
        qt = query_type or QueryType(cfg.query_type)

        if cfg.enable_external_intelligence is False:
            sess = ExternalIntelSession(
                session_id=sid,
                target=target.strip().lower(),
                profile=cfg.profile,
                status="skipped",
                dry_run=bool(cfg.dry_run),
                config=cfg,
                warnings=warn + ["External intelligence execution disabled by toggle `enable_external_intelligence=False`."],
                completed_at=datetime.now(timezone.utc),
            )
            self._sessions[sid] = sess
            if persist:
                self.repository.save_session(sess)
            return sess

        plan, disclosures, norm_ident = self.planner.build_plan(
            session_id=sid,
            target=target,
            query_type=qt,
            config=cfg,
        )
        all_warnings = list(warn) + list(plan.disclosure_warnings)

        if any(d.blocked for d in disclosures):
            sess = ExternalIntelSession(
                session_id=sid,
                target=norm_ident,
                profile=cfg.profile,
                status="blocked_by_scope",
                dry_run=bool(cfg.dry_run),
                config=cfg,
                plan=plan,
                disclosures=disclosures,
                warnings=all_warnings + [d.block_reason for d in disclosures if d.blocked and d.block_reason],
                completed_at=datetime.now(timezone.utc),
            )
            self._sessions[sid] = sess
            if persist:
                self.repository.save_session(sess)
            return sess

        if cfg.dry_run:
            executions, results, evidence, ex_warn = await self.executor.execute_plan(
                session_id=sid,
                plan=plan,
                normalized_identifier=norm_ident,
                config=cfg,
                http_fetcher=http_fetcher,
                is_cancelled=lambda: self._cancel_flags.get(sid, False),
            )
            sess = ExternalIntelSession(
                session_id=sid,
                target=norm_ident,
                profile=cfg.profile,
                status="dry_run",
                dry_run=True,
                config=cfg,
                plan=plan,
                executions=executions,
                disclosures=disclosures,
                warnings=all_warnings + ex_warn,
                completed_at=datetime.now(timezone.utc),
            )
            self._sessions[sid] = sess
            if persist:
                self.repository.save_session(sess)
            return sess

        executions, results, evidence, ex_warn = await self.executor.execute_plan(
            session_id=sid,
            plan=plan,
            normalized_identifier=norm_ident,
            config=cfg,
            http_fetcher=http_fetcher,
            is_cancelled=lambda: self._cancel_flags.get(sid, False),
        )
        all_warnings.extend(ex_warn)

        deduped_results, correlations, conflicts = self.correlator.correlate(
            session_id=sid,
            target=norm_ident,
            config=cfg,
            results=results,
            native_context=native_context,
        )

        # Keep evidence aligned with surviving deduped results for FK safety
        surviving_ids = {r.result_id for r in deduped_results}
        filtered_evidence = (
            [e for e in evidence if e.result_id in surviving_ids]
            if cfg.retain_normalized_evidence is not False
            else []
        )

        snapshots = []
        if cfg.enable_historical_comparison is not False:
            snap = self.history.create_snapshot(sid, norm_ident, deduped_results, conflicts)
            snapshots.append(snap)
            if persist:
                prior = self.repository.get_latest_snapshot(norm_ident, exclude_session_id=sid)
                if prior is not None:
                    diff = self.history.compare_snapshots(prior, snap)
                    if diff.changes:
                        self.repository.save_changes(diff.changes)

        was_cancelled = self._cancel_flags.get(sid, False)
        status_str = "cancelled" if was_cancelled else "completed"
        if not was_cancelled and any(e.status in ("failed", "auth_failed", "rate_limited") for e in executions):
            status_str = "partial" if deduped_results else "failed"

        sess = ExternalIntelSession(
            session_id=sid,
            target=norm_ident,
            profile=cfg.profile,
            status=status_str,
            cancelled=was_cancelled,
            dry_run=False,
            config=cfg,
            plan=plan,
            executions=executions,
            results=deduped_results,
            evidence=filtered_evidence,
            correlations=correlations,
            conflicts=conflicts,
            disclosures=disclosures,
            snapshots=snapshots,
            warnings=all_warnings,
            completed_at=datetime.now(timezone.utc),
        )
        self._sessions[sid] = sess

        if persist:
            self.repository.save_session(sess)
            touched_pids = {it.provider_id for it in plan.items if it.selected}
            profs_to_sync = [self.registry.get_profile(pid) for pid in touched_pids]
            self.repository.sync_provider_profiles([p for p in profs_to_sync if p is not None])
            for pid in touched_pids:
                q = self.quota_mgr.get_status(pid)
                if q:
                    self.repository.save_quota_status(q)
            for ce in self.cache.list_entries(limit=500):
                if ce.provider_id in touched_pids:
                    self.repository.save_cache_entry(ce)

        return sess

    def enrich_target(
        self,
        target: str,
        *,
        query_type: Optional[QueryType] = None,
        profile: Optional[str] = None,
        config: Optional[ExternalIntelConfig] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        native_context: Optional[Dict[str, Any]] = None,
        http_fetcher: Optional[HttpFetcherCallable] = None,
        persist: bool = True,
    ) -> ExternalIntelSession:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        if loop and loop.is_running():
            raise RuntimeError("Call await service.enrich_target_async(...) inside an active event loop.")
        return asyncio.run(
            self.enrich_target_async(
                target,
                query_type=query_type,
                profile=profile,
                config=config,
                explicit_overrides=explicit_overrides,
                native_context=native_context,
                http_fetcher=http_fetcher,
                persist=persist,
            )
        )

    def cancel_session(self, session_id: str) -> bool:
        self._cancel_flags[session_id] = True
        sess = self._sessions.get(session_id) or self.repository.load_session(session_id)
        if sess:
            sess.cancelled = True
            sess.status = "cancelled"
            self.repository.save_session(sess)
            self._sessions[session_id] = sess
            return True
        return True

    # ── Session Queries, Diff & Export ────────────────────────────────────────
    def get_session(self, session_id: str) -> Optional[ExternalIntelSession]:
        self._hydrate_once()
        if session_id in self._sessions:
            return self._sessions[session_id]
        sess = self.repository.load_session(session_id)
        if sess:
            self._sessions[session_id] = sess
        return sess

    def list_sessions(self, *, target: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        self._hydrate_once()
        return self.repository.list_sessions(target=target, limit=limit)

    def delete_session(self, session_id: str) -> bool:
        self._hydrate_once()
        self._sessions.pop(session_id, None)
        return self.repository.delete_session(session_id)

    def diff_sessions(self, baseline_session_id: str, current_session_id: str) -> ExternalDiffReport:
        s1 = self.get_session(baseline_session_id)
        s2 = self.get_session(current_session_id)
        if not s1 or not s2:
            raise ValueError("Both baseline and current sessions must exist to compare history.")
        sn1 = s1.snapshots[0] if s1.snapshots else self.history.create_snapshot(s1.session_id, s1.target, s1.results, s1.conflicts)
        sn2 = s2.snapshots[0] if s2.snapshots else self.history.create_snapshot(s2.session_id, s2.target, s2.results, s2.conflicts)
        return self.history.compare_snapshots(sn1, sn2)

    def export_session(
        self,
        session_id: str,
        fmt: str = "json",
        *,
        output_path: Optional[Path] = None,
    ) -> str:
        sess = self.get_session(session_id)
        if not sess:
            raise ValueError(f"External intelligence session '{session_id}' not found.")
        rendered = ExternalIntelExporter.export(sess, fmt)
        if output_path is not None:
            safe_p = validate_safe_export_path(output_path)
            safe_p.parent.mkdir(parents=True, exist_ok=True)
            safe_p.write_text(rendered, encoding="utf-8")
        return rendered


external_intel_service = ExternalIntelService()
