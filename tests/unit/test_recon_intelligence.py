import asyncio
import json
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from reconx.api.main import app
from reconx.core.auth.jwt_manager import create_access_token
from reconx.core.database.models import Project, User
from reconx.core.database.session import async_session_factory
from reconx.core.intelligence.correlator import ReconCorrelator
from reconx.core.intelligence.graph import AttackSurfaceGraph
from reconx.core.intelligence.historical import HistoricalIntelligenceEngine
from reconx.core.intelligence.models import (
    AttackSurfaceEdge,
    AttackSurfaceEvidenceLink,
    AttackSurfaceNode,
    AttackSurfaceSnapshot,
)
from reconx.core.intelligence.normalizer import ReconNormalizer


@pytest.mark.asyncio
async def test_normalizer_domain_and_url():
    """Verify ReconNormalizer handles multi-part TLDs, query param sorting, and technology parsing."""
    # Multi-part TLD extraction
    assert ReconNormalizer.extract_root_domain("sub.api.example.co.uk") == "example.co.uk"
    assert ReconNormalizer.extract_root_domain("staging.portal.domain.com") == "domain.com"
    assert ReconNormalizer.normalize_domain("HTTPS://API.Target.COM:443/v1/test") == "api.target.com"

    # URL normalization
    norm = ReconNormalizer.normalize_url("https://Target.com:443/api//v1/?z=9&a=1&m=5")
    assert norm == "https://target.com/api/v1?a=1&m=5&z=9"

    # Endpoint parsing
    ep = ReconNormalizer.parse_endpoint("http://example.com:8080/users?id=123&token=xyz", "POST")
    assert ep["origin"] == "http://example.com:8080"
    assert ep["method"] == "POST"
    assert ep["path"] == "/users"
    assert ep["parameters"] == ["id", "token"]

    # Technology banner splitting
    t1 = ReconNormalizer.parse_technology("nginx/1.24.0")
    assert t1["name"] == "nginx"
    assert t1["version"] == "1.24.0"

    t2 = ReconNormalizer.parse_technology("Apache httpd 2.4.51")
    assert t2["name"] == "Apache"
    assert t2["version"] == "httpd 2.4.51"


@pytest.mark.asyncio
async def test_graph_node_and_edge_upsert_idempotency():
    """Verify AttackSurfaceGraph ensures deterministic identity and duplicate prevention."""
    async with async_session_factory() as session:
        # Create test project
        user = User(username="graph_tester", email="graph@test.local", password_hash="hash", role="analyst")
        session.add(user)
        await session.flush()

        proj = Project(name="Graph Project", owner_id=user.id)
        session.add(proj)
        await session.flush()

        graph = AttackSurfaceGraph(session)

        # 1. Upsert node twice
        n1 = await graph.upsert_node(
            project_id=proj.id,
            canonical_id="domain:example.com",
            entity_type="DOMAIN",
            canonical_value="example.com",
            confidence_level="CONFIRMED",
            confidence_score=1.0,
            metadata={"source": "subfinder"},
        )
        assert n1.id is not None

        n2 = await graph.upsert_node(
            project_id=proj.id,
            canonical_id="domain:example.com",
            entity_type="DOMAIN",
            canonical_value="example.com",
            confidence_level="CONFIRMED",
            confidence_score=1.0,
            metadata={"source": "dnsx", "extra": "data"},
        )
        # Should update existing node, not duplicate
        assert n1.id == n2.id
        meta = json.loads(n2.metadata_json)
        assert meta["source"] == "dnsx"
        assert meta["extra"] == "data"

        # 2. Upsert edge twice
        sub_node = await graph.upsert_node(
            project_id=proj.id,
            canonical_id="subdomain:api.example.com",
            entity_type="SUBDOMAIN",
            canonical_value="api.example.com",
        )

        e1 = await graph.upsert_edge(
            project_id=proj.id,
            source_id=n1.id,
            target_id=sub_node.id,
            relationship_type="PARENT_OF",
            confidence=0.9,
            source_system="subfinder",
        )
        assert e1 is not None

        e2 = await graph.upsert_edge(
            project_id=proj.id,
            source_id=n1.id,
            target_id=sub_node.id,
            relationship_type="PARENT_OF",
            confidence=0.95,
            source_system="subfinder",
        )
        # Edge identity preserved
        assert e1.id == e2.id
        assert e2.confidence == 0.95

        await session.rollback()


