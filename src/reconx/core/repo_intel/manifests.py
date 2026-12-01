"""
ReconX Stage 47 — Universal Package Manifest & Lockfile Parser (18 Formats, Ecosystem-Isolated).

Parses declared manifests and resolved lockfiles across Node/npm/pnpm/yarn, Python/PyPI/Poetry/Pipenv,
Rust/Cargo, Go Modules, Java/Maven/Gradle, RubyGems/Bundler, and PHP/Composer cleanly without arbitrary code execution.
"""

from __future__ import annotations

import json
import os
import re
import tomllib
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.repo_intel.models import (
    DependencyCategory,
    DependencyRecord,
    DependencyState,
    Ecosystem,
    PackageManifestRecord,
)
from reconx.core.repo_intel.normalizer import normalize_repository_reference
from reconx.core.repo_intel.security import SafePathAndArchiveGuard

SUPPORTED_MANIFEST_FORMATS: Tuple[str, ...] = (
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "requirements.txt",
    "pyproject.toml",
    "Pipfile.lock",
    "poetry.lock",
    "Cargo.toml",
    "Cargo.lock",
    "go.mod",
    "go.sum",
    "pom.xml",
    "build.gradle",
    "Gemfile",
    "Gemfile.lock",
    "composer.json",
    "composer.lock",
)


def detect_manifest_format(source_url_or_name: str) -> Optional[str]:
    low = (source_url_or_name or "").split("?")[0].split("#")[0].strip().lower()
    base = os.path.basename(low)
    exact_map = {f.lower(): f for f in SUPPORTED_MANIFEST_FORMATS}
    if base in exact_map:
        return exact_map[base]
    if base in ("build.gradle.kts", "settings.gradle"):
        return "build.gradle"
    if base.startswith("requirements") and base.endswith(".txt"):
        return "requirements.txt"
    return None


def _dep(
    *,
    eco: Ecosystem,
    name: str,
    constraint: Optional[str] = None,
    resolved: Optional[str] = None,
    state: DependencyState = DependencyState.DECLARED,
    category: DependencyCategory = DependencyCategory.RUNTIME,
    is_direct: bool = True,
    license_spdx: Optional[str] = None,
    source_repo_url: Optional[str] = None,
    workspace_id: str = "default",
    target_scope: str = "default",
) -> DependencyRecord:
    reg_url = {
        Ecosystem.NPM: f"https://www.npmjs.com/package/{name}",
        Ecosystem.PYPI: f"https://pypi.org/project/{name}/",
        Ecosystem.CARGO: f"https://crates.io/crates/{name}",
        Ecosystem.GO: f"https://pkg.go.dev/{name}",
        Ecosystem.MAVEN: f"https://central.sonatype.com/artifact/{name.replace(':', '/')}",
        Ecosystem.GRADLE: f"https://central.sonatype.com/artifact/{name.replace(':', '/')}",
        Ecosystem.RUBYGEMS: f"https://rubygems.org/gems/{name}",
        Ecosystem.COMPOSER: f"https://packagist.org/packages/{name}",
    }.get(eco)
    return DependencyRecord(
        workspace_id=workspace_id,
        target_scope=target_scope,
        ecosystem=eco,
        package_name=name.strip(),
        version_constraint=constraint,
        resolved_version=resolved,
        dependency_state=state,
        dependency_category=category,
        is_direct=is_direct,
        license_spdx=license_spdx,
        source_repo_url=source_repo_url,
        registry_url=reg_url,
    )


def _extract_repo_field(val: Any) -> Optional[str]:
    if isinstance(val, str):
        norm = normalize_repository_reference(val)
        return norm.canonical_url if norm else val.strip()
    if isinstance(val, dict) and isinstance(val.get("url"), str):
        norm = normalize_repository_reference(val["url"])
        return norm.canonical_url if norm else val["url"].strip()
    return None


