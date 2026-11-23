"""
ReconX Stage 15 — Cloud Asset, Hosting Provider & Infrastructure Discovery Tests.
Covers provider catalogue inspection, official IP range dataset matching and versioning,
SSRF safety validation, hostname and CNAME pattern intelligence, nameserver delegation rules,
multi-role infrastructure classification, explainable attribution, graph relationships,
historical hosting drift detection, CLI commands, and REST API endpoints.
"""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from typer.testing import CliRunner
from fastapi.testclient import TestClient

from reconx.core.cloud.catalogue import cloud_catalogue
from reconx.core.cloud.classifier import cloud_classifier
from reconx.core.cloud.datasets import cloud_dataset_manager
from reconx.core.cloud.history import cloud_history_manager
from reconx.core.cloud.models import (
    CloudAssetClassification,
    CloudEvidenceItem,
    CloudEvidenceType,
    CloudProviderCategory,
    CloudQueryConfig,
    CloudServiceCategory,
    ConfidenceBand,
    InfrastructureRole,
)
from reconx.core.cloud.patterns import pattern_matcher
from reconx.core.cloud.relationships import cloud_relationship_builder
from reconx.core.cloud.service import cloud_service
from reconx.cli.main import app as cli_app
from reconx.api.main import app as api_app

runner = CliRunner()
client = TestClient(api_app)


# ---------------------------------------------------------------------------
# 1. Cloud Provider Catalogue Tests
# ---------------------------------------------------------------------------

def test_cloud_catalogue_lookup_and_filtering() -> None:
    # List all providers
    all_provs = cloud_catalogue.list_providers()
    assert len(all_provs) >= 15
    p_ids = [p.provider_id for p in all_provs]
    assert "aws" in p_ids
    assert "azure" in p_ids
    assert "gcp" in p_ids
    assert "cloudflare" in p_ids
    assert "digitalocean" in p_ids

    # Filter by category
    cloud_provs = cloud_catalogue.list_providers(category=CloudProviderCategory.CLOUD_INFRASTRUCTURE)
    assert all(p.category == CloudProviderCategory.CLOUD_INFRASTRUCTURE for p in cloud_provs)
    assert any(p.provider_id == "aws" for p in cloud_provs)

    cdn_provs = cloud_catalogue.list_providers(category=CloudProviderCategory.CDN_EDGE)
    assert any(p.provider_id == "cloudflare" for p in cdn_provs)
    assert any(p.provider_id == "fastly" for p in cdn_provs)

    # Lookup by ASN
    aws_by_asn = cloud_catalogue.find_by_asn(16509)
    assert aws_by_asn is not None
    assert aws_by_asn.provider_id == "aws"

    cf_by_asn = cloud_catalogue.find_by_asn(13335)
    assert cf_by_asn is not None
    assert cf_by_asn.provider_id == "cloudflare"

    # Match by alias / name
    assert cloud_catalogue.match_name_or_alias("Amazon.com, Inc.").provider_id == "aws"
    assert cloud_catalogue.match_name_or_alias("Google Cloud Platform").provider_id == "gcp"
    assert cloud_catalogue.match_name_or_alias("Microsoft Corporation").provider_id == "azure"


# ---------------------------------------------------------------------------
# 2. Official Cloud IP Range Dataset Matching Tests
# ---------------------------------------------------------------------------

def test_cloud_dataset_manager_ip_matching() -> None:
    # Cloudflare IP
    cf_match = cloud_dataset_manager.match_ip("1.1.1.1")
    assert cf_match is not None
    assert cf_match.provider_id == "cloudflare"

    cf_edge = cloud_dataset_manager.match_ip("104.16.123.45")
    assert cf_edge is not None
    assert cf_edge.provider_id == "cloudflare"

    # AWS CloudFront IP
    aws_cf = cloud_dataset_manager.match_ip("13.32.55.10")
    assert aws_cf is not None
    assert aws_cf.provider_id == "aws"
    assert aws_cf.service == "CLOUDFRONT"

    # AWS EC2 IP
    aws_ec2 = cloud_dataset_manager.match_ip("52.1.2.3")
    assert aws_ec2 is not None
    assert aws_ec2.provider_id == "aws"

    # GCP IP
    gcp_match = cloud_dataset_manager.match_ip("35.192.5.5")
    assert gcp_match is not None
    assert gcp_match.provider_id == "gcp"

    # Azure IP
    azure_match = cloud_dataset_manager.match_ip("20.1.2.3")
    assert azure_match is not None
    assert azure_match.provider_id == "azure"

    # Fastly IP
    fastly_match = cloud_dataset_manager.match_ip("151.101.65.140")
    assert fastly_match is not None
    assert fastly_match.provider_id == "fastly"

    # GitHub Pages IP
    gh_match = cloud_dataset_manager.match_ip("185.199.108.153")
    assert gh_match is not None
    assert gh_match.provider_id == "github_pages"

    # Private / Loopback IPs must return None
    assert cloud_dataset_manager.match_ip("127.0.0.1") is None
    assert cloud_dataset_manager.match_ip("10.0.0.1") is None
    assert cloud_dataset_manager.match_ip("192.168.1.1") is None
    assert cloud_dataset_manager.match_ip("169.254.169.254") is None


