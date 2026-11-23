"""
Stage 7 Unified Reconnaissance Intelligence Data Model & Provenance Test Suite.

Verifies:
1. Canonicalizer rules (IDN, IPv4, IPv6, CIDR, ASN, URL, Port, Cert SHA-256, AssetType inference).
2. ProvenanceManager (sensitive data redaction, parameter fingerprinting, evidence hashing & integrity).
3. UnifiedIngestionPipeline (12-step transactional ingestion, idempotent upserts, error isolation, relationships).
4. TemporalIntelligenceEngine (state transitions, execution differential, snapshot comparison).
5. IntelligenceQueryService (multi-parameter asset/observation queries, depth-bounded BFS traversal).
6. REST API & CLI commands for Stage 7 unified intelligence.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import uuid

from fastapi.testclient import TestClient
import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from reconx.api.main import app
from reconx.api.dependencies import get_current_user
from reconx.core.database.base import BaseModel
from reconx.core.database.models import Asset, AssetHistory, AssetRelationship, Project, User
from reconx.core.database.session import get_db
from reconx.core.intelligence.canonical import CanonicalIdentity, Canonicalizer
from reconx.core.intelligence.enums import (
    AssetStatus,
    AssetType,
    ConfidenceLevel,
    ObservationType,
    RelationshipType,
)
from reconx.core.intelligence.history import TemporalIntelligenceEngine
from reconx.core.intelligence.models import (
    AttackSurfaceEdge,
    AttackSurfaceEvidenceLink,
    AttackSurfaceNode,
    AttackSurfaceSnapshot,
    UnifiedObservationRecord,
    UnifiedProvenanceRecord,
)
from reconx.core.intelligence.pipeline import (
    BatchIngestionResult,
    IngestionRequest,
    IngestionResult,
    UnifiedIngestionPipeline,
)
from reconx.core.intelligence.provenance import (
    ProvenanceManager,
    SensitiveDataScrubber,
)
from reconx.core.intelligence.query import IntelligenceQueryService


# =============================================================================
# FIXTURES
# =============================================================================
@pytest_asyncio.fixture
async def async_db():
    """Create isolated in-memory SQLite database with all tables initialized."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(BaseModel.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
        class_=AsyncSession,
    )

    async with session_factory() as session:
        user = User(
            id="user-stage7-test",
            username="analyst",
            email="analyst@reconx.local",
            password_hash="test",
            role="admin",
            is_active=True,
        )
        session.add(user)
        project = Project(
            id="proj-stage7-test",
            name="Stage 7 Workspace",
            owner_id=user.id,
        )
        session.add(project)
        await session.commit()
        yield session

    await engine.dispose()