def parse_manifest_content(
    *,
    source_url: str,
    content: str,
    manifest_format: Optional[str] = None,
    workspace_id: str = "default",
    target_scope: str = "default",
    max_manifest_bytes: int = 2097152,
    max_dependency_rows: int = 5000,
) -> Optional[PackageManifestRecord]:
    """Parse any of the 18 manifest/lockfile formats safely with graceful malformed-input recovery."""
    fmt = manifest_format or detect_manifest_format(source_url)
    if not fmt:
        return None
    SafePathAndArchiveGuard.check_payload_size(content, max_manifest_bytes, label=f"Manifest {fmt}")

    deps: List[DependencyRecord] = []
    warnings: List[str] = []
    repo_url: Optional[str] = None
    license_spdx: Optional[str] = None
    summary: Dict[str, Any] = {}
    is_lockfile = False
    eco = Ecosystem.NPM
    pkg_mgr = "npm"

    try:
        if fmt == "package.json":
            eco, pkg_mgr = Ecosystem.NPM, "npm"
            data = json.loads(content)
            if not isinstance(data, dict):
                raise ValueError("package.json root must be JSON object.")
            repo_url = _extract_repo_field(data.get("repository")) or _extract_repo_field(data.get("homepage"))
            lic = data.get("license")
            license_spdx = lic.get("type") if isinstance(lic, dict) else (str(lic) if isinstance(lic, str) else None)
            summary = {"name": data.get("name"), "version": data.get("version"), "private": bool(data.get("private", False))}
            sections = [
                ("dependencies", DependencyCategory.RUNTIME),
                ("devDependencies", DependencyCategory.DEVELOPMENT),
                ("peerDependencies", DependencyCategory.PEER),
                ("optionalDependencies", DependencyCategory.OPTIONAL),
            ]
            for sec, cat in sections:
                sec_map = data.get(sec)
                if isinstance(sec_map, dict):
                    for k, v in sec_map.items():
                        deps.append(_dep(eco=eco, name=str(k), constraint=str(v), state=DependencyState.DECLARED, category=cat, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "package-lock.json":
            eco, pkg_mgr, is_lockfile = Ecosystem.NPM, "npm", True
            data = json.loads(content)
            if not isinstance(data, dict):
                raise ValueError("package-lock.json root must be JSON object.")
            summary = {"name": data.get("name"), "lockfileVersion": data.get("lockfileVersion")}
            packages = data.get("packages")
            if isinstance(packages, dict):
                for pkg_path, meta in packages.items():
                    if not isinstance(meta, dict):
                        continue
                    if pkg_path == "":
                        lic = meta.get("license")
                        license_spdx = str(lic) if isinstance(lic, str) else None
                        continue
                    clean_name = pkg_path.split("node_modules/")[-1]
                    if clean_name:
                        deps.append(_dep(
                            eco=eco,
                            name=clean_name,
                            resolved=str(meta.get("version")) if meta.get("version") else None,
                            state=DependencyState.LOCKED,
                            category=DependencyCategory.DEVELOPMENT if meta.get("dev") else DependencyCategory.RUNTIME,
                            is_direct=("node_modules/" not in pkg_path[:-len(clean_name)].rstrip("/")),
                            license_spdx=str(meta.get("license")) if isinstance(meta.get("license"), str) else None,
                            workspace_id=workspace_id,
                            target_scope=target_scope,
                        ))
            elif isinstance(data.get("dependencies"), dict):
                for k, meta in data["dependencies"].items():
                    if isinstance(meta, dict):
                        deps.append(_dep(
                            eco=eco,
                            name=str(k),
                            resolved=str(meta.get("version")) if meta.get("version") else None,
                            state=DependencyState.LOCKED,
                            category=DependencyCategory.DEVELOPMENT if meta.get("dev") else DependencyCategory.RUNTIME,
                            workspace_id=workspace_id,
                            target_scope=target_scope,
                        ))

        elif fmt == "pnpm-lock.yaml":
            eco, pkg_mgr, is_lockfile = Ecosystem.NPM, "pnpm", True
            cur_sec = ""
            seen_pnpm: set[Tuple[str, str]] = set()
            for raw_line in content.splitlines():
                line = raw_line.rstrip()
                if not line or line.lstrip().startswith("#"):
                    continue
                if not line.startswith(" ") and line.endswith(":"):
                    cur_sec = line[:-1].strip()
                    continue
                if cur_sec in ("packages", "snapshots"):
                    m = re.match(r"^\s{2,4}['\"]?/?((?:@[^/@:\s]+/)?[^/@:(\s]+)[@/]([0-9A-Za-z._-]+)", line)
                    if m and (m.group(1), m.group(2)) not in seen_pnpm:
                        seen_pnpm.add((m.group(1), m.group(2)))
                        deps.append(_dep(eco=eco, name=m.group(1), resolved=m.group(2), state=DependencyState.LOCKED, is_direct=False, workspace_id=workspace_id, target_scope=target_scope))
                elif cur_sec in ("dependencies", "devDependencies", "importers"):
                    m2 = re.match(r"^\s{4,8}['\"]?((?:@[^/:\s]+/)?[^:\s'\"]+)['\"]?\s*:\s*['\"]?([^'\"\s]+)", line)
                    if m2 and m2.group(1) not in ("specifier", "version"):
                        deps.append(_dep(eco=eco, name=m2.group(1), constraint=m2.group(2), state=DependencyState.LOCKED, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "yarn.lock":
            eco, pkg_mgr, is_lockfile = Ecosystem.NPM, "yarn", True
            cur_pkgs: List[Tuple[str, str]] = []
            seen_yarn: set[Tuple[str, str]] = set()
            for raw_line in content.splitlines():
                if not raw_line.strip() or raw_line.lstrip().startswith("#"):
                    continue
                if not raw_line.startswith(" ") and raw_line.rstrip().endswith(":"):
                    cur_pkgs = []
                    header = raw_line.rstrip()[:-1].strip()
                    for part in header.split(","):
                        tok = part.strip().strip("\"'")
                        idx = tok.rfind("@")
                        if idx > 0:
                            cur_pkgs.append((tok[:idx], tok[idx + 1 :]))
                elif cur_pkgs:
                    vm = re.match(r"^\s+version(?:\s+|\s*:\s*)['\"]([^'\"]+)['\"]", raw_line)
                    if vm:
                        res_v = vm.group(1)
                        for p_name, p_con in cur_pkgs:
                            if (p_name, res_v) not in seen_yarn:
                                seen_yarn.add((p_name, res_v))
                                deps.append(_dep(eco=eco, name=p_name, constraint=p_con, resolved=res_v, state=DependencyState.LOCKED, workspace_id=workspace_id, target_scope=target_scope))
                        cur_pkgs = []

        elif fmt == "requirements.txt":
            eco, pkg_mgr = Ecosystem.PYPI, "pip"
            for raw_line in content.splitlines():
                line = raw_line.split("#", 1)[0].strip()
                if not line or line.startswith(("-", "--")):
                    continue
                line = line.split(";", 1)[0].strip()
                m = re.match(r"^([A-Za-z0-9._-]+)(?:\[[^\]]+\])?\s*(==|~=|>=|<=|!=|<|>)?\s*(.*)$", line)
                if m:
                    pname = m.group(1).lower()
                    op_s = m.group(2) or ""
                    ver = m.group(3).strip()
                    is_pinned = op_s == "==" and bool(ver)
                    if is_pinned:
                        is_lockfile = False
                    deps.append(_dep(
                        eco=eco,
                        name=pname,
                        constraint=f"{op_s}{ver}".strip() or None,
                        resolved=ver if is_pinned else None,
                        state=DependencyState.LOCKED if is_pinned else DependencyState.DECLARED,
                        workspace_id=workspace_id,
                        target_scope=target_scope,
                    ))

        elif fmt == "pyproject.toml":
            eco, pkg_mgr = Ecosystem.PYPI, "pip/poetry"
            data = tomllib.loads(content)
            proj = data.get("project") if isinstance(data.get("project"), dict) else {}
            urls = proj.get("urls") if isinstance(proj.get("urls"), dict) else {}
            repo_url = _extract_repo_field(urls.get("Repository") or urls.get("Source") or urls.get("Homepage"))
            lic = proj.get("license")
            license_spdx = lic.get("text") if isinstance(lic, dict) else (str(lic) if isinstance(lic, str) else None)
            for req in proj.get("dependencies", []) or []:
                m = re.match(r"^([A-Za-z0-9._-]+)(?:\[[^\]]+\])?\s*(.*)$", str(req).strip())
                if m:
                    deps.append(_dep(eco=eco, name=m.group(1).lower(), constraint=m.group(2).strip() or None, state=DependencyState.DECLARED, workspace_id=workspace_id, target_scope=target_scope))
            opt = proj.get("optional-dependencies")
            if isinstance(opt, dict):
                for _grp, items in opt.items():
                    for req in items or []:
                        m = re.match(r"^([A-Za-z0-9._-]+)(?:\[[^\]]+\])?\s*(.*)$", str(req).strip())
                        if m:
                            deps.append(_dep(eco=eco, name=m.group(1).lower(), constraint=m.group(2).strip() or None, state=DependencyState.DECLARED, category=DependencyCategory.OPTIONAL, workspace_id=workspace_id, target_scope=target_scope))
            poetry = ((data.get("tool") or {}).get("poetry") or {})
            if isinstance(poetry, dict):
                repo_url = repo_url or _extract_repo_field(poetry.get("repository"))
                p_deps = poetry.get("dependencies")
                if isinstance(p_deps, dict):
                    for k, v in p_deps.items():
                        if str(k).lower() == "python":
                            continue
                        con = v.get("version") if isinstance(v, dict) else str(v)
                        deps.append(_dep(eco=eco, name=str(k).lower(), constraint=con, state=DependencyState.DECLARED, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "Pipfile.lock":
            eco, pkg_mgr, is_lockfile = Ecosystem.PYPI, "pipenv", True
            data = json.loads(content)
            for sec, cat in (("default", DependencyCategory.RUNTIME), ("develop", DependencyCategory.DEVELOPMENT)):
                sec_map = data.get(sec)
                if isinstance(sec_map, dict):
                    for k, meta in sec_map.items():
                        ver = meta.get("version", "").lstrip("=") if isinstance(meta, dict) else None
                        deps.append(_dep(eco=eco, name=str(k).lower(), resolved=ver or None, state=DependencyState.LOCKED, category=cat, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "poetry.lock":
            eco, pkg_mgr, is_lockfile = Ecosystem.PYPI, "poetry", True
            data = tomllib.loads(content)
            for pkg in data.get("package", []) or []:
                if isinstance(pkg, dict) and pkg.get("name"):
                    cat = DependencyCategory.DEVELOPMENT if pkg.get("category") == "dev" else DependencyCategory.RUNTIME
                    deps.append(_dep(eco=eco, name=str(pkg["name"]).lower(), resolved=str(pkg.get("version") or ""), state=DependencyState.LOCKED, category=cat, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "Cargo.toml":
            eco, pkg_mgr = Ecosystem.CARGO, "cargo"
            data = tomllib.loads(content)
            pkg = data.get("package") if isinstance(data.get("package"), dict) else {}
            repo_url = _extract_repo_field(pkg.get("repository"))
            license_spdx = str(pkg.get("license")) if pkg.get("license") else None
            for sec, cat in (("dependencies", DependencyCategory.RUNTIME), ("dev-dependencies", DependencyCategory.DEVELOPMENT), ("build-dependencies", DependencyCategory.BUILD)):
                smap = data.get(sec)
                if isinstance(smap, dict):
                    for k, v in smap.items():
                        con = v.get("version") if isinstance(v, dict) else str(v)
                        deps.append(_dep(eco=eco, name=str(k), constraint=con, state=DependencyState.DECLARED, category=cat, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "Cargo.lock":
            eco, pkg_mgr, is_lockfile = Ecosystem.CARGO, "cargo", True
            data = tomllib.loads(content)
            for pkg in data.get("package", []) or []:
                if isinstance(pkg, dict) and pkg.get("name"):
                    deps.append(_dep(eco=eco, name=str(pkg["name"]), resolved=str(pkg.get("version") or ""), state=DependencyState.LOCKED, source_repo_url=_extract_repo_field(pkg.get("source")), workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "go.mod":
            eco, pkg_mgr = Ecosystem.GO, "go"
            in_require = False
            for raw_line in content.splitlines():
                line = raw_line.split("//", 1)[0].strip()
                if not line:
                    continue
                if line.startswith("module "):
                    mod = line.split(None, 1)[1].strip()
                    summary["module"] = mod
                    repo_url = _extract_repo_field(f"https://{mod}")
                elif line == "require (" or line.startswith("require ("):
                    in_require = True
                elif in_require and line == ")":
                    in_require = False
                elif line.startswith("require "):
                    parts = line.split()
                    if len(parts) >= 3:
                        deps.append(_dep(eco=eco, name=parts[1], constraint=parts[2], resolved=parts[2], state=DependencyState.DECLARED, workspace_id=workspace_id, target_scope=target_scope))
                elif in_require:
                    parts = line.split()
                    if len(parts) >= 2:
                        indirect = "// indirect" in raw_line
                        deps.append(_dep(eco=eco, name=parts[0], constraint=parts[1], resolved=parts[1], state=DependencyState.DECLARED, is_direct=not indirect, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "go.sum":
            eco, pkg_mgr, is_lockfile = Ecosystem.GO, "go", True
            seen_go: set[Tuple[str, str]] = set()
            for raw_line in content.splitlines():
                parts = raw_line.strip().split()
                if len(parts) >= 2:
                    mod = parts[0]
                    ver = parts[1].removesuffix("/go.mod")
                    if (mod, ver) not in seen_go:
                        seen_go.add((mod, ver))
                        deps.append(_dep(eco=eco, name=mod, resolved=ver, state=DependencyState.LOCKED, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "pom.xml":
            eco, pkg_mgr = Ecosystem.MAVEN, "maven"
            if "<!ENTITY" in content or "<!DOCTYPE" in content:
                raise ValueError("Unsafe XML DTD/ENTITY rejected by Stage 47 XXE guard.")
            root = ET.fromstring(content)
            ns_match = re.match(r"\{([^}]+)\}", root.tag)
            ns = f"{{{ns_match.group(1)}}}" if ns_match else ""
            scm = root.find(f"{ns}scm/{ns}url")
            if scm is not None and scm.text:
                repo_url = _extract_repo_field(scm.text)
            lic = root.find(f"{ns}licenses/{ns}license/{ns}name")
            if lic is not None and lic.text:
                license_spdx = lic.text.strip()
            for dep_el in root.findall(f".//{ns}dependency"):
                gid = (dep_el.findtext(f"{ns}groupId") or "").strip()
                aid = (dep_el.findtext(f"{ns}artifactId") or "").strip()
                ver = (dep_el.findtext(f"{ns}version") or "").strip() or None
                scope = (dep_el.findtext(f"{ns}scope") or "compile").strip().lower()
                if gid and aid:
                    cat = DependencyCategory.DEVELOPMENT if scope == "test" else DependencyCategory.RUNTIME
                    deps.append(_dep(eco=eco, name=f"{gid}:{aid}", constraint=ver, state=DependencyState.DECLARED, category=cat, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "build.gradle":
            eco, pkg_mgr = Ecosystem.GRADLE, "gradle"
            for m in re.finditer(r"\b(implementation|api|compileOnly|runtimeOnly|testImplementation|annotationProcessor)\s*(?:\(\s*)?['\"]([^:'\"\s]+:[^:'\"\s]+)(?::([^'\"\s]+))?['\"]", content):
                cfg, pkg_coord, ver = m.group(1), m.group(2), m.group(3)
                cat = DependencyCategory.DEVELOPMENT if cfg.startswith("test") else (DependencyCategory.BUILD if cfg == "annotationProcessor" else DependencyCategory.RUNTIME)
                deps.append(_dep(eco=eco, name=pkg_coord, constraint=ver, state=DependencyState.DECLARED, category=cat, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "Gemfile":
            eco, pkg_mgr = Ecosystem.RUBYGEMS, "bundler"
            for raw_line in content.splitlines():
                line = raw_line.split("#", 1)[0].strip()
                m = re.match(r"^gem\s+['\"]([^'\"]+)['\"](?:\s*,\s*['\"]([^'\"]+)['\"])?", line)
                if m:
                    deps.append(_dep(eco=eco, name=m.group(1), constraint=m.group(2), state=DependencyState.DECLARED, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "Gemfile.lock":
            eco, pkg_mgr, is_lockfile = Ecosystem.RUBYGEMS, "bundler", True
            in_specs = False
            for raw_line in content.splitlines():
                if raw_line.strip() == "specs:":
                    in_specs = True
                    continue
                if in_specs and not raw_line.startswith(" "):
                    in_specs = False
                if in_specs:
                    m = re.match(r"^\s{4}([A-Za-z0-9._-]+)\s+\(([^)]+)\)", raw_line)
                    if m:
                        deps.append(_dep(eco=eco, name=m.group(1), resolved=m.group(2), state=DependencyState.LOCKED, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "composer.json":
            eco, pkg_mgr = Ecosystem.COMPOSER, "composer"
            data = json.loads(content)
            sup = data.get("support") if isinstance(data.get("support"), dict) else {}
            repo_url = _extract_repo_field(sup.get("source") or data.get("homepage"))
            lic = data.get("license")
            license_spdx = lic[0] if isinstance(lic, list) and lic else (str(lic) if isinstance(lic, str) else None)
            for sec, cat in (("require", DependencyCategory.RUNTIME), ("require-dev", DependencyCategory.DEVELOPMENT)):
                smap = data.get(sec)
                if isinstance(smap, dict):
                    for k, v in smap.items():
                        if str(k).lower() == "php" or str(k).startswith("ext-"):
                            continue
                        deps.append(_dep(eco=eco, name=str(k), constraint=str(v), state=DependencyState.DECLARED, category=cat, workspace_id=workspace_id, target_scope=target_scope))

        elif fmt == "composer.lock":
            eco, pkg_mgr, is_lockfile = Ecosystem.COMPOSER, "composer", True
            data = json.loads(content)
            for sec, cat in (("packages", DependencyCategory.RUNTIME), ("packages-dev", DependencyCategory.DEVELOPMENT)):
                for pkg in data.get(sec, []) or []:
                    if isinstance(pkg, dict) and pkg.get("name"):
                        deps.append(_dep(
                            eco=eco,
                            name=str(pkg["name"]),
                            resolved=str(pkg.get("version") or "").lstrip("v"),
                            state=DependencyState.LOCKED,
                            category=cat,
                            source_repo_url=_extract_repo_field((pkg.get("source") or {}).get("url") if isinstance(pkg.get("source"), dict) else None),
                            license_spdx=str(pkg["license"][0]) if isinstance(pkg.get("license"), list) and pkg["license"] else None,
                            workspace_id=workspace_id,
                            target_scope=target_scope,
                        ))

    except Exception as exc:
        warnings.append(f"Partial/malformed {fmt} parse recovered cleanly: {exc}")

    if len(deps) > max_dependency_rows:
        warnings.append(f"Dependency rows truncated to cap ({max_dependency_rows}).")
        deps = deps[:max_dependency_rows]

    manifest = PackageManifestRecord(
        workspace_id=workspace_id,
        target_scope=target_scope,
        source_url=source_url,
        manifest_format=fmt,
        package_manager=pkg_mgr,
        ecosystem=eco,
        is_lockfile=is_lockfile,
        declared_count=sum(1 for d in deps if d.dependency_state == DependencyState.DECLARED),
        locked_count=sum(1 for d in deps if d.dependency_state == DependencyState.LOCKED),
        repo_url_extracted=repo_url,
        license_spdx=license_spdx,
        raw_summary=summary,
        dependencies=deps,
        parse_warnings=warnings,
    )
    for d in manifest.dependencies:
        d.manifest_id = manifest.manifest_id
    return manifest