def test_cloud_dataset_manager_integrity_and_versioning() -> None:
    # List active datasets
    datasets = cloud_dataset_manager.list_datasets()
    assert len(datasets) >= 6

    cf_meta = cloud_dataset_manager.get_dataset_metadata("cloudflare")
    assert cf_meta is not None
    assert cf_meta.provider_id == "cloudflare"
    assert cf_meta.record_count > 0
    assert len(cf_meta.checksum_sha256) == 64  # Valid SHA-256

    # Comparison test
    diff = cloud_dataset_manager.compare_datasets("aws")
    assert diff["status"] in ("NO_PREVIOUS_VERSION", "COMPARISON_COMPLETE")


def test_cloud_dataset_manager_ssrf_safety() -> None:
    # Valid HTTPS endpoints allowed
    assert cloud_dataset_manager.validate_url_safety("https://ip-ranges.amazonaws.com/ip-ranges.json") is True
    assert cloud_dataset_manager.validate_url_safety("https://www.cloudflare.com/ips-v4/") is True

    # Insecure schemes disallowed
    assert cloud_dataset_manager.validate_url_safety("http://ip-ranges.amazonaws.com/ip-ranges.json") is False
    assert cloud_dataset_manager.validate_url_safety("ftp://example.com/ranges.json") is False

    # SSRF & Cloud Metadata endpoints strictly disallowed
    assert cloud_dataset_manager.validate_url_safety("https://169.254.169.254/latest/meta-data/") is False
    assert cloud_dataset_manager.validate_url_safety("https://metadata.google.internal/computeMetadata/v1/") is False
    assert cloud_dataset_manager.validate_url_safety("https://127.0.0.1:8000/ranges") is False
    assert cloud_dataset_manager.validate_url_safety("https://localhost/secret") is False
    assert cloud_dataset_manager.validate_url_safety("https://10.0.0.1/admin") is False


# ---------------------------------------------------------------------------
# 3. Hostname & DNS Pattern Matching Tests
# ---------------------------------------------------------------------------

def test_hostname_pattern_matcher_cnames() -> None:
    # CloudFront
    cf_res = pattern_matcher.match_hostname_or_cname("d111111abcdef8.cloudfront.net")
    assert len(cf_res) > 0
    assert cf_res[0].provider_id == "aws"
    assert cf_res[0].service_hint == CloudServiceCategory.CDN_EDGE_DELIVERY

    # S3 Object Storage
    s3_res = pattern_matcher.match_hostname_or_cname("my-bucket.s3.amazonaws.com")
    assert len(s3_res) > 0
    assert s3_res[0].provider_id == "aws"
    assert s3_res[0].service_hint == CloudServiceCategory.OBJECT_STORAGE

    # S3 Website Hosting
    s3_web = pattern_matcher.match_hostname_or_cname("site.s3-website-us-east-1.amazonaws.com")
    assert len(s3_web) > 0
    assert s3_web[0].service_hint == CloudServiceCategory.STATIC_WEB

    # Azure Front Door
    afd_res = pattern_matcher.match_hostname_or_cname("endpoint.azurefd.net")
    assert len(afd_res) > 0
    assert afd_res[0].provider_id == "azure"

    # Azure Blob Storage
    blob_res = pattern_matcher.match_hostname_or_cname("assets.blob.core.windows.net")
    assert len(blob_res) > 0
    assert blob_res[0].service_hint == CloudServiceCategory.OBJECT_STORAGE

    # Google App Engine
    gae_res = pattern_matcher.match_hostname_or_cname("my-app.appspot.com")
    assert len(gae_res) > 0
    assert gae_res[0].provider_id == "gcp"

    # Cloudflare Workers
    cf_worker = pattern_matcher.match_hostname_or_cname("my-service.workers.dev")
    assert len(cf_worker) > 0
    assert cf_worker[0].provider_id == "cloudflare"
    assert cf_worker[0].service_hint == CloudServiceCategory.SERVERLESS

    # Modern App Platforms: Vercel & Netlify
    v_res = pattern_matcher.match_hostname_or_cname("portfolio.vercel.app")
    assert len(v_res) > 0
    assert v_res[0].provider_id == "vercel"

    n_res = pattern_matcher.match_hostname_or_cname("docs.netlify.app")
    assert len(n_res) > 0
    assert n_res[0].provider_id == "netlify"

    # Non-cloud target returns empty
    assert pattern_matcher.match_hostname_or_cname("standard-internal-host.local") == []