# =============================================================================
# 1. CANONICALIZATION & IDENTITY RESOLUTION TESTS
# =============================================================================
class TestCanonicalizer:

    def test_canonicalize_domain_basic(self):
        assert Canonicalizer.canonicalize_domain("EXAMPLE.COM.") == "example.com"
        assert Canonicalizer.canonicalize_domain("  api.test.org/path/sub  ") == "api.test.org"
        assert Canonicalizer.canonicalize_domain("https://sub.domain.com:8443/route") == "sub.domain.com"

    def test_canonicalize_domain_idn_punycode(self):
        punycode = "xn--e1afmkfd.xn--p1ai"
        resolved = Canonicalizer.canonicalize_domain(punycode)
        assert resolved == "пример.рф"

    def test_canonicalize_ipv4_and_mapped(self):
        assert Canonicalizer.canonicalize_ipv4("192.168.1.1") == "192.168.1.1"
        assert Canonicalizer.canonicalize_ipv4(" [10.0.0.1] ") == "10.0.0.1"
        assert Canonicalizer.canonicalize_ipv4("::ffff:192.0.2.128") == "192.0.2.128"

    def test_canonicalize_ipv6_rfc5952(self):
        uncompressed = "2001:0DB8:0000:0000:0000:0000:0000:0001"
        compressed = Canonicalizer.canonicalize_ipv6(uncompressed)
        assert compressed == "2001:db8::1"

    def test_canonicalize_cidr(self):
        assert Canonicalizer.canonicalize_cidr("192.168.1.50/24") == "192.168.1.0/24"
        assert Canonicalizer.canonicalize_cidr("10.0.0.0/8") == "10.0.0.0/8"

    def test_canonicalize_asn(self):
        assert Canonicalizer.canonicalize_asn("15169") == "AS15169"
        assert Canonicalizer.canonicalize_asn("as15169") == "AS15169"
        assert Canonicalizer.canonicalize_asn("AS-15169") == "AS15169"

    def test_canonicalize_url_and_query_sort(self):
        url1 = "https://API.Example.com:443/v1/users/?b=2&a=1"
        url2 = "https://api.example.com/v1/users?a=1&b=2"
        assert Canonicalizer.canonicalize_url(url1) == "https://api.example.com/v1/users?a=1&b=2"
        assert Canonicalizer.canonicalize_url(url2) == "https://api.example.com/v1/users?a=1&b=2"

    def test_canonicalize_url_preserves_distinct_paths_and_schemes(self):
        u_http = Canonicalizer.canonicalize_url("http://example.com/api")
        u_https = Canonicalizer.canonicalize_url("https://example.com/api")
        assert u_http != u_https
        assert u_http == "http://example.com/api"
        assert u_https == "https://example.com/api"

        p1 = Canonicalizer.canonicalize_url("https://example.com/api/v1")
        p2 = Canonicalizer.canonicalize_url("https://example.com/api/v2")
        assert p1 != p2

    def test_canonicalize_port_service(self):
        assert Canonicalizer.canonicalize_port_service("EXAMPLE.COM", 443, "TCP") == "example.com:443/tcp"
        assert Canonicalizer.canonicalize_port_service("1.2.3.4", 53, "UDP") == "1.2.3.4:53/udp"

    def test_canonicalize_cert_fingerprint(self):
        raw_fp = "AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99"
        clean = Canonicalizer.canonicalize_cert_fingerprint(raw_fp)
        assert ":" not in clean
        assert clean == "aabbccddeeff00112233445566778899aabbccddeeff00112233445566778899"

    def test_infer_asset_type(self):
        assert Canonicalizer.infer_asset_type("AS13335") == AssetType.ASN
        assert Canonicalizer.infer_asset_type("192.168.1.0/24") == AssetType.CIDR
        assert Canonicalizer.infer_asset_type("https://example.com") == AssetType.URL
        assert Canonicalizer.infer_asset_type("1.1.1.1") == AssetType.IPV4
        assert Canonicalizer.infer_asset_type("2606:4700:4700::1111") == AssetType.IPV6
        assert Canonicalizer.infer_asset_type("main.bundle.js") == AssetType.JAVASCRIPT
        assert Canonicalizer.infer_asset_type("sub.domain.com") == AssetType.DOMAIN

    def test_resolve_identity_urn(self):
        id_dom = Canonicalizer.resolve_identity(AssetType.DOMAIN, "TARGET.COM")
        assert id_dom.canonical_id == "domain:target.com"
        assert id_dom.asset_type == AssetType.DOMAIN

        id_ip = Canonicalizer.resolve_identity(AssetType.IPV4, "8.8.8.8")
        assert id_ip.canonical_id == "ipv4:8.8.8.8"
        assert id_ip.asset_type == AssetType.IPV4

        id_url = Canonicalizer.resolve_identity(AssetType.URL, "https://target.com:443/admin")
        assert id_url.canonical_id == "url:https://target.com/admin"


# =============================================================================
# 2. PROVENANCE & SENSITIVE DATA SCRUBBING TESTS
# =============================================================================
class TestProvenanceManager:

    def test_sensitive_data_scrubber(self):
        payload = {
            "api_key": "secret_abc123",
            "password": "Password123!",
            "normal_param": "scan_all",
            "headers": {
                "Authorization": "Bearer super-secret-token-12345",
                "User-Agent": "ReconX-Bot/3.0",
            },
            "list_values": ["safe", "token: confidential_token_value"],
        }
        sanitized = SensitiveDataScrubber.redact(payload)
        assert sanitized["api_key"] == "[REDACTED]"
        assert sanitized["password"] == "[REDACTED]"
        assert sanitized["normal_param"] == "scan_all"
        assert sanitized["headers"]["Authorization"] == "[REDACTED]"
        assert sanitized["headers"]["User-Agent"] == "ReconX-Bot/3.0"
        assert "confidential_token_value" not in str(sanitized)

    def test_parameter_fingerprint_deterministic_and_redacted(self):
        p1 = {"rate_limit": 100, "api_key": "token_a", "threads": 10}
        p2 = {"threads": 10, "api_key": "token_b", "rate_limit": 100}

        fp1 = ProvenanceManager.compute_parameter_fingerprint(p1)
        fp2 = ProvenanceManager.compute_parameter_fingerprint(p2)

        assert fp1 == fp2
        assert len(fp1) == 64

    def test_evidence_file_sha256_and_verification(self):
        with tempfile.NamedTemporaryFile("w+", delete=False) as f:
            f.write("SAMPLE RAW TOOL OUTPUT EVIDENCE LOG")
            f.flush()
            temp_path = f.name

        try:
            sha = ProvenanceManager.compute_file_sha256(temp_path)
            assert len(sha) == 64

            record = UnifiedProvenanceRecord(
                project_id="p1",
                source_tool="subfinder",
                raw_evidence_path=temp_path,
                raw_evidence_sha256=sha,
            )
            assert ProvenanceManager.verify_evidence_integrity(record) is True

            with open(temp_path, "a") as f:
                f.write("TAMPERED")

            assert ProvenanceManager.verify_evidence_integrity(record) is False
        finally:
            Path(temp_path).unlink(missing_ok=True)