@pytest.mark.asyncio
async def test_correlator_subfinder_and_dnsx():
    """Verify ReconCorrelator connects Root domain -> Subdomains -> Resolved IPs."""
    import uuid
    uid = uuid.uuid4().hex[:8]
    async with async_session_factory() as session:
        user = User(username=f"dns_{uid}", email=f"dns_{uid}@test.local", password_hash="hash", role="analyst")
        session.add(user)
        await session.flush()

        proj = Project(name="DNS Project", owner_id=user.id)
        session.add(proj)
        await session.flush()

        correlator = ReconCorrelator(session)

        # 1. Ingest Subfinder Output
        subfinder_stdout = "api.target.com\nadmin.target.com\nportal.target.com\n"
        stats1 = await correlator.ingest_tool_execution(
            project_id=proj.id,
            tool_id="subfinder",
            target="target.com",
            stdout=subfinder_stdout,
            job_id="sub_job_1",
        )
        assert stats1["domains_correlated"] == 1
        assert stats1["subdomains_correlated"] == 3
        assert stats1["relationships_created"] == 3

        # 2. Ingest Dnsx Output
        dnsx_stdout = "api.target.com [93.184.216.34]\nadmin.target.com [93.184.216.35]\n"
        stats2 = await correlator.ingest_tool_execution(
            project_id=proj.id,
            tool_id="dnsx",
            target="target.com",
            stdout=dnsx_stdout,
            job_id="dnsx_job_1",
        )
        assert stats2["ips_correlated"] == 2
        assert stats2["relationships_created"] == 2

        # 3. Verify Graph Links
        graph = AttackSurfaceGraph(session)
        surface = await graph.get_attack_surface(proj.id)
        assert surface["nodes_count"] >= 6  # 1 domain, 3 subdomains, 2 ips
        assert surface["edges_count"] >= 5  # 3 PARENT_OF, 2 RESOLVES_TO

        await session.rollback()


@pytest.mark.asyncio
async def test_correlator_httpx_nmap_katana_nuclei():
    """Verify ReconCorrelator end-to-end multi-tool correlation into a unified attack surface."""
    import uuid
    uid = uuid.uuid4().hex[:8]
    async with async_session_factory() as session:
        user = User(username=f"full_{uid}", email=f"full_{uid}@test.local", password_hash="hash", role="analyst")
        session.add(user)
        await session.flush()

        proj = Project(name="Full Intel Project", owner_id=user.id)
        session.add(proj)
        await session.flush()

        correlator = ReconCorrelator(session)

        # 1. HTTPX: Discover service and technology
        httpx_stdout = '{"url": "https://api.target.com", "status_code": 200, "title": "API Gateway", "webserver": "nginx/1.22.0", "tech": ["Python", "FastAPI"]}\n'
        await correlator.ingest_tool_execution(
            project_id=proj.id,
            tool_id="httpx",
            target="api.target.com",
            stdout=httpx_stdout,
            job_id="httpx_1",
        )

        # 2. Nmap: Port scan
        nmap_stdout = "80/tcp open http Apache httpd 2.4.41\n443/tcp open ssl/https nginx 1.22.0\n"
        await correlator.ingest_tool_execution(
            project_id=proj.id,
            tool_id="nmap",
            target="api.target.com",
            stdout=nmap_stdout,
            job_id="nmap_1",
        )

        # 3. Katana: Crawled endpoints
        katana_stdout = "https://api.target.com/v1/users?page=1&limit=20\nhttps://api.target.com/v1/login\n"
        await correlator.ingest_tool_execution(
            project_id=proj.id,
            tool_id="katana",
            target="api.target.com",
            stdout=katana_stdout,
            job_id="katana_1",
        )

        # 4. Nuclei: Finding connected to endpoint
        nuclei_stdout = '{"template-id": "cors-misconfig", "info": {"name": "CORS Misconfiguration", "severity": "medium"}, "matched-at": "https://api.target.com/v1/users", "curl-command": "curl -H \'Origin: evil.com\' https://api.target.com/v1/users"}\n'
        await correlator.ingest_tool_execution(
            project_id=proj.id,
            tool_id="nuclei",
            target="api.target.com",
            stdout=nuclei_stdout,
            job_id="nuclei_1",
        )

        graph = AttackSurfaceGraph(session)
        surface = await graph.get_attack_surface(proj.id)

        type_counts = surface["type_counts"]
        assert type_counts.get("HOST", 0) >= 1
        assert type_counts.get("SERVICE", 0) >= 1
        assert type_counts.get("TECHNOLOGY", 0) >= 2
        assert type_counts.get("ENDPOINT", 0) >= 2
        assert type_counts.get("FINDING", 0) >= 1

        # Check neighborhood traversal from finding node
        finding_node = [n for n in surface["nodes"] if n["entity_type"] == "FINDING"][0]
        neighborhood = await graph.get_neighborhood(proj.id, finding_node["id"], max_depth=2)
        assert neighborhood["nodes_count"] >= 2  # finding and affected endpoint

        await session.rollback()