def test_hostname_pattern_matcher_nameservers() -> None:
    # Amazon Route 53
    ns_aws = pattern_matcher.match_nameserver("ns-123.awsdns-12.com")
    assert ns_aws is not None
    assert ns_aws.provider_id == "aws"
    assert ns_aws.service_hint == CloudServiceCategory.MANAGED_DNS

    # Cloudflare DNS
    ns_cf = pattern_matcher.match_nameserver("dana.ns.cloudflare.com")
    assert ns_cf is not None
    assert ns_cf.provider_id == "cloudflare"

    # Azure DNS
    ns_azure = pattern_matcher.match_nameserver("ns1-01.azure-dns.com")
    assert ns_azure is not None
    assert ns_azure.provider_id == "azure"

    # Google Cloud DNS
    ns_gcp = pattern_matcher.match_nameserver("ns-cloud-a1.googledomains.com")
    assert ns_gcp is not None
    assert ns_gcp.provider_id == "gcp"


# ---------------------------------------------------------------------------
# 4. Multi-Role Infrastructure Classifier Tests
# ---------------------------------------------------------------------------

def test_cloud_classifier_multi_role_and_evidence() -> None:
    # Scenario: Domain fronted by CloudFront on AWS
    res_cf = cloud_classifier.classify(
        target="cdn.example.com",
        cnames=["d12345.cloudfront.net"],
        ips=["13.32.1.1"],
    )
    assert res_cf.primary_provider == "aws"
    assert res_cf.confidence_band in (ConfidenceBand.CONFIRMED_DATASET_MATCH, ConfidenceBand.STRONGLY_SUPPORTED)
    assert CloudServiceCategory.CDN_EDGE_DELIVERY in res_cf.service_categories
    assert InfrastructureRole.CDN_REVERSE_PROXY in res_cf.infrastructure_roles
    assert "Attribution Boundary" in res_cf.attribution_disclaimer or "does NOT establish legal ownership" in res_cf.attribution_disclaimer

    # Scenario: Cloudflare CDN fronting
    res_cf2 = cloud_classifier.classify(
        target="app.example.com",
        ips=["104.16.50.50"],
        http_headers={"server": "cloudflare", "cf-ray": "12345678-SJC"},
    )
    assert res_cf2.primary_provider == "cloudflare"
    assert res_cf2.provider_category == CloudProviderCategory.CDN_EDGE
    assert res_cf2.confidence_score >= 0.90


def test_cloud_classifier_conflict_detection() -> None:
    # Scenario: Conflicting evidence from 2 distinct cloud providers (e.g. AWS CNAME but GCP IP)
    res_conflict = cloud_classifier.classify(
        target="split.example.com",
        cnames=["my-app.elasticbeanstalk.com"], # AWS
        ips=["35.192.1.1"],                    # GCP
    )
    assert len(res_conflict.detected_providers) >= 2
    assert "aws" in res_conflict.detected_providers
    assert "gcp" in res_conflict.detected_providers
    assert len(res_conflict.conflicting_evidence) > 0


# ---------------------------------------------------------------------------
# 5. Graph Relationships & Historical Drift Tests
# ---------------------------------------------------------------------------

def test_cloud_relationship_builder() -> None:
    classification = cloud_classifier.classify(
        target="assets.example.com",
        cnames=["mybucket.s3.amazonaws.com"],
        ips=["52.1.1.1"],
    )
    rels = cloud_relationship_builder.extract_relationships(classification)
    assert len(rels) >= 2

    rel_types = [r["type"] for r in rels]
    assert "HOSTS" in rel_types
    assert "USES_STORAGE" in rel_types