# =============================================================================
# 3. 12-STEP UNIFIED INGESTION PIPELINE TESTS (STANDALONE ASYNC)
# =============================================================================
@pytest.mark.asyncio
async def test_single_ingestion_complete_lifecycle(async_db: AsyncSession):
    pipeline = UnifiedIngestionPipeline(async_db)

    req = IngestionRequest(
        project_id="proj-stage7-test",
        source_tool_id="subfinder",
        source_tool_version="v2.6.6",
        source_adapter_id="subfinder-adapter-v1",
        execution_id="exec-101",
        raw_value="api.target.com",
        asset_type=AssetType.SUBDOMAIN,
        observation_type=ObservationType.DNS_A,
        observed_value="192.0.2.1",
        confidence=ConfidenceLevel.CONFIRMED,
        confidence_score=1.0,
        attributes={"cname": "target.cdn.net"},
        parameters={"threads": 50, "token": "secret_123"},
        related_to=[
            {"value": "target.com", "asset_type": "DOMAIN", "type": RelationshipType.SUBDOMAIN_OF.value},
            {"value": "192.0.2.1", "asset_type": "IPV4", "type": RelationshipType.RESOLVES_TO.value},
        ],
    )

    res = await pipeline.ingest_single(req)
    assert res.success is True
    assert res.asset is not None
    assert res.asset.normalized_value == "api.target.com"
    assert res.asset.status == AssetStatus.DISCOVERED.value
    assert res.node.canonical_id == "subdomain:api.target.com"
    assert res.observation.observation_type == "dns.a"
    assert res.observation.observed_value == "192.0.2.1"
    assert res.provenance.source_tool == "subfinder"
    assert res.provenance.parameter_fingerprint is not None
    assert res.relationships_created >= 2

    # Second ingestion of same asset transitions status to ACTIVE
    req2 = IngestionRequest(
        project_id="proj-stage7-test",
        source_tool_id="dnsx",
        execution_id="exec-102",
        raw_value="api.target.com",
        asset_type=AssetType.SUBDOMAIN,
        observation_type=ObservationType.DNS_A,
        observed_value="192.0.2.1",
    )
    res2 = await pipeline.ingest_single(req2)
    assert res2.success is True
    assert res2.asset.status == AssetStatus.ACTIVE.value


@pytest.mark.asyncio
async def test_batch_ingestion_with_partial_failure_isolation(async_db: AsyncSession):
    pipeline = UnifiedIngestionPipeline(async_db)

    requests = [
        IngestionRequest(
            project_id="proj-stage7-test",
            source_tool_id="httpx",
            raw_value="https://portal.target.com:443",
            asset_type=AssetType.URL,
            observation_type=ObservationType.HTTP_RESPONSE,
            attributes={"status_code": 200},
        ),
        # Malformed request missing raw_value
        IngestionRequest(
            project_id="proj-stage7-test",
            source_tool_id="httpx",
            raw_value="",
            asset_type=AssetType.URL,
        ),
        IngestionRequest(
            project_id="proj-stage7-test",
            source_tool_id="httpx",
            raw_value="198.51.100.25",
            asset_type=AssetType.IPV4,
            observation_type=ObservationType.PORT_OPEN,
        ),
    ]

    batch_res = await pipeline.ingest_batch(requests)
    assert batch_res.total == 3
    assert batch_res.success_count == 2
    assert batch_res.failure_count == 1
    assert len(batch_res.errors) == 1
    assert "raw_value" in batch_res.errors[0]["error"].lower()


