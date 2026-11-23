"""
Unit & Integration Test Suite for ReconX Stage 11
Subdomain Permutation, Alteration & Intelligent Candidate Generation.
Validates token vocabulary, pattern extraction, transformation rules,
candidate generation, budget caps, explainable scoring, DNS validation,
wildcard correlation, segregated ingestion, CLI commands, and REST API routes.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app
from reconx.cli.main import app as cli_app
from reconx.core.domain.models import WildcardDetectionResult, WildcardStatus
from reconx.core.permutations import (
    BasePermutationRule,
    CandidateDNSValidator,
    CandidateGenerator,
    CandidateIngestionService,
    CandidateStatus,
    EnvironmentSwapRule,
    ExtractedToken,
    NamingPatternExtractor,
    NumericMutationRule,
    PermutationBudget,
    PermutationCandidate,
    PermutationCoordinator,
    PermutationExecutionResult,
    PermutationPreview,
    PermutationRuleDefinition,
    PermutationRuleRegistry,
    PrefixMutationRule,
    RegionMutationRule,
    RuleCategory,
    SuffixMutationRule,
    TokenCategory,
    TokenRegistry,
    candidate_dns_validator,
    candidate_generator,
    candidate_ingestion_service,
    permutation_coordinator,
    permutation_rule_registry,
    token_registry,
)
from reconx.core.permutations.scorer import CandidateScorer, candidate_scorer


# =============================================================================
# 1. Token Registry & Semantic Vocabulary Tests
# =============================================================================

def test_token_registry_vocabularies():
    reg = TokenRegistry()
    envs = reg.get_tokens(TokenCategory.ENVIRONMENT)
    services = reg.get_tokens(TokenCategory.SERVICE)
    regions = reg.get_tokens(TokenCategory.REGION)
    nums = reg.get_tokens(TokenCategory.NUMERIC)
    vers = reg.get_tokens(TokenCategory.VERSION)

    assert "dev" in envs and "prod" in envs and "staging" in envs
    assert "api" in services and "auth" in services and "vpn" in services
    assert "us-east" in regions and "eu-west" in regions
    assert "1" in nums and "01" in nums
    assert "v1" in vers and "v2" in vers


def test_token_registry_classification_and_custom_extension():
    reg = TokenRegistry()

    assert reg.categorize_token("dev") == TokenCategory.ENVIRONMENT
    assert reg.categorize_token("api") == TokenCategory.SERVICE
    assert reg.categorize_token("us-west") == TokenCategory.REGION
    assert reg.categorize_token("v3") == TokenCategory.VERSION
    assert reg.categorize_token("42") == TokenCategory.NUMERIC
    assert reg.categorize_token("foobarxyz") == TokenCategory.GENERIC

    # Add custom tokens
    reg.add_custom_tokens(TokenCategory.ENVIRONMENT, ["canary", "ephemeral"])
    assert "canary" in reg.get_tokens(TokenCategory.ENVIRONMENT)
    assert reg.categorize_token("canary") == TokenCategory.ENVIRONMENT


# =============================================================================
# 2. Naming Pattern Extractor Tests
# =============================================================================

def test_naming_pattern_extractor():
    extractor = NamingPatternExtractor()
    seeds = [
        "dev-api.example.com",
        "stage-api.example.com",
        "prod-auth.example.com",
        "us-east-vpn.example.com",
        "app01.example.com",
    ]

    tokens_map = extractor.extract_from_seeds(seeds, root_domain="example.com")
    assert TokenCategory.ENVIRONMENT in tokens_map
    assert TokenCategory.SERVICE in tokens_map

    env_tokens = [t.token for t in tokens_map[TokenCategory.ENVIRONMENT]]
    assert "dev" in env_tokens or "stage" in env_tokens or "prod" in env_tokens

    service_tokens = [t.token for t in tokens_map[TokenCategory.SERVICE]]
    assert "api" in service_tokens or "auth" in service_tokens or "vpn" in service_tokens

    # Verify frequency tracking
    for t in tokens_map[TokenCategory.SERVICE]:
        if t.token == "api":
            assert t.frequency == 2
            assert "dev-api.example.com" in t.source_hostnames
            assert "stage-api.example.com" in t.source_hostnames


# =============================================================================
# 3. Permutation Transformation Rules Tests
# =============================================================================

def test_prefix_and_suffix_mutation_rules():
    extracted = {
        TokenCategory.ENVIRONMENT: [
            ExtractedToken(token="dev", category=TokenCategory.ENVIRONMENT, frequency=2),
            ExtractedToken(token="stage", category=TokenCategory.ENVIRONMENT, frequency=1),
        ],
        TokenCategory.SERVICE: [
            ExtractedToken(token="api", category=TokenCategory.SERVICE, frequency=3),
        ],
    }
    budget = PermutationBudget(max_candidates_per_seed=20)

    # Prefix rule
    prefix_rule = PrefixMutationRule()
    prefixes = prefix_rule.generate("auth", extracted, budget)
    assert any("dev-auth" in p or "devauth" in p for p in prefixes)
    assert any("stage-auth" in p or "stageauth" in p for p in prefixes)

    # Suffix rule
    suffix_rule = SuffixMutationRule()
    suffixes = suffix_rule.generate("auth", extracted, budget)
    assert any("auth-dev" in s or "authdev" in s for s in suffixes)
    assert any("auth-prod" in s or "authprod" in s for s in suffixes)


def test_environment_swap_rule():
    extracted = {}
    budget = PermutationBudget(max_candidates_per_seed=20)
    swap_rule = EnvironmentSwapRule()

    # Swap dev-api
    swapped = swap_rule.generate("dev-api", extracted, budget)
    assert "prod-api" in swapped
    assert "stage-api" in swapped
    assert "dev-api" not in swapped

    # Swap api.staging
    swapped_staging = swap_rule.generate("api.staging", extracted, budget)
    assert any("api.prod" in s or "api.production" in s for s in swapped_staging)

    # Non-environment label returns empty
    non_env = swap_rule.generate("randomtarget", extracted, budget)
    assert non_env == []


def test_numeric_and_region_mutation_rules():
    extracted = {}
    budget = PermutationBudget(max_candidates_per_seed=20, max_numeric_range=3)

    # Numeric rule with existing digits
    num_rule = NumericMutationRule()
    num_cands = num_rule.generate("app01", extracted, budget)
    assert "app02" in num_cands
    assert "app03" in num_cands

    # Numeric rule without digits (appends)
    num_cands_no_digits = num_rule.generate("portal", extracted, budget)
    assert "portal1" in num_cands_no_digits
    assert "portal2" in num_cands_no_digits

    # Region rule
    reg_rule = RegionMutationRule()
    reg_cands = reg_rule.generate("us-east-vpn", extracted, budget)
    assert any("us-west" in c for c in reg_cands)
    assert any("eu-west" in c for c in reg_cands)


def test_permutation_rule_registry():
    reg = permutation_rule_registry
    rules = reg.list_rules()
    assert len(rules) >= 5

    prefix_rule = reg.get_rule("prefix_mutation")
    assert prefix_rule is not None
    assert prefix_rule.enabled is True

    # Toggle rule
    reg.set_rule_enabled("prefix_mutation", False)
    assert prefix_rule.enabled is False
    reg.set_rule_enabled("prefix_mutation", True)
    assert prefix_rule.enabled is True


# =============================================================================
# 4. Candidate Generator & Budget Caps Tests
# =============================================================================

def test_candidate_generator_rfc1035_and_budget_enforcement():
    generator = candidate_generator
    target = "example.com"
    seeds = ["api.example.com", "dev-auth.example.com"]

    budget = PermutationBudget(
        max_total_candidates=15,
        max_candidates_per_seed=8,
    )

    candidates = generator.generate_candidates(target, seeds, budget=budget)
    assert len(candidates) <= budget.max_total_candidates
    assert all(c.root_domain == "example.com" for c in candidates)
    assert all(c.candidate_domain.endswith(".example.com") for c in candidates)

    # Ensure no seed duplicates
    cand_domains = {c.candidate_domain for c in candidates}
    for s in seeds:
        assert s not in cand_domains

    # Check RFC 1035 validity
    for c in candidates:
        assert len(c.candidate_domain) <= 253
        assert len(c.subdomain_label) <= 63
        assert not c.subdomain_label.startswith("-")
        assert not c.subdomain_label.endswith("-")


def test_candidate_generator_restricted_scope_filtering():
    generator = candidate_generator
    # Seeds containing loopback / metadata
    seeds = ["127.0.0.1", "169.254.169.254", "normal.example.com"]
    candidates = generator.generate_candidates("example.com", seeds)

    for c in candidates:
        assert "127.0.0.1" not in c.candidate_domain
        assert "169.254.169.254" not in c.candidate_domain


# =============================================================================
# 5. Candidate Scorer Tests
# =============================================================================

def test_candidate_scorer_prioritization_and_rationales():
    scorer = candidate_scorer
    extracted = {
        TokenCategory.ENVIRONMENT: [
            ExtractedToken(token="stage", category=TokenCategory.ENVIRONMENT, frequency=5),
        ]
    }

    cands = [
        PermutationCandidate(
            candidate_domain="stage-api.example.com",
            root_domain="example.com",
            subdomain_label="stage-api",
            rule_id="environment_swap",
            rule_category=RuleCategory.ENVIRONMENT_SWAP,
        ),
        PermutationCandidate(
            candidate_domain="verylongunrelatedlabelstringherexyz123.example.com",
            root_domain="example.com",
            subdomain_label="verylongunrelatedlabelstringherexyz123",
            rule_id="prefix_mutation",
            rule_category=RuleCategory.PREFIX,
        ),
    ]

    scored = scorer.score_candidates(cands, extracted)
    assert len(scored) == 2
    # Highest score first
    assert scored[0].candidate_domain == "stage-api.example.com"
    assert scored[0].score > scored[1].score
    assert len(scored[0].score_rationale) > 0


# =============================================================================
# 6. Candidate DNS Validation & Wildcard Correlation Tests
# =============================================================================

@pytest.mark.asyncio
async def test_dns_validation_resolvable_and_wildcard():
    validator = candidate_dns_validator

    cands = [
        PermutationCandidate(
            candidate_domain="live-app.example.com",
            root_domain="example.com",
            subdomain_label="live-app",
            rule_id="prefix_mutation",
            rule_category=RuleCategory.PREFIX,
        ),
        PermutationCandidate(
            candidate_domain="wildcard-catch.example.com",
            root_domain="example.com",
            subdomain_label="wildcard-catch",
            rule_id="suffix_mutation",
            rule_category=RuleCategory.SUFFIX,
        ),
        PermutationCandidate(
            candidate_domain="nxdomain-app.example.com",
            root_domain="example.com",
            subdomain_label="nxdomain-app",
            rule_id="prefix_mutation",
            rule_category=RuleCategory.PREFIX,
        ),
    ]

    mock_wc_res = WildcardDetectionResult(
        domain="example.com",
        has_wildcard=True,
        wildcard_ips=["192.0.2.100"],
        status=WildcardStatus.CONFIRMED_WILDCARD,
    )

    with patch.object(validator.wildcard_detector, "detect", new_callable=AsyncMock) as mock_detect:
        mock_detect.return_value = mock_wc_res

        async def mock_resolve_dns(cand, sem, timeout, nameservers, wc_map):
            if "live-app" in cand.candidate_domain:
                cand.validation_status = CandidateStatus.RESOLVABLE
                cand.resolved_ips = ["93.184.216.34"]
                cand.dns_records = {"A": ["93.184.216.34"]}
                cand.is_wildcard = False
                cand.score = 0.95
            elif "wildcard-catch" in cand.candidate_domain:
                cand.validation_status = CandidateStatus.WILDCARD_ASSOCIATED
                cand.resolved_ips = ["192.0.2.100"]
                cand.dns_records = {"A": ["192.0.2.100"]}
                cand.is_wildcard = True
            else:
                cand.validation_status = CandidateStatus.NON_RESOLVABLE
                cand.is_wildcard = False
            return cand

        with patch.object(validator, "_validate_single", side_effect=mock_resolve_dns):
            validated = await validator.validate_candidates(cands, filter_wildcards=True)

            assert len(validated) == 3
            live = next(c for c in validated if "live-app" in c.candidate_domain)
            assert live.validation_status == CandidateStatus.RESOLVABLE
            assert live.is_wildcard is False
            assert live.resolved_ips == ["93.184.216.34"]

            wc = next(c for c in validated if "wildcard-catch" in c.candidate_domain)
            assert wc.validation_status == CandidateStatus.WILDCARD_ASSOCIATED
            assert wc.is_wildcard is True

            nx = next(c for c in validated if "nxdomain" in c.candidate_domain)
            assert nx.validation_status == CandidateStatus.NON_RESOLVABLE


# =============================================================================
# 7. Segregated Ingestion Service Tests
# =============================================================================

@pytest.mark.asyncio
async def test_segregated_ingestion_service():
    service = candidate_ingestion_service

    candidates = [
        PermutationCandidate(
            candidate_domain="confirmed.example.com",
            root_domain="example.com",
            subdomain_label="confirmed",
            rule_id="environment_swap",
            rule_category=RuleCategory.ENVIRONMENT_SWAP,
            validation_status=CandidateStatus.RESOLVABLE,
            resolved_ips=["93.184.216.34"],
            is_wildcard=False,
            score=0.95,
        ),
        PermutationCandidate(
            candidate_domain="speculative.example.com",
            root_domain="example.com",
            subdomain_label="speculative",
            rule_id="prefix_mutation",
            rule_category=RuleCategory.PREFIX,
            validation_status=CandidateStatus.NON_RESOLVABLE,
            is_wildcard=False,
            score=0.55,
        ),
        PermutationCandidate(
            candidate_domain="wc.example.com",
            root_domain="example.com",
            subdomain_label="wc",
            rule_id="suffix_mutation",
            rule_category=RuleCategory.SUFFIX,
            validation_status=CandidateStatus.WILDCARD_ASSOCIATED,
            is_wildcard=True,
            score=0.40,
        ),
    ]

    with patch("reconx.core.permutations.ingestion.async_session_factory") as mock_session_ctx, \
         patch("reconx.core.permutations.ingestion.UnifiedIngestionPipeline") as mock_pipeline_cls:
        mock_session = AsyncMock()
        mock_session.add = MagicMock()
        mock_session_ctx.return_value.__aenter__.return_value = mock_session
        mock_pipeline = AsyncMock()
        mock_pipeline_cls.return_value = mock_pipeline

        res = await service.ingest_candidates(candidates, project_id="test-proj")
        assert res["confirmed_ingested"] == 1
        assert res["unvalidated_persisted"] == 2
        mock_pipeline.ingest_single.assert_awaited_once()


# =============================================================================
# 8. Permutation Coordinator End-to-End Tests
# =============================================================================

@pytest.mark.asyncio
async def test_permutation_coordinator_preview():
    coord = permutation_coordinator
    preview = await coord.preview(
        target="example.com",
        seeds=["api.example.com", "auth.example.com"],
        budget=PermutationBudget(max_total_candidates=10),
    )

    assert isinstance(preview, PermutationPreview)
    assert preview.target == "example.com"
    assert preview.root_domain == "example.com"
    assert preview.seed_count == 2
    assert preview.estimated_candidate_count > 0
    assert len(preview.sample_candidates) > 0
    assert "prefix_mutation" in preview.active_rules


@pytest.mark.asyncio
async def test_permutation_coordinator_generate_and_validate():
    coord = permutation_coordinator

    with patch.object(coord.ingestion, "ingest_candidates", new_callable=AsyncMock) as mock_ingest:
        mock_ingest.return_value = {"confirmed_ingested": 1, "unvalidated_persisted": 3}

        result = await coord.generate_and_validate(
            target="example.com",
            seeds=["api.example.com"],
            budget=PermutationBudget(max_total_candidates=10),
            validate_dns=False,
            persist=True,
        )

        assert isinstance(result, PermutationExecutionResult)
        assert result.target == "example.com"
        assert result.total_generated > 0
        assert len(result.rule_breakdown) > 0
        mock_ingest.assert_awaited_once()


# =============================================================================
# 9. CLI Subsystem Tests
# =============================================================================

def test_permutation_cli_commands():
    runner = CliRunner()

    # 1. Rules command
    res_rules = runner.invoke(cli_app, ["permutation", "rules", "--json"])
    assert res_rules.exit_code == 0
    assert "prefix_mutation" in res_rules.output
    assert "environment_swap" in res_rules.output

    # 2. Tokens command
    res_tokens = runner.invoke(cli_app, ["permutation", "tokens", "--category", "environment"])
    assert res_tokens.exit_code == 0
    assert "dev" in res_tokens.output
    assert "prod" in res_tokens.output

    # 3. Preview command
    res_preview = runner.invoke(cli_app, ["permutation", "preview", "example.com", "--seeds", "api.example.com", "--max-candidates", "5"])
    assert res_preview.exit_code == 0
    assert "Permutation Dry-Run Preview" in res_preview.output
    assert "example.com" in res_preview.output

    # 4. Generate command
    with patch("reconx.core.permutations.coordinator.permutation_coordinator.generate_and_validate", new_callable=AsyncMock) as mock_gen:
        mock_gen.return_value = PermutationExecutionResult(
            target="example.com",
            root_domain="example.com",
            total_generated=5,
            total_validated=5,
            resolvable_count=1,
            unresolved_count=4,
            wildcard_count=0,
            out_of_scope_count=0,
            execution_duration_ms=45.2,
            confirmed_discoveries=[
                PermutationCandidate(
                    candidate_domain="dev-api.example.com",
                    root_domain="example.com",
                    subdomain_label="dev-api",
                    rule_id="prefix_mutation",
                    rule_category=RuleCategory.PREFIX,
                    validation_status=CandidateStatus.RESOLVABLE,
                    resolved_ips=["93.184.216.34"],
                    score=0.95,
                )
            ],
            rule_breakdown={"prefix_mutation": 5},
        )
        res_generate = runner.invoke(cli_app, ["permutation", "generate", "example.com", "--no-validate-dns"])
        assert res_generate.exit_code == 0
        assert "Subdomain Permutation Dossier" in res_generate.output
        assert "dev-api.example.com" in res_generate.output


# =============================================================================
# 10. REST API Routes Tests
# =============================================================================

def test_permutation_api_endpoints():
    client = TestClient(app)

    # 1. GET /api/v1/permutations/rules
    res_rules = client.get("/api/v1/permutations/rules")
    assert res_rules.status_code == 200
    rules_data = res_rules.json()
    assert any(r["rule_id"] == "prefix_mutation" for r in rules_data)
    assert any(r["rule_id"] == "environment_swap" for r in rules_data)

    # 2. GET /api/v1/permutations/tokens
    res_tokens = client.get("/api/v1/permutations/tokens?category=environment")
    assert res_tokens.status_code == 200
    toks_data = res_tokens.json()
    assert "environment" in toks_data
    assert "dev" in toks_data["environment"]

    # 3. POST /api/v1/permutations/tokens (custom tokens)
    res_add_tok = client.post(
        "/api/v1/permutations/tokens",
        json={"category": "environment", "tokens": ["sandbox-alpha", "preview-test"]},
    )
    assert res_add_tok.status_code == 200
    assert res_add_tok.json()["status"] == "success"

    # 4. POST /api/v1/permutations/preview
    res_preview = client.post(
        "/api/v1/permutations/preview",
        json={"target": "example.com", "seeds": ["api.example.com"], "budget": {"max_total_candidates": 10}},
    )
    assert res_preview.status_code == 200
    preview_json = res_preview.json()
    assert preview_json["target"] == "example.com"
    assert preview_json["estimated_candidate_count"] > 0
    assert len(preview_json["sample_candidates"]) > 0

    # 5. POST /api/v1/permutations/generate
    with patch("reconx.core.permutations.coordinator.permutation_coordinator.generate_and_validate", new_callable=AsyncMock) as mock_gen:
        mock_gen.return_value = PermutationExecutionResult(
            target="example.com",
            root_domain="example.com",
            total_generated=2,
            total_validated=2,
            resolvable_count=1,
            unresolved_count=1,
            wildcard_count=0,
            out_of_scope_count=0,
            execution_duration_ms=32.0,
            confirmed_discoveries=[],
            unresolved_candidates=[],
            rule_breakdown={"prefix_mutation": 2},
        )
        res_gen = client.post(
            "/api/v1/permutations/generate",
            json={"target": "example.com", "seeds": ["api.example.com"], "validate_dns": False},
        )
        assert res_gen.status_code == 200
        gen_json = res_gen.json()
        assert gen_json["target"] == "example.com"
        assert gen_json["total_generated"] == 2
