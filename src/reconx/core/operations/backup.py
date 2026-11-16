"""Horizon Stage 400.8 — Local Data Protection, Backup & Disaster Recovery.

Provides atomic SQLite online backups (with active WAL consistency), evidence and report
preservation, cryptographic manifest integrity verification, safe staged restoration with
automated rollback protection, and retention management with zero secret exposure.
"""

from __future__ import annotations

import copy
import hashlib
import json
import logging
import os
import re
import shutil
import sqlite3
import stat
import tempfile
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger("reconx.core.operations.backup")

SCHEMA_VERSION = "1.0.0"
DEFAULT_RETENTION_COUNT = 5

SENSITIVE_FIELD_NAMES = {
    "api_key", "apikey", "secret", "token", "auth_token", "password",
    "authorization", "proxy_auth", "session_token", "cookie", "jwt",
    "access_token", "refresh_token", "private_key"
}


class BackupError(Exception):
    """Base exception for backup and disaster recovery operations."""
    pass


class BackupValidationError(BackupError):
    """Raised when backup structure, archive integrity, or manifest validation fails."""
    pass


class BackupIntegrityError(BackupError):
    """Raised when checksums or database integrity checks fail."""
    pass


class BackupRestorationError(BackupError):
    """Raised when restoration preconditions or operations fail."""
    pass


class BackupSecurityError(BackupError):
    """Raised when path traversal, symlink escape, or unauthorized access is detected."""
    pass