@pytest.mark.asyncio
async def test_historical_snapshot_creation_and_diff():
    """Verify HistoricalIntelligenceEngine creates immutable snapshots and accurately computes diffs."""
    import uuid
    uid = uuid.uuid4().hex[:8]
    async with async_session_factory() as session:
        user = User(username=f"diff_{uid}", email=f"diff_{uid}@test.local", password_hash="hash", role="analyst")
        session.add(user)
        await session.flush()

        proj = Project(name="Diff Project", owner_id=user.id)
        session.add(proj)
        await session.flush()

        graph = AttackSurfaceGraph(session)
        hist = HistoricalIntelligenceEngine(session)

        # Baseline: 1 domain, 1 subdomain
        d1 = await graph.upsert_node(proj.id, "domain:test.com", "DOMAIN", "test.com")
        s1 = await graph.upsert_node(proj.id, "subdomain:api.test.com", "SUBDOMAIN", "api.test.com")
        await graph.upsert_edge(proj.id, d1.id, s1.id, "PARENT_OF")
        await session.commit()

        snap_a = await hist.create_snapshot(proj.id, label="Scan 1 Baseline")

        # Evolution: Add new subdomain & new finding
        s2 = await graph.upsert_node(proj.id, "subdomain:vpn.test.com", "SUBDOMAIN", "vpn.test.com")
        await graph.upsert_edge(proj.id, d1.id, s2.id, "PARENT_OF")
        f1 = await graph.upsert_node(proj.id, "finding:nuclei:open-redirect", "FINDING", "Open Redirect")
        await graph.upsert_edge(proj.id, s1.id, f1.id, "AFFECTED_BY")
        await session.commit()

        snap_b = await hist.create_snapshot(proj.id, label="Scan 2 Followup")

        # Compare snapshots
        diff = await hist.compare_snapshots(proj.id, snap_a.id, snap_b.id)
        assert diff["diff_summary"]["total_new_nodes"] == 2  # vpn.test.com and open-redirect finding
        assert diff["diff_summary"]["retained_nodes"] == 2   # test.com and api.test.com

        new_assets = diff["new_discoveries"]["assets"]
        assert any(a["value"] == "vpn.test.com" for a in new_assets)

        new_findings = diff["new_discoveries"]["findings"]
        assert any("Open Redirect" in f["value"] for f in new_findings)

        # Timeline check
        timeline = await hist.get_project_timeline(proj.id)
        assert len(timeline) >= 4

        await session.rollback()


