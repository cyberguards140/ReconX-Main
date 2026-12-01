"""
ReconX Stage 47 — Multi-Platform Repository Reference Parser & Canonical Normalizer.

Supports GitHub (incl. raw.githubusercontent / api.github / gist), GitLab (incl. nested groups),
Bitbucket, Codeberg, SourceHut, and self-hosted Git URLs (`git+https://`, `git@host:org/repo.git`, `ssh://`).
Preserves distinctions between:
- repository_root vs branch vs tag vs commit SHA vs file_path vs release_page vs documentation_ref
- canonical upstream vs forked repository URLs (no blind collapsing of forks)
"""

from __future__ import annotations

import re
from typing import Iterable, List, Optional, Tuple
from urllib.parse import urlparse

from reconx.core.repo_intel.models import (
    NormalizedRepoURL,
    RepoPlatform,
    RepoReferenceType,
)

# Regex matching HTTP(S) / git+http(s) / ssh / SCP git repo references inside text, manifests, comments, HTML, JS
REPO_URL_TEXT_RE = re.compile(
    r"(?:git\+)?(?:https?|ssh|git)://[^\s'\"`<>()\[\]{}]+|git@[a-zA-Z0-9._-]+:[A-Za-z0-9._/-]+(?:\.git)?"
)

_KNOWN_HOSTS: dict[str, RepoPlatform] = {
    "github.com": RepoPlatform.GITHUB,
    "www.github.com": RepoPlatform.GITHUB,
    "api.github.com": RepoPlatform.GITHUB,
    "raw.githubusercontent.com": RepoPlatform.GITHUB,
    "gist.github.com": RepoPlatform.GITHUB,
    "gitlab.com": RepoPlatform.GITLAB,
    "www.gitlab.com": RepoPlatform.GITLAB,
    "bitbucket.org": RepoPlatform.BITBUCKET,
    "www.bitbucket.org": RepoPlatform.BITBUCKET,
    "api.bitbucket.org": RepoPlatform.BITBUCKET,
    "codeberg.org": RepoPlatform.CODEBERG,
    "git.sr.ht": RepoPlatform.SOURCEHUT,
}

_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,64}$")


def _strip_git_suffix(name: str) -> str:
    return name[:-4] if name.lower().endswith(".git") else name


def _clean_trailing_punct(url: str) -> str:
    return url.strip().rstrip(".,;:\"')]}<>")


def _convert_scp_or_git_url(raw: str) -> Tuple[str, str, List[str]]:
    """Convert `git@host:org/repo.git` or `git+https://...` into clean (host, path, segments)."""
    cleaned = _clean_trailing_punct(raw)
    if cleaned.startswith("git+"):
        cleaned = cleaned[4:]
    scp_m = re.match(r"^git@([a-zA-Z0-9._-]+):(.+)$", cleaned)
    if scp_m:
        host = scp_m.group(1).lower()
        path = scp_m.group(2).strip("/")
    else:
        parsed = urlparse(cleaned)
        host = (parsed.hostname or "").lower()
        path = (parsed.path or "").strip("/")
    segs = [s for s in path.split("/") if s]
    return host, path, segs


def _detect_platform(host: str, segs: List[str], custom_hosts: Optional[set[str]] = None) -> Optional[RepoPlatform]:
    if host in _KNOWN_HOSTS:
        return _KNOWN_HOSTS[host]
    if "gitlab" in host:
        return RepoPlatform.GITLAB
    if "gitea" in host or "forgejo" in host:
        return RepoPlatform.SELF_HOSTED_GIT
    if custom_hosts and host in custom_hosts:
        return RepoPlatform.SELF_HOSTED_GIT
    # Conservative self-hosted git indicators: `.git` suffix or explicit `/-/` GitLab markers
    if segs and (_clean_trailing_punct(segs[-1]).endswith(".git") or "-" in segs):
        return RepoPlatform.SELF_HOSTED_GIT
    return None