def compute_sha256_stream(file_path: Path | str, chunk_size: int = 65536) -> str:
    """Compute streaming SHA-256 digest without loading large files into memory."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(chunk_size):
            hasher.update(chunk)
    return hasher.hexdigest()


def sanitize_manifest_secrets(data: Any) -> Any:
    """Recursively redact secrets and sensitive values from manifest data."""
    if isinstance(data, dict):
        cleaned = {}
        for k, v in data.items():
            k_lower = str(k).lower()
            if any(s in k_lower for s in SENSITIVE_FIELD_NAMES):
                cleaned[k] = "[REDACTED]"
            else:
                cleaned[k] = sanitize_manifest_secrets(v)
        return cleaned
    elif isinstance(data, list):
        return [sanitize_manifest_secrets(item) for item in data]
    elif isinstance(data, tuple):
        return [sanitize_manifest_secrets(item) for item in data]
    return data


def compute_manifest_fingerprint(manifest_dict: Dict[str, Any]) -> str:
    """Compute deterministic SHA-256 fingerprint over canonical manifest content."""
    c = copy.deepcopy(manifest_dict)
    c.pop("manifest_hash", None)
    c.pop("manifest_fingerprint", None)
    sanitized = sanitize_manifest_secrets(c)
    canonical = json.dumps(sanitized, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class SQLiteBackupEngine:
    """Performs consistent SQLite online backups handling active WAL transactions and integrity verification."""

    @classmethod
    def backup_database(cls, src_db_path: Path, dst_db_path: Path) -> Dict[str, Any]:
        """Perform an atomic, consistent online backup of SQLite database including WAL."""
        if not src_db_path.exists():
            raise BackupValidationError(f"Source database file not found: {src_db_path}")

        dst_db_path.parent.mkdir(parents=True, exist_ok=True)
        temp_dst = dst_db_path.parent / f"{dst_db_path.name}.tmp.{uuid.uuid4().hex[:8]}"

        try:
            # Open source in read-only URI mode to guarantee zero locks on production writers
            src_uri = f"file:{src_db_path.resolve()}?mode=ro"
            with sqlite3.connect(src_uri, uri=True, timeout=30.0) as src_conn:
                with sqlite3.connect(temp_dst) as dst_conn:
                    # Execute official SQLite online backup API
                    src_conn.backup(dst_conn, pages=250)

            # Verify integrity of the backup copy immediately
            cls.verify_database_integrity(temp_dst)

            # Inspect database metrics
            metrics = cls.inspect_database_metrics(temp_dst)

            # Atomic rename into final destination
            if dst_db_path.exists():
                dst_db_path.unlink()
            temp_dst.rename(dst_db_path)

            file_size = dst_db_path.stat().st_size
            sha256_hash = compute_sha256_stream(dst_db_path)

            return {
                "filename": dst_db_path.name,
                "path": str(dst_db_path),
                "size_bytes": file_size,
                "sha256": sha256_hash,
                "table_count": metrics.get("table_count", 0),
                "metrics": metrics,
                "integrity_check": "ok",
                "foreign_key_violations": 0,
            }
        except Exception as e:
            if temp_dst.exists():
                try:
                    temp_dst.unlink()
                except OSError:
                    pass
            if isinstance(e, BackupError):
                raise
            raise BackupIntegrityError(f"Database backup failed: {e}") from e

    @classmethod
    def verify_database_integrity(cls, db_path: Path) -> bool:
        """Verify SQLite integrity and foreign key constraints."""
        if not db_path.exists() or db_path.stat().st_size == 0:
            raise BackupIntegrityError(f"Database file is missing or zero bytes: {db_path}")

        try:
            with sqlite3.connect(f"file:{db_path.resolve()}?mode=ro", uri=True, timeout=15.0) as conn:
                cursor = conn.cursor()
                cursor.execute("PRAGMA integrity_check;")
                rows = cursor.fetchall()
                if not rows or rows[0][0] != "ok":
                    raise BackupIntegrityError(f"PRAGMA integrity_check failed on {db_path}: {rows}")

                cursor.execute("PRAGMA foreign_key_check;")
                fk_violations = cursor.fetchall()
                if fk_violations:
                    raise BackupIntegrityError(
                        f"PRAGMA foreign_key_check detected {len(fk_violations)} violations on {db_path}"
                    )
            return True
        except sqlite3.DatabaseError as e:
            raise BackupIntegrityError(f"SQLite database is corrupt: {e}") from e

    @classmethod
    def inspect_database_metrics(cls, db_path: Path) -> Dict[str, Any]:
        """Collect table and record metrics from consistent database snapshot."""
        try:
            with sqlite3.connect(f"file:{db_path.resolve()}?mode=ro", uri=True, timeout=15.0) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = [r[0] for r in cursor.fetchall() if not r[0].startswith("sqlite_")]
                
                key_counts = {}
                for t in ["scans", "findings", "assets", "projects", "targets", "jobs", "scan_audit_trail"]:
                    if t in tables:
                        try:
                            cursor.execute(f"SELECT count(*) FROM {t};")
                            key_counts[t] = cursor.fetchone()[0]
                        except Exception:
                            pass

                return {
                    "table_count": len(tables),
                    "key_record_counts": key_counts,
                }
        except Exception:
            return {"table_count": 0, "key_record_counts": {}}


class BackupManager:
    """Manages creation, verification, staged restoration, and retention of Horizon backups."""

    MAX_ARCHIVE_MEMBERS: int = 50_000
    MAX_UNCOMPRESSED_ARCHIVE_SIZE: int = 1 * 1024 * 1024 * 1024  # 1 GB safety cap

    def __init__(
        self,
        workspace: str = "default",
        base_dir: Path | str | None = None,
        backup_dir: Path | str | None = None,
    ) -> None:
        self.workspace = workspace
        self.base_dir = Path(base_dir).resolve() if base_dir else Path.cwd().resolve()
        
        # Default backup dir in var/backups (with fallback to base_dir/backups if already used)
        if backup_dir:
            self.backup_dir = Path(backup_dir).resolve()
        elif (self.base_dir / "backups").exists() and not (self.base_dir / "var" / "backups").exists():
            self.backup_dir = (self.base_dir / "backups").resolve()
        else:
            self.backup_dir = (self.base_dir / "var" / "backups").resolve()

        # Enforce strict 0o700 permissions on backup directory
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.backup_dir, 0o700)
        except OSError:
            pass

        # Clean up any residual orphaned staging or rollback workspaces from previous aborted runs
        for stale in self.backup_dir.glob(".*"):
            if stale.is_dir() and (stale.name.startswith(".staging_") or stale.name.startswith(".rollback_")):
                try:
                    shutil.rmtree(stale, ignore_errors=True)
                except OSError:
                    pass

    def _compute_sha256(self, file_path: Path) -> str:
        return compute_sha256_stream(file_path)

    def _safe_add_file_to_archive(
        self,
        zf: zipfile.ZipFile,
        src_path: Path,
        arcname: str,
        files_manifest: List[Dict[str, Any]],
        category: str,
    ) -> None:
        """Safely stream a file into the zip archive with path traversal and symlink guards."""
        # 1. Symlink escape guard: Ensure symlink does not resolve outside approved base_dir
        if src_path.is_symlink():
            resolved = src_path.resolve()
            try:
                resolved.relative_to(self.base_dir)
            except ValueError:
                logger.warning(f"Skipping unsafe symlink escaping base directory: {src_path} -> {resolved}")
                return

        if not src_path.exists() or src_path.is_dir():
            return

        # 2. Path normalization & traversal guard for archive entry name
        norm_arc = os.path.normpath(arcname)
        if norm_arc.startswith("/") or norm_arc.startswith("\\") or ".." in Path(norm_arc).parts:
            raise BackupSecurityError(f"Path traversal detected in archive entry name: {arcname}")

        file_size = src_path.stat().st_size
        file_sha256 = self._compute_sha256(src_path)
        file_mode = oct(stat.S_IMODE(src_path.stat().st_mode))

        zf.write(src_path, arcname=norm_arc)
        files_manifest.append({
            "path": norm_arc,
            "source_relative": str(src_path.relative_to(self.base_dir)) if src_path.is_relative_to(self.base_dir) else src_path.name,
            "size_bytes": file_size,
            "sha256": file_sha256,
            "category": category,
            "mode": file_mode,
        })

    def create_backup(
        self,
        include_db: bool = True,
        include_evidence: bool = True,
        include_ledgers: bool = True,
        custom_archive_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Creates a verified, consistent backup archive of the platform and database."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_id = f"BKP-{timestamp}-{uuid.uuid4().hex[:8]}"

        if custom_archive_name:
            # Sanitize custom name against path traversal
            safe_name = os.path.basename(custom_archive_name).replace(".zip", "")
            archive_stem = self.backup_dir / safe_name
        else:
            archive_stem = self.backup_dir / f"backup_{self.workspace}_{timestamp}"

        zip_path = Path(f"{archive_stem}.zip")
        manifest_path = Path(f"{archive_stem}_manifest.json")
        temp_zip = Path(f"{archive_stem}.tmp.zip")

        files_manifest: List[Dict[str, Any]] = []
        db_info: Optional[Dict[str, Any]] = None
        temp_db_snapshot: Optional[Path] = None

        try:
            with zipfile.ZipFile(temp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                # 1. Archive workspace directory if it exists
                ws_dir = self.base_dir / "workspaces" / self.workspace
                if ws_dir.exists():
                    for root, _, files in os.walk(ws_dir):
                        for file in files:
                            p = Path(root) / file
                            arcname = str(Path("workspace") / p.relative_to(ws_dir))
                            self._safe_add_file_to_archive(zf, p, arcname, files_manifest, category="workspace")

                # 2. Archive database if requested and exists using consistent SQLite online backup
                if include_db:
                    db_path = self.base_dir / "reconx.db"
                    if db_path.exists():
                        temp_db_snapshot = self.backup_dir / f".db_snapshot_{uuid.uuid4().hex[:8]}.db"
                        db_info = SQLiteBackupEngine.backup_database(db_path, temp_db_snapshot)
                        self._safe_add_file_to_archive(
                            zf, temp_db_snapshot, "database/reconx.db", files_manifest, category="database"
                        )

                # 3. Archive file-based evidence logs and reports
                if include_evidence:
                    # Process evidence logs
                    ev_dir = self.base_dir / "var" / "evidence"
                    if ev_dir.exists():
                        for root, _, files in os.walk(ev_dir):
                            for file in files:
                                p = Path(root) / file
                                arcname = str(Path("evidence") / p.relative_to(ev_dir))
                                self._safe_add_file_to_archive(zf, p, arcname, files_manifest, category="evidence")

                    # Finding evidence
                    data_ev = self.base_dir / "data" / "evidence"
                    if data_ev.exists():
                        for root, _, files in os.walk(data_ev):
                            for file in files:
                                p = Path(root) / file
                                arcname = str(Path("data_evidence") / p.relative_to(data_ev))
                                self._safe_add_file_to_archive(zf, p, arcname, files_manifest, category="evidence")

                    # Generated reports / exports
                    exp_dir = self.base_dir / "var" / "exports"
                    if exp_dir.exists():
                        for root, _, files in os.walk(exp_dir):
                            for file in files:
                                p = Path(root) / file
                                arcname = str(Path("exports") / p.relative_to(exp_dir))
                                self._safe_add_file_to_archive(zf, p, arcname, files_manifest, category="reports")

                # 4. Archive stage intelligence ledgers
                if include_ledgers:
                    data_dir = self.base_dir / "data"
                    if data_dir.exists():
                        for item in data_dir.glob("*.json"):
                            if item.is_file():
                                arcname = str(Path("ledgers") / item.name)
                                self._safe_add_file_to_archive(zf, item, arcname, files_manifest, category="ledgers")

            # Clean up temporary database snapshot immediately after packaging
            if temp_db_snapshot and temp_db_snapshot.exists():
                try:
                    temp_db_snapshot.unlink()
                except OSError:
                    pass

            # Test archive structure integrity
            with zipfile.ZipFile(temp_zip, "r") as zf:
                bad_file = zf.testzip()
                if bad_file:
                    raise BackupValidationError(f"Archive structure test failed on entry: {bad_file}")

            # Atomically commit temp archive to final path
            if zip_path.exists():
                zip_path.unlink()
            temp_zip.rename(zip_path)

            archive_hash = self._compute_sha256(zip_path)
            archive_size = zip_path.stat().st_size

            # Build comprehensive versioned manifest
            manifest = {
                "backup_id": backup_id,
                "workspace": self.workspace,
                "timestamp": timestamp,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "archive_name": zip_path.name,
                "archive_sha256": archive_hash,
                "archive_size_bytes": archive_size,
                "file_count": len(files_manifest),
                "files": files_manifest,
                "schema_version": SCHEMA_VERSION,
                "state": "INTEGRITY_VERIFIED",
                "database": db_info,
                "categories": {
                    "workspace": sum(1 for f in files_manifest if f["category"] == "workspace"),
                    "database": 1 if db_info else 0,
                    "evidence": sum(1 for f in files_manifest if f["category"] == "evidence"),
                    "reports": sum(1 for f in files_manifest if f["category"] == "reports"),
                    "ledgers": sum(1 for f in files_manifest if f["category"] == "ledgers"),
                },
                "total_uncompressed_bytes": sum(f["size_bytes"] for f in files_manifest),
            }

            # Calculate deterministic manifest fingerprint
            manifest["manifest_hash"] = compute_manifest_fingerprint(manifest)

            with open(manifest_path, "w", encoding="utf-8") as mf:
                json.dump(manifest, mf, indent=2)

            return {
                "backup_id": backup_id,
                "archive_path": str(zip_path),
                "manifest_path": str(manifest_path),
                "sha256": archive_hash,
                "size_bytes": archive_size,
                "files_archived": len(files_manifest),
                "state": "INTEGRITY_VERIFIED",
                "manifest": manifest,
            }

        except Exception as e:
            if temp_zip.exists():
                try:
                    temp_zip.unlink()
                except OSError:
                    pass
            if temp_db_snapshot and temp_db_snapshot.exists():
                try:
                    temp_db_snapshot.unlink()
                except OSError:
                    pass
            raise

    def verify_backup(
        self,
        archive_path: str | Path,
        expected_hash: str | None = None,
        deep_verify: bool = True,
    ) -> bool:
        """Verifies integrity of a backup archive against manifest or supplied hash."""
        path = Path(archive_path)
        if not path.is_absolute():
            path = self.backup_dir / path if (self.backup_dir / path).exists() else self.base_dir / path

        if not path.exists():
            raise BackupError(f"Backup archive not found: {path}")

        manifest_path = path.parent / f"{path.stem}_manifest.json"
        manifest_data = None
        if manifest_path.exists():
            try:
                with open(manifest_path, "r", encoding="utf-8") as mf:
                    manifest_data = json.load(mf)
                if expected_hash is None:
                    expected_hash = manifest_data.get("archive_sha256")
            except Exception as e:
                raise BackupValidationError(f"Invalid backup manifest JSON: {e}") from e

        # 1. Archive SHA-256 Checksum Verification
        computed = self._compute_sha256(path)
        if expected_hash and computed != expected_hash:
            raise BackupIntegrityError(f"Checksum mismatch! Expected {expected_hash}, calculated {computed}")

        # 2. Archive Structural Validity Check
        try:
            with zipfile.ZipFile(path, "r") as zf:
                bad_file = zf.testzip()
                if bad_file:
                    raise BackupValidationError(f"Corrupted file in archive: {bad_file}")

                infolist = zf.infolist()
                if len(infolist) > self.MAX_ARCHIVE_MEMBERS:
                    raise BackupSecurityError(
                        f"Archive member count ({len(infolist)}) exceeds safety limit ({self.MAX_ARCHIVE_MEMBERS})"
                    )

                seen_members: Set[str] = set()
                total_uncompressed_bytes = 0
                # Path Traversal Guard, Duplicate Path Guard, Symlink Rejection, and Resource Limits
                for member in infolist:
                    total_uncompressed_bytes += member.file_size
                    if total_uncompressed_bytes > self.MAX_UNCOMPRESSED_ARCHIVE_SIZE:
                        raise BackupSecurityError(
                            f"Archive uncompressed size exceeds safety limit ({self.MAX_UNCOMPRESSED_ARCHIVE_SIZE} bytes)"
                        )

                    norm_name = os.path.normpath(member.filename)
                    if "\x00" in member.filename:
                        raise BackupSecurityError("Null bytes forbidden in archive entry name")

                    if norm_name in seen_members:
                        raise BackupValidationError(f"Duplicate archive member detected: {member.filename}")
                    seen_members.add(norm_name)

                    target_path = Path(norm_name)
                    if target_path.is_absolute() or ".." in target_path.parts:
                        raise BackupSecurityError(f"Illegal path traversal detected in archive: {member.filename}")

                    # Reject symlink archive entries to prevent symlink injection
                    mode = member.external_attr >> 16
                    if mode and stat.S_ISLNK(mode):
                        raise BackupSecurityError(f"Symlink entries inside backup archive are forbidden: {member.filename}")

                # 3. Deep Verification: Verify internal file hashes and DB integrity
                if deep_verify:
                    if not manifest_data or "files" not in manifest_data:
                        raise BackupValidationError("Manifest metadata missing or incomplete for deep verification")

                    for entry in manifest_data["files"]:
                        arc_entry = entry.get("path")
                        expected_fhash = entry.get("sha256")
                        try:
                            with zf.open(arc_entry) as f:
                                hasher = hashlib.sha256()
                                entry_bytes = 0
                                while chunk := f.read(65536):
                                    entry_bytes += len(chunk)
                                    if entry_bytes > self.MAX_UNCOMPRESSED_ARCHIVE_SIZE:
                                        raise BackupSecurityError(
                                            f"Archive entry '{arc_entry}' exceeded max uncompressed byte cap."
                                        )
                                    hasher.update(chunk)
                                calc_fhash = hasher.hexdigest()
                                if expected_fhash and calc_fhash != expected_fhash:
                                    raise BackupIntegrityError(
                                        f"File integrity mismatch in archive for {arc_entry}! Expected {expected_fhash}, got {calc_fhash}"
                                    )
                        except KeyError:
                            raise BackupIntegrityError(f"Manifest lists missing file in archive: {arc_entry}")

                # 4. Deep DB Integrity Verification inside archive
                if deep_verify and "database/reconx.db" in [z.filename for z in zf.infolist()]:
                    with tempfile.TemporaryDirectory() as tmp_verify_dir:
                        tmp_db = Path(tmp_verify_dir) / "verify_reconx.db"
                        with zf.open("database/reconx.db") as src, open(tmp_db, "wb") as dst:
                            db_bytes = 0
                            while chunk := src.read(65536):
                                db_bytes += len(chunk)
                                if db_bytes > self.MAX_UNCOMPRESSED_ARCHIVE_SIZE:
                                    raise BackupSecurityError(
                                        f"Decompressed database exceeds safety limit ({self.MAX_UNCOMPRESSED_ARCHIVE_SIZE} bytes)"
                                    )
                                dst.write(chunk)
                        SQLiteBackupEngine.verify_database_integrity(tmp_db)

        except zipfile.BadZipFile as e:
            raise BackupValidationError(f"Invalid or corrupted zip archive: {e}") from e

        return True

    def check_restoration_readiness(self, archive_path: str | Path) -> Dict[str, Any]:
        """Pre-flight audit checking archive integrity, disk space, and schema compatibility before restore."""
        path = Path(archive_path)
        if not path.is_absolute():
            path = self.backup_dir / path if (self.backup_dir / path).exists() else self.base_dir / path

        issues: List[str] = []
        if not path.exists():
            return {"is_ready": False, "issues": [f"Archive does not exist: {path}"]}

        manifest_path = path.parent / f"{path.stem}_manifest.json"
        manifest_data = {}
        if manifest_path.exists():
            try:
                with open(manifest_path, "r", encoding="utf-8") as mf:
                    manifest_data = json.load(mf)
            except Exception as e:
                issues.append(f"Unreadable manifest: {e}")

        # Check archive verification
        try:
            self.verify_backup(path, deep_verify=True)
        except Exception as e:
            issues.append(f"Integrity check failed: {e}")

        # Check available disk space (require at least 2x archive size)
        archive_size = path.stat().st_size
        try:
            stat_vfs = os.statvfs(self.base_dir)
            avail_bytes = stat_vfs.f_bavail * stat_vfs.f_frsize
            required_bytes = archive_size * 2
            if avail_bytes < required_bytes:
                issues.append(f"Insufficient disk space: {avail_bytes} available, {required_bytes} required")
        except Exception:
            pass

        return {
            "is_ready": len(issues) == 0,
            "archive_path": str(path),
            "archive_size_bytes": archive_size,
            "issues": issues,
            "manifest": manifest_data,
            "database_included": "database" in manifest_data.get("categories", {}),
        }

    def restore_backup(
        self,
        archive_path: str | Path,
        target_dir: Path | str | None = None,
        restore_db: bool = False,
        restore_evidence: bool = True,
    ) -> Dict[str, Any]:
        """Safely restores a backup archive using staged unpacking and automatic rollback protection."""
        path = Path(archive_path)
        if not path.is_absolute():
            path = self.backup_dir / path if (self.backup_dir / path).exists() else self.base_dir / path

        if not path.exists():
            raise BackupError(f"Backup archive does not exist: {path}")

        # 1. Pre-restoration verification
        self.verify_backup(path, deep_verify=True)

        dest_base = Path(target_dir).resolve() if target_dir else self.base_dir
        dest_base.mkdir(parents=True, exist_ok=True)

        # 2. Stage files in temporary staging directory before touching target
        stage_id = uuid.uuid4().hex[:8]
        staging_dir = dest_base / "var" / "backups" / f".staging_{stage_id}"
        staging_dir.mkdir(parents=True, exist_ok=True)

        # Rollback directory in case atomic swap fails
        rollback_dir = dest_base / "var" / "backups" / f".rollback_{stage_id}"

        restored_files: List[str] = []
        files_to_restore: List[Tuple[str, Path]] = []  # (archive_name, target_out_path)
        pre_existing_files: Set[Path] = set()
        swapped_files: List[Path] = []

        try:
            with zipfile.ZipFile(path, "r") as zf:
                for member in zf.infolist():
                    # Zip slip / Path traversal guard
                    target_path = Path(os.path.normpath(member.filename))
                    if target_path.is_absolute() or ".." in target_path.parts:
                        raise BackupSecurityError(f"Illegal path traversal detected in archive: {member.filename}")

                    # Workspace files
                    if member.filename.startswith("workspace/"):
                        rel_sub = member.filename[len("workspace/"):]
                        if not rel_sub or rel_sub.endswith("/"):
                            continue
                        ws_dest = dest_base / "workspaces" / self.workspace / rel_sub
                        files_to_restore.append((member.filename, ws_dest))

                    # Database file
                    elif restore_db and member.filename == "database/reconx.db":
                        db_dest = dest_base / "reconx.db"
                        files_to_restore.append((member.filename, db_dest))

                    # Evidence logs
                    elif restore_evidence and member.filename.startswith("evidence/"):
                        rel_sub = member.filename[len("evidence/"):]
                        if not rel_sub or rel_sub.endswith("/"):
                            continue
                        ev_dest = dest_base / "var" / "evidence" / rel_sub
                        files_to_restore.append((member.filename, ev_dest))

                    # Finding evidence
                    elif restore_evidence and member.filename.startswith("data_evidence/"):
                        rel_sub = member.filename[len("data_evidence/"):]
                        if not rel_sub or rel_sub.endswith("/"):
                            continue
                        dev_dest = dest_base / "data" / "evidence" / rel_sub
                        files_to_restore.append((member.filename, dev_dest))

                    # Reports / exports
                    elif restore_evidence and member.filename.startswith("exports/"):
                        rel_sub = member.filename[len("exports/"):]
                        if not rel_sub or rel_sub.endswith("/"):
                            continue
                        exp_dest = dest_base / "var" / "exports" / rel_sub
                        files_to_restore.append((member.filename, exp_dest))

                    # Ledgers
                    elif member.filename.startswith("ledgers/"):
                        rel_sub = member.filename[len("ledgers/"):]
                        if not rel_sub or rel_sub.endswith("/"):
                            continue
                        ledg_dest = dest_base / "data" / rel_sub
                        files_to_restore.append((member.filename, ledg_dest))

                # Check available destination disk space before staging extraction begins
                try:
                    stat_vfs = os.statvfs(dest_base)
                    avail_bytes = stat_vfs.f_bavail * stat_vfs.f_frsize
                    total_uncompressed = sum(
                        zf.getinfo(arcname).file_size for arcname, _ in files_to_restore
                    )
                    # Require at least 2.5x uncompressed bytes (staging + target + rollback) plus 10 MB margin
                    required_bytes = int(total_uncompressed * 2.5) + (10 * 1024 * 1024)
                    if avail_bytes < required_bytes:
                        raise BackupValidationError(
                            f"Insufficient disk space on target filesystem: {avail_bytes} bytes available, "
                            f"{required_bytes} bytes required for safe staged extraction."
                        )
                except OSError:
                    pass

                # Extract all files into staging directory with streaming chunk limits
                total_extracted_bytes = 0
                for arcname, dest_p in files_to_restore:
                    rel_to_base = os.path.relpath(dest_p, dest_base)
                    staged_file = staging_dir / rel_to_base
                    staged_file.parent.mkdir(parents=True, exist_ok=True)
                    zinfo = zf.getinfo(arcname)
                    member_extracted = 0
                    with zf.open(arcname) as src, open(staged_file, "wb") as dst:
                        while chunk := src.read(65536):
                            member_extracted += len(chunk)
                            total_extracted_bytes += len(chunk)
                            if member_extracted > zinfo.file_size:
                                raise BackupSecurityError(
                                    f"Streaming extraction limit exceeded for member '{arcname}': "
                                    f"decompressed {member_extracted} bytes exceeds declared size {zinfo.file_size} bytes."
                                )
                            if total_extracted_bytes > self.MAX_UNCOMPRESSED_ARCHIVE_SIZE:
                                raise BackupSecurityError(
                                    f"Total streaming extraction limit exceeded safety cap ({self.MAX_UNCOMPRESSED_ARCHIVE_SIZE} bytes)."
                                )
                            dst.write(chunk)

            # If restoring database, verify integrity in staging before touching live DB
            staged_db = staging_dir / "reconx.db"
            if restore_db and staged_db.exists():
                SQLiteBackupEngine.verify_database_integrity(staged_db)

            # 3. Create rollback backup of existing live files being replaced
            rollback_dir.mkdir(parents=True, exist_ok=True)
            pre_existing_files: Set[Path] = set()
            for arcname, dest_p in files_to_restore:
                if dest_p.exists():
                    pre_existing_files.add(dest_p)
                    rel_to_base = os.path.relpath(dest_p, dest_base)
                    rb_file = rollback_dir / rel_to_base
                    rb_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(dest_p, rb_file)

            swapped_files: List[Path] = []

            # 4. Atomic file swap from staging to live
            for arcname, dest_p in files_to_restore:
                rel_to_base = os.path.relpath(dest_p, dest_base)
                staged_file = staging_dir / rel_to_base
                dest_p.parent.mkdir(parents=True, exist_ok=True)
                
                # Checkpoint live DB if replacing reconx.db
                if dest_p.name == "reconx.db":
                    if dest_p.exists():
                        try:
                            with sqlite3.connect(f"file:{dest_p.resolve()}", uri=True, timeout=5.0) as conn:
                                conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                        except Exception:
                            pass
                    wal_file = dest_p.parent / f"{dest_p.name}-wal"
                    shm_file = dest_p.parent / f"{dest_p.name}-shm"
                    if wal_file.exists():
                        try:
                            wal_file.unlink()
                        except OSError:
                            pass
                    if shm_file.exists():
                        try:
                            shm_file.unlink()
                        except OSError:
                            pass

                shutil.copy2(staged_file, dest_p)
                swapped_files.append(dest_p)
                
                # Preserve 0o600 permissions for evidence files
                if "evidence" in str(dest_p):
                    try:
                        os.chmod(dest_p, 0o600)
                    except OSError:
                        pass
                restored_files.append(str(dest_p))

            # 5. Post-restoration verification: Verify live restored database integrity
            if restore_db and (dest_base / "reconx.db").exists():
                SQLiteBackupEngine.verify_database_integrity(dest_base / "reconx.db")
                # Clean up any empty WAL/SHM artifacts left by read-only integrity check connection
                wal_clean = dest_base / "reconx.db-wal"
                shm_clean = dest_base / "reconx.db-shm"
                if wal_clean.exists() and wal_clean.stat().st_size == 0:
                    try:
                        wal_clean.unlink()
                    except OSError:
                        pass
                if shm_clean.exists() and shm_clean.stat().st_size == 0:
                    try:
                        shm_clean.unlink()
                    except OSError:
                        pass

            # 6. Record restore event in restoration history ledger
            history_ledger = dest_base / "data" / "restoration_history.json"
            history_ledger.parent.mkdir(parents=True, exist_ok=True)
            history_records = []
            if history_ledger.exists():
                try:
                    with open(history_ledger, "r", encoding="utf-8") as hf:
                        history_records = json.load(hf)
                except Exception:
                    history_records = []

            history_entry = {
                "restore_id": f"RST-{stage_id}",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "archive_path": str(path),
                "archive_sha256": self._compute_sha256(path),
                "restored_files_count": len(restored_files),
                "database_restored": restore_db,
                "status": "SUCCESS",
            }
            history_records.append(history_entry)
            with open(history_ledger, "w", encoding="utf-8") as hf:
                json.dump(history_records, hf, indent=2)

            return {
                "status": "RESTORED",
                "success": True,
                "archive": str(path),
                "restored_files_count": len(restored_files),
                "restored_files": restored_files,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "database_restored": restore_db,
            }

        except (BackupSecurityError, BackupValidationError, BackupIntegrityError) as e:
            logger.error(f"Restoration aborted: {e}")
            self._execute_strict_rollback(dest_base, rollback_dir, pre_existing_files, swapped_files)
            raise
        except Exception as e:
            logger.error(f"Restoration failed, rolling back: {e}")
            self._execute_strict_rollback(dest_base, rollback_dir, pre_existing_files, swapped_files)
            raise BackupRestorationError(f"Restoration failed and was safely rolled back: {e}") from e

        finally:
            # Clean up staging and rollback directories
            if staging_dir.exists():
                shutil.rmtree(staging_dir, ignore_errors=True)
            if rollback_dir.exists():
                shutil.rmtree(rollback_dir, ignore_errors=True)

    def _execute_strict_rollback(
        self,
        dest_base: Path,
        rollback_dir: Path,
        pre_existing_files: Set[Path],
        swapped_files: List[Path],
    ) -> None:
        """Executes strict all-or-nothing rollback: deletes newly added files and restores replaced files."""
        # 1. Unlink files that were newly created during the failed restore (did not exist before)
        for sw in swapped_files:
            if sw not in pre_existing_files and sw.exists():
                try:
                    sw.unlink()
                except OSError:
                    pass

        # 2. Restore all pre-existing files from rollback staging
        if rollback_dir.exists():
            for root, _, files in os.walk(rollback_dir):
                for file in files:
                    rb_file = Path(root) / file
                    rel = os.path.relpath(rb_file, rollback_dir)
                    live_target = dest_base / rel
                    try:
                        live_target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(rb_file, live_target)
                    except Exception as rbe:
                        logger.error(f"Rollback error on {live_target}: {rbe}")

    def list_backups(self) -> List[Dict[str, Any]]:
        """List all available backup archives with their manifest metadata and integrity status."""
        backups = []
        if not self.backup_dir.exists():
            return backups

        for zf_path in sorted(self.backup_dir.glob("*.zip"), reverse=True):
            if zf_path.name.startswith("."):
                continue
            manifest_path = zf_path.parent / f"{zf_path.stem}_manifest.json"
            meta: Dict[str, Any] = {
                "filename": zf_path.name,
                "path": str(zf_path),
                "size_bytes": zf_path.stat().st_size,
                "modified_at": datetime.fromtimestamp(zf_path.stat().st_mtime, timezone.utc).isoformat(),
                "has_manifest": manifest_path.exists(),
                "backup_id": zf_path.stem,
                "state": "UNKNOWN",
            }
            if manifest_path.exists():
                try:
                    with open(manifest_path, "r", encoding="utf-8") as mf:
                        m_data = json.load(mf)
                    meta["backup_id"] = m_data.get("backup_id", zf_path.stem)
                    meta["created_at"] = m_data.get("created_at")
                    meta["sha256"] = m_data.get("archive_sha256")
                    meta["file_count"] = m_data.get("file_count", 0)
                    meta["state"] = m_data.get("state", "STRUCTURALLY_VALID")
                    meta["categories"] = m_data.get("categories", {})
                    meta["database"] = m_data.get("database")
                except Exception:
                    meta["state"] = "CORRUPTED"
            backups.append(meta)

        return backups

    def apply_retention_policy(self, keep_verified_count: int = DEFAULT_RETENTION_COUNT) -> Dict[str, Any]:
        """Enforce backup retention while preserving the last known-good backup and all live evidence."""
        backups = self.list_backups()
        if len(backups) <= keep_verified_count:
            return {
                "deleted_count": 0,
                "retained_count": len(backups),
                "freed_bytes": 0,
                "deleted_backups": [],
            }

        # Identify verified backups in chronological order (newest first)
        verified_backups = [b for b in backups if b.get("state") == "INTEGRITY_VERIFIED"]
        if not verified_backups:
            # If no verified state explicitly stored, treat all backups with manifest as candidates
            verified_backups = backups

        # INVARIANT: Never delete the last known-good backup
        # Retain top `keep_verified_count` newest backups
        to_keep = set(b["filename"] for b in verified_backups[:max(1, keep_verified_count)])
        
        # Always protect the single newest backup under all circumstances
        if verified_backups:
            to_keep.add(verified_backups[0]["filename"])

        deleted_backups: List[str] = []
        freed_bytes = 0

        for b in backups:
            fn = b["filename"]
            if fn not in to_keep:
                archive_p = Path(b["path"])
                manifest_p = archive_p.parent / f"{archive_p.stem}_manifest.json"
                try:
                    b_size = archive_p.stat().st_size
                    archive_p.unlink()
                    freed_bytes += b_size
                    if manifest_p.exists():
                        manifest_p.unlink()
                    deleted_backups.append(fn)
                except Exception as e:
                    logger.warning(f"Could not delete expired backup {fn}: {e}")

        return {
            "deleted_count": len(deleted_backups),
            "retained_count": len(backups) - len(deleted_backups),
            "freed_bytes": freed_bytes,
            "deleted_backups": deleted_backups,
        }