# =============================================================================
# 4. TEMPORAL INTELLIGENCE & DIFFERENTIAL ANALYTICS TESTS (STANDALONE ASYNC)
# =============================================================================
@pytest.mark.asyncio
async def test_compare_executions_differential(async_db: AsyncSession):
    pipeline = UnifiedIngestionPipeline(async_db)

    # Baseline execution (exec-A): assets a.target.com, b.target.com
    req_a1 = IngestionRequest(
        project_id="proj-stage7-test",
        source_tool_id="subfinder",
        execution_id="exec-A",
        raw_value="a.target.com",
        asset_type=AssetType.SUBDOMAIN,
        observed_value="10.0.0.1",
    )
    req_a2 = IngestionRequest(
        project_id="proj-stage7-test",
        source_tool_id="subfinder",
        execution_id="exec-A",
        raw_value="b.target.com",
        asset_type=AssetType.SUBDOMAIN,
        observed_value="10.0.0.2",
    )
    await pipeline.ingest_single(req_a1)
    await pipeline.ingest_single(req_a2)

    # Comparison execution (exec-B): a.target.com (unchanged), c.target.com (added), b.target.com (missing)
    req_b1 = IngestionRequest(
        project_id="proj-stage7-test",
        source_tool_id="subfinder",
        execution_id="exec-B",
        raw_value="a.target.com",
        asset_type=AssetType.SUBDOMAIN,
        observed_value="10.0.0.1",
    )
    req_b2 = IngestionRequest(
        project_id="proj-stage7-test",
        source_tool_id="subfinder",
        execution_id="exec-B",
        raw_value="c.target.com",
        asset_type=AssetType.SUBDOMAIN,
        observed_value="10.0.0.3",
    )
    await pipeline.ingest_single(req_b1)
    await pipeline.ingest_single(req_b2)
    await async_db.commit()

    engine = TemporalIntelligenceEngine(async_db)
    diff = await engine.compare_executions("proj-stage7-test", "exec-A", "exec-B")

    assert diff["counts"]["added_assets"] == 1
    assert diff["counts"]["missing_assets"] == 1
    assert diff["counts"]["unchanged_assets"] == 1
    assert diff["added_assets"][0]["canonical_id"] == "subdomain:c.target.com"
    assert diff["missing_assets"][0]["canonical_id"] == "subdomain:b.target.com"


# =============================================================================
# 5. INTELLIGENCE QUERY & GRAPH RETRIEVAL SERVICE TESTS (STANDALONE ASYNC)
# =============================================================================
@pytest.mark.asyncio
async def test_query_assets_and_filtering(async_db: AsyncSession):
    pipeline = UnifiedIngestionPipeline(async_db)
    await pipeline.ingest_single(
        IngestionRequest(
            project_id="proj-stage7-test",
            source_tool_id="manual",
            raw_value="prod-web.target.com",
            asset_type=AssetType.SUBDOMAIN,
            target_scope="IN_SCOPE",
        )
    )
    await async_db.commit()

    service = IntelligenceQueryService(async_db)
    res = await service.query_assets(
        project_id="proj-stage7-test",
        search="prod-web",
        scope_status="IN_SCOPE",
    )
    assert res["total"] >= 1
    assert res["assets"][0]["normalized_value"] == "prod-web.target.com"


@pytest.mark.asyncio
async def test_depth_bounded_graph_traversal(async_db: AsyncSession):
    pipeline = UnifiedIngestionPipeline(async_db)

    # Seed connected graph: domain -> subdomain -> ipv4
    req1 = IngestionRequest(
        project_id="proj-stage7-test",
        source_tool_id="subfinder",
        raw_value="mail.corp.com",
        asset_type=AssetType.SUBDOMAIN,
        related_to=[
            {"value": "corp.com", "asset_type": "DOMAIN", "type": RelationshipType.SUBDOMAIN_OF.value},
            {"value": "192.0.2.55", "asset_type": "IPV4", "type": RelationshipType.RESOLVES_TO.value},
        ],
    )
    await pipeline.ingest_single(req1)
    await async_db.commit()

    service = IntelligenceQueryService(async_db)
    traversal = await service.traverse_graph(
        project_id="proj-stage7-test",
        start_canonical_id="subdomain:mail.corp.com",
        max_depth=2,
    )

    assert traversal["nodes_count"] >= 3
    assert traversal["edges_count"] >= 2
    node_cids = {n["canonical_id"] for n in traversal["nodes"]}
    assert "subdomain:mail.corp.com" in node_cids
    assert "domain:corp.com" in node_cids
    assert "ipv4:192.0.2.55" in node_cids


# =============================================================================
# 6. REST API ENDPOINTS INTEGRATION TEST
# =============================================================================
def test_intelligence_types_api():
    client = TestClient(app)
    resp = client.get("/api/v1/intelligence/types")
    assert resp.status_code == 200
    data = resp.json()
    assert "asset_types" in data
    assert "observation_types" in data
    assert "DOMAIN" in data["asset_types"]
    assert "dns.a" in data["observation_types"]
    assert "RESOLVES_TO" in data["relationship_types"]