def normalize_repository_reference(
    raw_ref: str,
    *,
    custom_git_hosts: Optional[Iterable[str]] = None,
) -> Optional[NormalizedRepoURL]:
    """Parse and canonicalize a repository reference while keeping structural context intact."""
    if not raw_ref or len(raw_ref) > 2048:
        return None
    raw_clean = _clean_trailing_punct(raw_ref)
    custom_set = {h.strip().lower() for h in (custom_git_hosts or []) if h.strip()}
    host, _path, segs = _convert_scp_or_git_url(raw_clean)
    if not host or len(segs) < 2:
        return None

    platform = _detect_platform(host, segs, custom_set)
    if platform is None:
        return None

    ref_type = RepoReferenceType.REPOSITORY_ROOT
    branch_or_tag: Optional[str] = None
    commit_sha: Optional[str] = None
    subpath: Optional[str] = None
    notes = ""

    # 1. Special GitHub hosts
    if host == "raw.githubusercontent.com":
        # /<owner>/<repo>/<ref>/<path...> (or refs/heads/...)
        if len(segs) < 3:
            return None
        namespace = segs[0]
        repo_name = _strip_git_suffix(segs[1])
        if len(segs) >= 5 and segs[2] == "refs" and segs[3] in ("heads", "tags"):
            branch_or_tag = segs[4]
            rest = segs[5:]
            ref_type = RepoReferenceType.TAG_REFERENCE if segs[3] == "tags" else RepoReferenceType.FILE_PATH
        else:
            ref_tok = segs[2]
            rest = segs[3:]
            if _SHA_RE.match(ref_tok) and len(ref_tok) >= 7:
                commit_sha = ref_tok.lower()
                ref_type = RepoReferenceType.COMMIT_REFERENCE if not rest else RepoReferenceType.FILE_PATH
            else:
                branch_or_tag = ref_tok
                ref_type = RepoReferenceType.FILE_PATH if rest else RepoReferenceType.BRANCH_REFERENCE
        if rest:
            subpath = "/".join(rest)
        canonical_url = f"https://github.com/{namespace.lower()}/{repo_name.lower()}"
        norm_ref = f"{canonical_url}/blob/{commit_sha or branch_or_tag or 'HEAD'}" + (f"/{subpath}" if subpath else "")
        notes = "Normalized from raw.githubusercontent.com content reference."
        return NormalizedRepoURL(
            platform=RepoPlatform.GITHUB,
            namespace=namespace,
            repo_name=repo_name,
            canonical_url=canonical_url,
            original_reference=raw_clean,
            normalized_reference=norm_ref,
            reference_type=ref_type,
            branch_or_tag=branch_or_tag,
            commit_sha=commit_sha,
            subpath=subpath,
            host="github.com",
            preservation_notes=notes,
        )

    if host == "api.github.com":
        if len(segs) < 3 or segs[0] != "repos":
            return None
        namespace, repo_name = segs[1], _strip_git_suffix(segs[2])
        canonical_url = f"https://github.com/{namespace.lower()}/{repo_name.lower()}"
        sub_segs = segs[3:]
        if sub_segs and sub_segs[0] in ("commits", "git"):
            ref_type = RepoReferenceType.COMMIT_REFERENCE
            if len(sub_segs) > 1 and _SHA_RE.match(sub_segs[1]):
                commit_sha = sub_segs[1].lower()
        elif sub_segs and sub_segs[0] == "releases":
            ref_type = RepoReferenceType.RELEASE_PAGE
        return NormalizedRepoURL(
            platform=RepoPlatform.GITHUB,
            namespace=namespace,
            repo_name=repo_name,
            canonical_url=canonical_url,
            original_reference=raw_clean,
            normalized_reference=canonical_url + (f"/{'/'.join(sub_segs)}" if sub_segs else ""),
            reference_type=ref_type,
            commit_sha=commit_sha,
            host="github.com",
            preservation_notes="Normalized from api.github.com endpoint reference.",
        )

    if host == "gist.github.com":
        namespace, repo_name = segs[0], _strip_git_suffix(segs[1])
        canonical_url = f"https://gist.github.com/{namespace.lower()}/{repo_name.lower()}"
        return NormalizedRepoURL(
            platform=RepoPlatform.GITHUB,
            namespace=namespace,
            repo_name=repo_name,
            canonical_url=canonical_url,
            original_reference=raw_clean,
            normalized_reference=canonical_url,
            reference_type=RepoReferenceType.DOCUMENTATION_REF,
            host="gist.github.com",
            preservation_notes="GitHub Gist reference preserved distinctly from code repositories.",
        )

    # 2. GitLab (and self-hosted GitLab supporting nested groups via `/-/`)
    if platform == RepoPlatform.GITLAB or "-" in segs:
        if "-" in segs:
            dash_idx = segs.index("-")
            repo_segs = segs[:dash_idx]
            tail = segs[dash_idx + 1 :]
        else:
            repo_segs = segs
            tail = []
        if len(repo_segs) < 2:
            return None
        repo_name = _strip_git_suffix(repo_segs[-1])
        namespace = "/".join(repo_segs[:-1])
        base_host = "gitlab.com" if host in ("gitlab.com", "www.gitlab.com") else host
        canonical_url = f"https://{base_host}/{namespace.lower()}/{repo_name.lower()}"
        if tail:
            kind = tail[0]
            if kind in ("tree", "blob") and len(tail) >= 2:
                branch_or_tag = tail[1]
                subpath = "/".join(tail[2:]) or None
                ref_type = RepoReferenceType.FILE_PATH if (kind == "blob" or subpath) else RepoReferenceType.BRANCH_REFERENCE
            elif kind == "commit" and len(tail) >= 2:
                commit_sha = tail[1].lower()
                ref_type = RepoReferenceType.COMMIT_REFERENCE
            elif kind == "tags" and len(tail) >= 2:
                branch_or_tag = tail[1]
                ref_type = RepoReferenceType.TAG_REFERENCE
            elif kind == "releases":
                ref_type = RepoReferenceType.RELEASE_PAGE
                if len(tail) >= 2:
                    branch_or_tag = tail[-1]
            elif kind in ("issues", "merge_requests"):
                ref_type = RepoReferenceType.ISSUE_OR_PR_REF
        norm_ref = canonical_url + (f"/-/{'/'.join(tail)}" if tail else "")
        return NormalizedRepoURL(
            platform=platform,
            namespace=namespace,
            repo_name=repo_name,
            canonical_url=canonical_url,
            original_reference=raw_clean,
            normalized_reference=norm_ref,
            reference_type=ref_type,
            branch_or_tag=branch_or_tag,
            commit_sha=commit_sha,
            subpath=subpath,
            host=base_host,
        )

    # 3. Standard 2-segment <namespace>/<repo> hosts (GitHub, Bitbucket, Codeberg, SourceHut, Self-Hosted)
    namespace = segs[0]
    # Guard out non-repo GitHub top-level paths
    if platform == RepoPlatform.GITHUB and namespace.lower() in {
        "features", "explore", "topics", "pricing", "enterprise", "sponsors",
        "login", "signup", "settings", "notifications", "marketplace", "orgs",
    }:
        return None

    repo_name = _strip_git_suffix(segs[1])
    tail = segs[2:]
    base_host = {
        RepoPlatform.GITHUB: "github.com",
        RepoPlatform.BITBUCKET: "bitbucket.org",
        RepoPlatform.CODEBERG: "codeberg.org",
        RepoPlatform.SOURCEHUT: "git.sr.ht",
    }.get(platform, host)
    canonical_url = f"https://{base_host}/{namespace.lower()}/{repo_name.lower()}"

    if tail:
        t0 = tail[0].lower()
        if t0 in ("tree", "blob") and len(tail) >= 2:
            tok = tail[1]
            if _SHA_RE.match(tok):
                commit_sha = tok.lower()
            else:
                branch_or_tag = tok
            subpath = "/".join(tail[2:]) or None
            ref_type = RepoReferenceType.FILE_PATH if (t0 == "blob" or subpath) else RepoReferenceType.BRANCH_REFERENCE
        elif t0 == "src" and len(tail) >= 2:
            # Bitbucket `/src/<ref>/<path>` or Codeberg `/src/branch/<ref>/<path>`
            if tail[1] in ("branch", "tag", "commit") and len(tail) >= 3:
                if tail[1] == "commit":
                    commit_sha = tail[2].lower()
                    ref_type = RepoReferenceType.COMMIT_REFERENCE
                else:
                    branch_or_tag = tail[2]
                    ref_type = RepoReferenceType.TAG_REFERENCE if tail[1] == "tag" else RepoReferenceType.BRANCH_REFERENCE
                subpath = "/".join(tail[3:]) or None
                if subpath:
                    ref_type = RepoReferenceType.FILE_PATH
            else:
                branch_or_tag = tail[1]
                subpath = "/".join(tail[2:]) or None
                ref_type = RepoReferenceType.FILE_PATH if subpath else RepoReferenceType.BRANCH_REFERENCE
        elif t0 in ("commit", "commits") and len(tail) >= 2:
            commit_sha = tail[1].lower()
            ref_type = RepoReferenceType.COMMIT_REFERENCE
        elif t0 == "releases":
            ref_type = RepoReferenceType.RELEASE_PAGE
            if len(tail) >= 3 and tail[1] == "tag":
                branch_or_tag = tail[2]
                ref_type = RepoReferenceType.TAG_REFERENCE
        elif t0 in ("wiki", "docs", "pages"):
            ref_type = RepoReferenceType.DOCUMENTATION_REF
        elif t0 in ("issues", "pull", "pulls", "pull-requests"):
            ref_type = RepoReferenceType.ISSUE_OR_PR_REF

    norm_ref = canonical_url + (f"/{'/'.join(tail)}" if tail else "")
    return NormalizedRepoURL(
        platform=platform,
        namespace=namespace,
        repo_name=repo_name,
        canonical_url=canonical_url,
        original_reference=raw_clean,
        normalized_reference=norm_ref,
        reference_type=ref_type,
        branch_or_tag=branch_or_tag,
        commit_sha=commit_sha,
        subpath=subpath,
        host=base_host,
    )


def extract_repository_urls_from_text(
    text: str,
    *,
    custom_git_hosts: Optional[Iterable[str]] = None,
) -> List[NormalizedRepoURL]:
    """Extract and normalize all repository references found cleanly within text."""
    if not text:
        return []
    out: List[NormalizedRepoURL] = []
    seen: set[str] = set()
    for match in REPO_URL_TEXT_RE.finditer(text):
        norm = normalize_repository_reference(match.group(0), custom_git_hosts=custom_git_hosts)
        if norm and norm.normalized_reference not in seen:
            seen.add(norm.normalized_reference)
            out.append(norm)
    return out