@pytest.mark.asyncio
async def test_intelligence_apis_and_authorization(monkeypatch):
    """Verify HTTP API endpoints for intelligence overview, graph, and project isolation."""
    import uuid
    uid = uuid.uuid4().hex[:8]
    async with async_session_factory() as session:
        owner = User(username=f"owner_{uid}", email=f"owner_{uid}@test.local", password_hash="hash", role="analyst")
        stranger = User(username=f"stranger_{uid}", email=f"stranger_{uid}@test.local", password_hash="hash", role="analyst")
        session.add_all([owner, stranger])
        await session.flush()

        proj = Project(name="Auth Project", owner_id=owner.id)
        session.add(proj)
        await session.flush()

        # Seed data
        graph = AttackSurfaceGraph(session)
        await graph.upsert_node(proj.id, "domain:auth-test.com", "DOMAIN", "auth-test.com")
        await session.commit()

        owner_token = create_access_token(owner.id, "analyst")
        stranger_token = create_access_token(stranger.id, "analyst")

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Owner can access overview
            resp = await client.get(
                f"/api/v1/intelligence/overview?project_id={proj.id}",
                headers={"Authorization": f"Bearer {owner_token}"},
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["metrics"]["domains"] >= 1

            # 2. Stranger is forbidden
            resp_forbidden = await client.get(
                f"/api/v1/intelligence/overview?project_id={proj.id}",
                headers={"Authorization": f"Bearer {stranger_token}"},
            )
            assert resp_forbidden.status_code == 403

            # 3. Unauthenticated request rejected when opt-in token enforcement is enabled
            monkeypatch.setenv("RECONX_DEV_AUTO_LOGIN", "false")
            resp_unauth = await client.get(f"/api/v1/intelligence/overview?project_id={proj.id}")
            assert resp_unauth.status_code == 401


@pytest.mark.asyncio
async def test_websocket_in_band_auth_protocol():
    """Verify WebSocket supports in-band authentication frame without token query string."""
    from starlette.testclient import TestClient
    from reconx.api.main import app
    import uuid
    uid = uuid.uuid4().hex[:8]

    async with async_session_factory() as session:
        user = User(username=f"wsin_{uid}", email=f"wsin_{uid}@test.local", password_hash="hash", role="admin")
        session.add(user)
        await session.commit()
        token = create_access_token(user.id, "admin")

    client = TestClient(app)

    # Connect WITHOUT token query param, send in-band auth frame
    with client.websocket_connect("/api/v1/ws/live") as ws:
        # Send in-band authentication frame
        ws.send_text(json.dumps({"type": "auth", "token": token}))
        # Verify authenticated keepalive ping-pong
        ws.send_text("ping")
        resp = ws.receive_text()
        assert resp == "pong"


@pytest.mark.asyncio
async def test_cross_tool_technology_correlation():
    """Verify technologies across hosts are correlated without false vulnerability declarations."""
    import uuid
    uid = uuid.uuid4().hex[:8]
    async with async_session_factory() as session:
        user = User(username=f"tech_{uid}", email=f"tech_{uid}@test.local", password_hash="hash", role="analyst")
        session.add(user)
        await session.flush()
        proj = Project(name="Tech Project", owner_id=user.id)
        session.add(proj)
        await session.flush()

        correlator = ReconCorrelator(session)
        # Host 1 has nginx 1.22.0
        await correlator.ingest_tool_execution(
            proj.id, "httpx", "app1.target.com",
            '{"url": "https://app1.target.com", "status_code": 200, "webserver": "nginx/1.22.0"}\n',
        )
        # Host 2 has nginx 1.22.0
        await correlator.ingest_tool_execution(
            proj.id, "httpx", "app2.target.com",
            '{"url": "https://app2.target.com", "status_code": 200, "webserver": "nginx/1.22.0"}\n',
        )

        graph = AttackSurfaceGraph(session)
        surface = await graph.get_attack_surface(proj.id)

        # There should be exactly 1 canonical technology node for nginx 1.22.0
        tech_nodes = [n for n in surface["nodes"] if n["entity_type"] == "TECHNOLOGY"]
        assert len(tech_nodes) == 1
        assert "nginx" in tech_nodes[0]["value"].lower()

        # Both services should link to the SAME technology node
        edges = [e for e in surface["edges"] if e["relationship"] == "USES_TECHNOLOGY"]
        assert len(edges) == 2
        assert edges[0]["target"] == tech_nodes[0]["id"]
        assert edges[1]["target"] == tech_nodes[0]["id"]

        # Ensure no FINDING node was auto-created from the version string alone
        finding_nodes = [n for n in surface["nodes"] if n["entity_type"] == "FINDING"]
        assert len(finding_nodes) == 0

        await session.rollback()


@pytest.mark.asyncio
async def test_shared_ip_cotenancy_distinction():
    """Verify shared IP hosting preserves separation of ownership and never assumes shared entity."""
    import uuid
    uid = uuid.uuid4().hex[:8]
    async with async_session_factory() as session:
        user = User(username=f"ip_{uid}", email=f"ip_{uid}@test.local", password_hash="hash", role="analyst")
        session.add(user)
        await session.flush()
        proj = Project(name="IP Project", owner_id=user.id)
        session.add(proj)
        await session.flush()

        correlator = ReconCorrelator(session)
        # Two unrelated domains resolve to the same cloud IP
        await correlator.ingest_tool_execution(
            proj.id, "dnsx", "first-target.com", "first-target.com [104.21.55.1]\n"
        )
        await correlator.ingest_tool_execution(
            proj.id, "dnsx", "unrelated-target.com", "unrelated-target.com [104.21.55.1]\n"
        )

        graph = AttackSurfaceGraph(session)
        surface = await graph.get_attack_surface(proj.id)

        # Both subdomains point to the same IP node via RESOLVES_TO
        ip_nodes = [n for n in surface["nodes"] if n["entity_type"] == "IP"]
        assert len(ip_nodes) == 1
        assert ip_nodes[0]["value"] == "104.21.55.1"

        # Ensure domains themselves are NOT linked as parent/child of each other
        domain_edges = [
            e for e in surface["edges"]
            if e["relationship"] in ("PARENT_OF", "SUBDOMAIN_OF")
            and e["source"] != e["target"]
        ]
        for de in domain_edges:
            src_node = [n for n in surface["nodes"] if n["id"] == de["source"]][0]
            tgt_node = [n for n in surface["nodes"] if n["id"] == de["target"]][0]
            assert not (src_node["value"] == "first-target.com" and tgt_node["value"] == "unrelated-target.com")

        await session.rollback()


@pytest.mark.asyncio
async def test_finding_deduplication_and_evidence_preservation():
    """Verify duplicate finding observations preserve multiple evidence references without duplicative finding nodes."""
    import uuid
    uid = uuid.uuid4().hex[:8]
    async with async_session_factory() as session:
        user = User(username=f"fdedup_{uid}", email=f"fdedup_{uid}@test.local", password_hash="hash", role="analyst")
        session.add(user)
        await session.flush()
        proj = Project(name="Finding Dedup Project", owner_id=user.id)
        session.add(proj)
        await session.flush()

        correlator = ReconCorrelator(session)
        # Execution 1 detects finding
        await correlator.ingest_tool_execution(
            proj.id, "nuclei", "api.target.com",
            '{"template-id": "git-config", "info": {"name": "Git Config Exposed", "severity": "high"}, "matched-at": "https://api.target.com/.git/config"}\n',
            raw_evidence_ref="evidence_run_1",
        )
        # Execution 2 detects same finding in later run with different evidence
        await correlator.ingest_tool_execution(
            proj.id, "nuclei", "api.target.com",
            '{"template-id": "git-config", "info": {"name": "Git Config Exposed", "severity": "high"}, "matched-at": "https://api.target.com/.git/config"}\n',
            raw_evidence_ref="evidence_run_2",
        )

        graph = AttackSurfaceGraph(session)
        surface = await graph.get_attack_surface(proj.id)

        # Finding node deduplicated
        finding_nodes = [n for n in surface["nodes"] if n["entity_type"] == "FINDING"]
        assert len(finding_nodes) == 1

        # Both evidence references preserved
        ev_stmt = select(AttackSurfaceEvidenceLink).where(
            AttackSurfaceEvidenceLink.project_id == proj.id,
            AttackSurfaceEvidenceLink.node_id == finding_nodes[0]["id"],
        )
        ev_res = await session.execute(ev_stmt)
        links = ev_res.scalars().all()
        assert len(links) == 2
        assert {l.evidence_id for l in links} == {"evidence_run_1", "evidence_run_2"}

        await session.rollback()


@pytest.mark.asyncio
async def test_bounded_graph_neighborhood_depth_limit():
    """Verify get_neighborhood prevents infinite loops on cyclic graphs and respects depth limits."""
    import uuid
    uid = uuid.uuid4().hex[:8]
    async with async_session_factory() as session:
        user = User(username=f"cycle_{uid}", email=f"cycle_{uid}@test.local", password_hash="hash", role="analyst")
        session.add(user)
        await session.flush()
        proj = Project(name="Cycle Project", owner_id=user.id)
        session.add(proj)
        await session.flush()

        graph = AttackSurfaceGraph(session)
        # Create a 4-node cycle: A -> B -> C -> D -> A
        na = await graph.upsert_node(proj.id, "node:a", "HOST", "host-a")
        nb = await graph.upsert_node(proj.id, "node:b", "HOST", "host-b")
        nc = await graph.upsert_node(proj.id, "node:c", "HOST", "host-c")
        nd = await graph.upsert_node(proj.id, "node:d", "HOST", "host-d")

        await graph.upsert_edge(proj.id, na.id, nb.id, "REDIRECTS_TO")
        await graph.upsert_edge(proj.id, nb.id, nc.id, "REDIRECTS_TO")
        await graph.upsert_edge(proj.id, nc.id, nd.id, "REDIRECTS_TO")
        await graph.upsert_edge(proj.id, nd.id, na.id, "REDIRECTS_TO")  # Cycle back to A

        # Depth 1 from A: should include A, B, D (inbound and outbound 1 hop)
        n1 = await graph.get_neighborhood(proj.id, na.id, max_depth=1)
        assert n1["nodes_count"] == 3
        assert {n["value"] for n in n1["nodes"]} == {"host-a", "host-b", "host-d"}

        # Depth 2 from A: traverses through cycle without crashing or infinite recursion
        n2 = await graph.get_neighborhood(proj.id, na.id, max_depth=2)
        assert n2["nodes_count"] == 4

        await session.rollback()


@pytest.mark.asyncio
async def test_snapshot_diff_unobserved_finding_distinction():
    """Verify that unobserved findings in subsequent scans are flagged as NOT_OBSERVED and not marked fixed."""
    import uuid
    uid = uuid.uuid4().hex[:8]
    async with async_session_factory() as session:
        user = User(username=f"unobs_{uid}", email=f"unobs_{uid}@test.local", password_hash="hash", role="analyst")
        session.add(user)
        await session.flush()
        proj = Project(name="Unobserved Project", owner_id=user.id)
        session.add(proj)
        await session.flush()

        graph = AttackSurfaceGraph(session)
        hist = HistoricalIntelligenceEngine(session)

        # Scan 1: Has a vulnerability finding
        f1 = await graph.upsert_node(proj.id, "finding:vuln:sqli", "FINDING", "SQL Injection in /search")
        await session.commit()
        snap1 = await hist.create_snapshot(proj.id, label="Scan 1 With Finding")

        # Scan 2: Delete node to simulate absence in subsequent scan
        from reconx.core.intelligence.models import AttackSurfaceNode
        from sqlalchemy import delete
        await session.execute(delete(AttackSurfaceNode).where(AttackSurfaceNode.id == f1.id))
        # Add another node so snapshot is not empty
        await graph.upsert_node(proj.id, "domain:safe.com", "DOMAIN", "safe.com")
        await session.commit()
        snap2 = await hist.create_snapshot(proj.id, label="Scan 2 Without Finding")

        diff = await hist.compare_snapshots(proj.id, snap1.id, snap2.id)
        unobserved = diff["disappeared_or_unobserved"]["findings_not_observed"]
        assert len(unobserved) == 1
        assert unobserved[0]["remediation_verdict"] == "NOT_OBSERVED_IN_CURRENT_SCAN"
        assert "manual verification required" in unobserved[0]["note"]

        await session.rollback()

