"""
ReconX Stage 46 — Saved Views, Non-Evidential Annotations, Preferences & Query Audit Repository.

Strictly stores visualization views/notes/audits across the 6 `viz_*` tables
without mutating Stage 7, 22, 43, 44 or 45 intelligence tables.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine

from reconx.config.settings import settings
from reconx.core.graph_explorer.models import GraphAnnotation, SavedGraphView, _uid
from reconx.core.graph_explorer.security import (
    redact_secrets_from_text,
    sanitize_graph_label,
    sanitize_scope,
    sanitize_workspace_id,
    scrub_payload_secrets,
    validate_graph_id,
)


def _sqlite_sync_url() -> str:
    url = str(settings.database.url or "sqlite:///reconx.db")
    for prefix in ("sqlite+aiosqlite:///", "sqlite+pysqlite:///"):
        if url.startswith(prefix):
            return "sqlite:///" + url[len(prefix):]
    return url


def _jdump(obj: Any) -> str:
    return json.dumps(obj, default=str)


def _jload(raw: Any, default: Any) -> Any:
    if raw is None or raw == "":
        return default
    if isinstance(raw, (dict, list)):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return default


def _dt(val: Any) -> datetime:
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    try:
        d = datetime.fromisoformat(str(val).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return datetime.now(timezone.utc)


def _ensure_sqlite_pragma_and_adapters(engine: Engine) -> None:
    @event.listens_for(engine, "connect")
    def _on_connect(dbapi_conn, _rec) -> None:
        if "sqlite" in engine.dialect.name:
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()


class GraphVisualizationRepository:
    """Repository over `viz_*` saved views, annotations, preferences & query/export audits."""

    def __init__(self, engine: Optional[Engine] = None, db_url: Optional[str] = None) -> None:
        self._engine = engine or create_engine(db_url or _sqlite_sync_url())
        _ensure_sqlite_pragma_and_adapters(self._engine)
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        with self._engine.begin() as conn:
            tbls = {r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()}
            if "viz_saved_views" not in tbls:
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS viz_saved_views (
                        view_id VARCHAR(64) PRIMARY KEY,
                        workspace_id VARCHAR(64) NOT NULL,
                        target_scope VARCHAR(256) NOT NULL DEFAULT 'default',
                        view_name VARCHAR(160) NOT NULL,
                        description TEXT,
                        projection VARCHAR(64) NOT NULL DEFAULT 'full',
                        layout VARCHAR(64) NOT NULL DEFAULT 'force_directed',
                        filters_json TEXT NOT NULL DEFAULT '{}',
                        viewport_json TEXT NOT NULL DEFAULT '{}',
                        selected_nodes_json TEXT NOT NULL DEFAULT '[]',
                        hidden_nodes_json TEXT NOT NULL DEFAULT '[]',
                        pinned_nodes_json TEXT NOT NULL DEFAULT '{}',
                        snapshot_id VARCHAR(64),
                        created_by VARCHAR(128) NOT NULL DEFAULT 'operator',
                        created_at DATETIME NOT NULL,
                        updated_at DATETIME NOT NULL
                    )"""))
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_viz_saved_views_ws_scope ON viz_saved_views (workspace_id, target_scope)"))
            if "viz_annotations" not in tbls:
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS viz_annotations (
                        ann_id VARCHAR(64) PRIMARY KEY,
                        workspace_id VARCHAR(64) NOT NULL,
                        target_scope VARCHAR(256) NOT NULL DEFAULT 'default',
                        target_kind VARCHAR(32) NOT NULL,
                        target_ref_id VARCHAR(256) NOT NULL,
                        note_text TEXT NOT NULL,
                        tag VARCHAR(64),
                        author VARCHAR(128) NOT NULL DEFAULT 'operator',
                        created_at DATETIME NOT NULL,
                        updated_at DATETIME NOT NULL
                    )"""))
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_viz_ann_ws_kind_ref ON viz_annotations (workspace_id, target_kind, target_ref_id)"))
            if "viz_projection_prefs" not in tbls:
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS viz_projection_prefs (
                        pref_id VARCHAR(64) PRIMARY KEY,
                        workspace_id VARCHAR(64) NOT NULL,
                        preference_key VARCHAR(128) NOT NULL,
                        preference_json TEXT NOT NULL DEFAULT '{}',
                        updated_by VARCHAR(128) NOT NULL DEFAULT 'operator',
                        updated_at DATETIME NOT NULL,
                        UNIQUE (workspace_id, preference_key)
                    )"""))
            if "viz_export_jobs" not in tbls:
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS viz_export_jobs (
                        export_id VARCHAR(64) PRIMARY KEY,
                        workspace_id VARCHAR(64) NOT NULL,
                        target_scope VARCHAR(256) NOT NULL DEFAULT 'default',
                        projection VARCHAR(64) NOT NULL DEFAULT 'full',
                        fmt VARCHAR(32) NOT NULL,
                        node_count INTEGER NOT NULL DEFAULT 0,
                        edge_count INTEGER NOT NULL DEFAULT 0,
                        status VARCHAR(32) NOT NULL DEFAULT 'completed',
                        created_by VARCHAR(128) NOT NULL DEFAULT 'operator',
                        created_at DATETIME NOT NULL
                    )"""))
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_viz_export_ws_ts ON viz_export_jobs (workspace_id, created_at)"))
            if "viz_query_audits" not in tbls:
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS viz_query_audits (
                        audit_id VARCHAR(64) PRIMARY KEY,
                        workspace_id VARCHAR(64) NOT NULL,
                        target_scope VARCHAR(256) NOT NULL DEFAULT 'default',
                        action VARCHAR(64) NOT NULL,
                        actor VARCHAR(128) NOT NULL DEFAULT 'system',
                        projection VARCHAR(64) NOT NULL DEFAULT 'full',
                        seed_id VARCHAR(256),
                        depth INTEGER NOT NULL DEFAULT 2,
                        node_count INTEGER NOT NULL DEFAULT 0,
                        edge_count INTEGER NOT NULL DEFAULT 0,
                        truncated BOOLEAN NOT NULL DEFAULT 0,
                        elapsed_ms FLOAT NOT NULL DEFAULT 0.0,
                        recorded_at DATETIME NOT NULL
                    )"""))
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_viz_audit_ws_ts ON viz_query_audits (workspace_id, recorded_at)"))
            if "viz_clusters_cache" not in tbls:
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS viz_clusters_cache (
                        cluster_key VARCHAR(160) PRIMARY KEY,
                        workspace_id VARCHAR(64) NOT NULL,
                        target_scope VARCHAR(256) NOT NULL DEFAULT 'default',
                        cluster_by VARCHAR(64) NOT NULL,
                        cluster_label VARCHAR(512) NOT NULL,
                        member_count INTEGER NOT NULL DEFAULT 0,
                        member_ids_json TEXT NOT NULL DEFAULT '[]',
                        computed_at DATETIME NOT NULL
                    )"""))
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_viz_clusters_ws_by ON viz_clusters_cache (workspace_id, cluster_by)"))

    # ------------------------------------------------------------------
    # Saved Views CRUD (explicit operator action only; never auto-deleted)
    # ------------------------------------------------------------------
    def save_view(self, view: SavedGraphView) -> SavedGraphView:
        ws = sanitize_workspace_id(view.workspace_id)
        sc = sanitize_scope(view.target_scope)
        now = datetime.now(timezone.utc)
        view.workspace_id = ws
        view.target_scope = sc
        view.view_name = sanitize_graph_label(view.view_name, 160)
        view.description = sanitize_graph_label(view.description or "", 500)
        view.updated_at = now

        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO viz_saved_views (
                        view_id, workspace_id, target_scope, view_name, description, projection, layout,
                        filters_json, viewport_json, selected_nodes_json, hidden_nodes_json, pinned_nodes_json,
                        snapshot_id, created_by, created_at, updated_at
                    ) VALUES (
                        :vid, :ws, :sc, :vname, :desc, :proj, :lay, :flt, :vp, :sel, :hid, :pin, :sid, :cby, :cat, :uat
                    )
                    ON CONFLICT(view_id) DO UPDATE SET
                        view_name = excluded.view_name,
                        description = excluded.description,
                        projection = excluded.projection,
                        layout = excluded.layout,
                        filters_json = excluded.filters_json,
                        viewport_json = excluded.viewport_json,
                        selected_nodes_json = excluded.selected_nodes_json,
                        hidden_nodes_json = excluded.hidden_nodes_json,
                        pinned_nodes_json = excluded.pinned_nodes_json,
                        snapshot_id = excluded.snapshot_id,
                        updated_at = excluded.updated_at
                """),
                {
                    "vid": view.view_id,
                    "ws": ws,
                    "sc": sc,
                    "vname": view.view_name,
                    "desc": view.description,
                    "proj": view.projection,
                    "lay": view.layout,
                    "flt": _jdump(scrub_payload_secrets(view.filters)),
                    "vp": _jdump(scrub_payload_secrets(view.viewport)),
                    "sel": _jdump(view.selected_nodes),
                    "hid": _jdump(view.hidden_nodes),
                    "pin": _jdump(view.pinned_nodes),
                    "sid": view.snapshot_id,
                    "cby": sanitize_graph_label(view.created_by, 128),
                    "cat": view.created_at.isoformat(),
                    "uat": now.isoformat(),
                },
            )
        return view

    def list_views(self, workspace_id: str = "default", target_scope: Optional[str] = None, limit: int = 100) -> List[SavedGraphView]:
        ws = sanitize_workspace_id(workspace_id)
        where = ["workspace_id = :ws"]
        params: Dict[str, Any] = {"ws": ws, "lim": max(1, min(limit, 500))}
        if target_scope and target_scope not in ("default", "all"):
            where.append("target_scope = :sc")
            params["sc"] = sanitize_scope(target_scope)
        with self._engine.begin() as conn:
            rows = conn.execute(
                text(f"SELECT * FROM viz_saved_views WHERE {' AND '.join(where)} ORDER BY updated_at DESC LIMIT :lim"),
                params,
            ).fetchall()
        out: List[SavedGraphView] = []
        for r in rows:
            m = dict(r._mapping)
            out.append(SavedGraphView(
                view_id=m["view_id"],
                workspace_id=m["workspace_id"],
                target_scope=m["target_scope"],
                view_name=m["view_name"],
                description=m.get("description") or "",
                projection=m["projection"],
                layout=m["layout"],
                filters=_jload(m.get("filters_json"), {}),
                viewport=_jload(m.get("viewport_json"), {}),
                selected_nodes=_jload(m.get("selected_nodes_json"), []),
                hidden_nodes=_jload(m.get("hidden_nodes_json"), []),
                pinned_nodes=_jload(m.get("pinned_nodes_json"), {}),
                snapshot_id=m.get("snapshot_id"),
                created_by=m["created_by"],
                created_at=_dt(m["created_at"]),
                updated_at=_dt(m["updated_at"]),
            ))
        return out

    def get_view(self, view_id: str, workspace_id: str = "default") -> Optional[SavedGraphView]:
        vid = validate_graph_id(view_id, "view_id")
        ws = sanitize_workspace_id(workspace_id)
        for v in self.list_views(workspace_id=ws, limit=500):
            if v.view_id == vid:
                return v
        return None

    def delete_view(self, view_id: str, workspace_id: str = "default") -> bool:
        vid = validate_graph_id(view_id, "view_id")
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            res = conn.execute(
                text("DELETE FROM viz_saved_views WHERE view_id=:vid AND workspace_id=:ws"),
                {"vid": vid, "ws": ws},
            )
            return res.rowcount > 0

    # ------------------------------------------------------------------
    # Annotations CRUD (stored separately from evidence & confidence)
    # ------------------------------------------------------------------
    def add_annotation(self, ann: GraphAnnotation) -> GraphAnnotation:
        if ann.target_kind not in ("node", "edge", "cluster", "view", "comparison"):
            raise ValueError(f"Unsupported annotation target_kind '{ann.target_kind}'.")
        validate_graph_id(ann.target_ref_id, "target_ref_id")
        ws = sanitize_workspace_id(ann.workspace_id)
        sc = sanitize_scope(ann.target_scope)
        now = datetime.now(timezone.utc)
        ann.workspace_id = ws
        ann.target_scope = sc
        ann.note_text = redact_secrets_from_text(ann.note_text)[:2000]
        ann.tag = sanitize_graph_label(ann.tag or "", 64) or None
        ann.updated_at = now

        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO viz_annotations (
                        ann_id, workspace_id, target_scope, target_kind, target_ref_id,
                        note_text, tag, author, created_at, updated_at
                    ) VALUES (:aid, :ws, :sc, :tk, :tref, :note, :tag, :auth, :cat, :uat)
                    ON CONFLICT(ann_id) DO UPDATE SET
                        note_text = excluded.note_text,
                        tag = excluded.tag,
                        updated_at = excluded.updated_at
                """),
                {
                    "aid": ann.ann_id,
                    "ws": ws,
                    "sc": sc,
                    "tk": ann.target_kind,
                    "tref": ann.target_ref_id,
                    "note": ann.note_text,
                    "tag": ann.tag,
                    "auth": sanitize_graph_label(ann.author, 128),
                    "cat": ann.created_at.isoformat(),
                    "uat": now.isoformat(),
                },
            )
        return ann

    def list_annotations(
        self,
        *,
        workspace_id: str = "default",
        target_kind: Optional[str] = None,
        target_ref_id: Optional[str] = None,
        limit: int = 200,
    ) -> List[GraphAnnotation]:
        ws = sanitize_workspace_id(workspace_id)
        where = ["workspace_id = :ws"]
        params: Dict[str, Any] = {"ws": ws, "lim": max(1, min(limit, 500))}
        if target_kind:
            where.append("target_kind = :tk")
            params["tk"] = target_kind.strip().lower()
        if target_ref_id:
            where.append("target_ref_id = :tr")
            params["tr"] = target_ref_id.strip()
        with self._engine.begin() as conn:
            rows = conn.execute(
                text(f"SELECT * FROM viz_annotations WHERE {' AND '.join(where)} ORDER BY updated_at DESC LIMIT :lim"),
                params,
            ).fetchall()
        return [
            GraphAnnotation(
                ann_id=r._mapping["ann_id"],
                workspace_id=r._mapping["workspace_id"],
                target_scope=r._mapping["target_scope"],
                target_kind=r._mapping["target_kind"],
                target_ref_id=r._mapping["target_ref_id"],
                note_text=r._mapping["note_text"],
                tag=r._mapping.get("tag"),
                author=r._mapping["author"],
                created_at=_dt(r._mapping["created_at"]),
                updated_at=_dt(r._mapping["updated_at"]),
            )
            for r in rows
        ]

    def delete_annotation(self, ann_id: str, workspace_id: str = "default") -> bool:
        aid = validate_graph_id(ann_id, "ann_id")
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            res = conn.execute(text("DELETE FROM viz_annotations WHERE ann_id=:aid AND workspace_id=:ws"), {"aid": aid, "ws": ws})
            return res.rowcount > 0

    # ------------------------------------------------------------------
    # Audits & Export Tracking
    # ------------------------------------------------------------------
    def record_query_audit(
        self,
        *,
        workspace_id: str,
        target_scope: str,
        action: str,
        actor: str,
        projection: str,
        seed_id: Optional[str],
        depth: int,
        node_count: int,
        edge_count: int,
        truncated: bool,
        elapsed_ms: float,
    ) -> str:
        aid = _uid("vaud")
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO viz_query_audits (
                        audit_id, workspace_id, target_scope, action, actor, projection,
                        seed_id, depth, node_count, edge_count, truncated, elapsed_ms, recorded_at
                    ) VALUES (:aid, :ws, :sc, :act, :actor, :proj, :seed, :d, :nc, :ec, :tr, :ms, :ts)
                """),
                {
                    "aid": aid,
                    "ws": sanitize_workspace_id(workspace_id),
                    "sc": sanitize_scope(target_scope or "default"),
                    "act": sanitize_graph_label(action, 64),
                    "actor": sanitize_graph_label(actor, 128),
                    "proj": sanitize_graph_label(projection, 64),
                    "seed": sanitize_graph_label(seed_id or "", 256) or None,
                    "d": depth,
                    "nc": node_count,
                    "ec": edge_count,
                    "tr": 1 if truncated else 0,
                    "ms": round(elapsed_ms, 2),
                    "ts": datetime.now(timezone.utc).isoformat(),
                },
            )
        return aid

    def record_export(
        self,
        *,
        workspace_id: str,
        target_scope: str,
        projection: str,
        fmt: str,
        node_count: int,
        edge_count: int,
        created_by: str,
    ) -> str:
        eid = _uid("vexp")
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO viz_export_jobs (
                        export_id, workspace_id, target_scope, projection, fmt, node_count, edge_count, status, created_by, created_at
                    ) VALUES (:eid, :ws, :sc, :proj, :fmt, :nc, :ec, 'completed', :cby, :ts)
                """),
                {
                    "eid": eid,
                    "ws": sanitize_workspace_id(workspace_id),
                    "sc": sanitize_scope(target_scope or "default"),
                    "proj": sanitize_graph_label(projection, 64),
                    "fmt": sanitize_graph_label(fmt, 32),
                    "nc": node_count,
                    "ec": edge_count,
                    "cby": sanitize_graph_label(created_by, 128),
                    "ts": datetime.now(timezone.utc).isoformat(),
                },
            )
        return eid

    def list_audits(self, workspace_id: str = "default", limit: int = 50) -> List[Dict[str, Any]]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            rows = conn.execute(
                text("SELECT * FROM viz_query_audits WHERE workspace_id=:ws ORDER BY recorded_at DESC LIMIT :lim"),
                {"ws": ws, "lim": max(1, min(limit, 500))},
            ).fetchall()
        return [dict(r._mapping) for r in rows]

    def save_preferences(self, workspace_id: str, key: str, prefs: Dict[str, Any], actor: str = "operator") -> None:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO viz_projection_prefs (pref_id, workspace_id, preference_key, preference_json, updated_by, updated_at)
                    VALUES (:pid, :ws, :pk, :pj, :uby, :ts)
                    ON CONFLICT(workspace_id, preference_key) DO UPDATE SET
                        preference_json = excluded.preference_json,
                        updated_by = excluded.updated_by,
                        updated_at = excluded.updated_at
                """),
                {
                    "pid": _uid("vprf"),
                    "ws": ws,
                    "pk": sanitize_graph_label(key, 128),
                    "pj": _jdump(scrub_payload_secrets(prefs)),
                    "uby": sanitize_graph_label(actor, 128),
                    "ts": datetime.now(timezone.utc).isoformat(),
                },
            )

    def load_preferences(self, workspace_id: str, key: str = "default") -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            row = conn.execute(
                text("SELECT preference_json FROM viz_projection_prefs WHERE workspace_id=:ws AND preference_key=:pk"),
                {"ws": ws, "pk": sanitize_graph_label(key, 128)},
            ).fetchone()
        return _jload(row[0], {}) if row else {}