def test_cloud_history_manager_drift_detection() -> None:
    # Snapshot 1: AWS hosting
    c1 = cloud_classifier.classify(target="drift.example.com", ips=["52.1.1.1"])
    drift_1 = cloud_history_manager.record_snapshot(c1)
    assert len(drift_1) == 0  # Initial baseline

    # Snapshot 2: Migrated to GCP
    c2 = cloud_classifier.classify(target="drift.example.com", ips=["35.192.1.1"])
    drift_2 = cloud_history_manager.record_snapshot(c2)
    assert len(drift_2) >= 1
    assert drift_2[0].change_type == "PROVIDER_MIGRATED"
    assert drift_2[0].previous_provider == "aws"
    assert drift_2[0].current_provider == "gcp"


# ---------------------------------------------------------------------------
# 6. Service Layer & Bulk Classification Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_cloud_service_orchestration() -> None:
    # Single target classification with simulated IP
    res = await cloud_service.classify_target("1.1.1.1")
    assert res.target == "1.1.1.1"
    assert res.primary_provider == "cloudflare"

    # Bulk classification
    targets = ["1.1.1.1", "52.1.2.3", "35.192.5.5"]
    bulk_res = await cloud_service.bulk_classify_targets(targets, concurrency=3)
    assert len(bulk_res) == 3
    provs = [r.primary_provider for r in bulk_res]
    assert "cloudflare" in provs
    assert "aws" in provs
    assert "gcp" in provs


# ---------------------------------------------------------------------------
# 7. CLI Command Tests
# ---------------------------------------------------------------------------

def test_cli_cloud_providers() -> None:
    res = runner.invoke(cli_app, ["cloud", "providers"])
    assert res.exit_code == 0
    assert "aws" in res.output
    assert "cloudflare" in res.output
    assert "gcp" in res.output


def test_cli_cloud_classify_ip() -> None:
    res = runner.invoke(cli_app, ["cloud", "classify", "1.1.1.1"])
    assert res.exit_code == 0
    assert "Cloudflare" in res.output
    assert "Attribution Boundary" in res.output


def test_cli_cloud_datasets_list() -> None:
    res = runner.invoke(cli_app, ["cloud", "datasets", "list"])
    assert res.exit_code == 0
    assert "CLOUDFLARE" in res.output
    assert "AWS" in res.output


def test_cli_cloud_datasets_status() -> None:
    res = runner.invoke(cli_app, ["cloud", "datasets", "status", "cloudflare"])
    assert res.exit_code == 0
    assert "cloudflare" in res.output.lower()
    assert "SHA-256" in res.output


def test_cli_cloud_datasets_compare() -> None:
    res = runner.invoke(cli_app, ["cloud", "datasets", "compare", "aws"])
    assert res.exit_code == 0
    assert "Status" in res.output


def test_cli_cloud_history() -> None:
    res = runner.invoke(cli_app, ["cloud", "history", "nonexistent.example.com"])
    assert res.exit_code == 0


# ---------------------------------------------------------------------------
# 8. REST API Route Tests
# ---------------------------------------------------------------------------

def test_api_cloud_providers() -> None:
    resp = client.get("/api/v1/cloud/providers")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 15
    ids = [p["provider_id"] for p in data]
    assert "aws" in ids
    assert "cloudflare" in ids


def test_api_cloud_provider_detail() -> None:
    resp = client.get("/api/v1/cloud/providers/aws")
    assert resp.status_code == 200
    data = resp.json()
    assert data["provider_id"] == "aws"
    assert data["name"] == "Amazon Web Services"


def test_api_cloud_classify_get() -> None:
    resp = client.get("/api/v1/cloud/classify/1.1.1.1")
    assert resp.status_code == 200
    data = resp.json()
    assert data["target"] == "1.1.1.1"
    assert data["primary_provider"] == "cloudflare"
    assert "Attribution Boundary" in data["attribution_disclaimer"] or "does NOT establish legal ownership" in data["attribution_disclaimer"]


def test_api_cloud_classify_post() -> None:
    payload = {
        "target": "cdn.example.com",
        "cnames": ["d123.cloudfront.net"],
        "ips": ["13.32.1.1"],
        "enable_datasets": True,
        "enable_patterns": True,
    }
    resp = client.post("/api/v1/cloud/classify", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["target"] == "cdn.example.com"
    assert data["primary_provider"] == "aws"
    assert "CDN_EDGE_DELIVERY" in data["service_categories"]


def test_api_cloud_datasets() -> None:
    resp = client.get("/api/v1/cloud/datasets")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 6


def test_api_cloud_dataset_detail() -> None:
    resp = client.get("/api/v1/cloud/datasets/cloudflare")
    assert resp.status_code == 200
    data = resp.json()
    assert data["provider_id"] == "cloudflare"
    assert data["record_count"] > 0
