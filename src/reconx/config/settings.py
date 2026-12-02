import os
import secrets
from pathlib import Path

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseModel):
    name: str = "ReconX"
    env: str = "development"
    debug: bool = False
    auto_reload: bool = False
    secure_cookies: bool = False


class DatabaseSettings(BaseModel):
    url: str = "sqlite+aiosqlite:///reconx.db"


DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:8001",
    "http://127.0.0.1:8001",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]


class SecuritySettings(BaseModel):
    jwt_secret: str = ""
    cors_origins: list[str] = Field(default_factory=lambda: list(DEFAULT_CORS_ORIGINS))


class PluginSettings(BaseModel):
    dir: str = "plugins"


class LoggingSettings(BaseModel):
    level: str = "INFO"


class DockerSettings(BaseModel):
    enabled: bool = False


class AutonomySettings(BaseModel):
    level: int = 1  # 0: Observe, 1: Recommend, 2: Auto-Analyze, 3: Controlled Verify, 4: Continuous Adaptive
    adaptive_testing: bool = False
    automatic_verification: bool = False
    automatic_submission: bool = False
    max_adaptive_iterations: int = 3
    prompt_injection_defense: bool = True


class IntelligenceSettings(BaseModel):
    enabled: bool = True
    autonomy: AutonomySettings = Field(default_factory=AutonomySettings)
    hypotheses_enabled: bool = True
    learning_enabled: bool = True
    attack_path_analysis: bool = True
    regression_detection: bool = True
    analyst_queue: bool = True


class AISettings(BaseModel):
    enabled: bool = False
    copilot_enabled: bool = False
    ai_actions_enabled: bool = False
    ai_network_access: bool = False
    provider: str = "deterministic"
    model: str = "mock-grounded-v1"
    max_requests_per_assessment: int = 100
    max_tokens_per_request: int = 8000
    timeout_seconds: int = 60
    daily_budget: float = 10.0


class ProgramSettings(BaseModel):
    enabled: bool = True


class CampaignSettings(BaseModel):
    enabled: bool = True


class SubmissionSettings(BaseModel):
    enabled: bool = True
    automatic_submission: bool = False


class ExternalIntegrationSettings(BaseModel):
    enabled: bool = False


class ResearchSettings(BaseModel):
    automated_actions: bool = False


class WorkerSettings(BaseModel):
    enabled: bool = True
    heartbeat_interval_sec: int = 15
    lease_timeout_sec: int = 300
    lost_worker_threshold_sec: int = 60
    concurrency: int = 10
    auth_token_secret: str = "horizon-worker-default-secret"


class QueueSettings(BaseModel):
    backend: str = "memory"  # memory, database, redis
    max_retries: int = 3
    visibility_timeout_sec: int = 300
    dead_letter_enabled: bool = True


class EventBusSettings(BaseModel):
    backend: str = "memory"
    deduplication_window_sec: int = 60
    replay_enabled: bool = True


class StorageSettings(BaseModel):
    backend: str = "local"  # local, s3
    local_path: str = "artifacts/evidence"
    s3_bucket: str = "horizon-evidence"
    retention_days: int = 90


class DistributedRateLimitSettings(BaseModel):
    global_rps: int = 100
    org_rps: int = 50
    project_rps: int = 25
    target_rps: int = 5
    per_host_rate_limit: int = 10
    enabled: bool = True


class ObservabilitySettings(BaseModel):
    structured_logs: bool = True
    metrics_enabled: bool = True
    tracing_enabled: bool = True


class FeatureFlagsSettings(BaseModel):
    distributed_workers: bool = True
    circuit_breakers: bool = True
    ssrf_protection: bool = True
    event_replay: bool = True
    advanced_search: bool = True


class Settings(BaseSettings):
    # Core app fields mapped flat for ENV override
    app_name: str = Field("ReconX", alias="APP_NAME")
    app_env: str = Field("development", alias="APP_ENV")
    debug: bool = Field(False, alias="DEBUG")
    auto_reload: bool = Field(False, alias="AUTO_RELOAD")
    secure_cookies: bool = Field(False, alias="SECURE_COOKIES")
    database_url: str = Field("sqlite+aiosqlite:///reconx.db", alias="DATABASE_URL")
    jwt_secret: str = Field("", alias="JWT_SECRET")
    log_level: str = Field("INFO", alias="LOG_LEVEL")
    cors_origins: str = Field(",".join(DEFAULT_CORS_ORIGINS), alias="RECONX_CORS_ORIGINS")

    # Phase 7 AI & Intelligence ENV overrides
    horizon_intelligence_enabled: bool = Field(False, alias="HORIZON_INTELLIGENCE_ENABLED")
    horizon_ai_enabled: bool = Field(False, alias="HORIZON_AI_ENABLED")
    horizon_ai_provider: str = Field("deterministic", alias="HORIZON_AI_PROVIDER")
    horizon_ai_model: str = Field("mock-grounded-v1", alias="HORIZON_AI_MODEL")
    horizon_ai_max_requests: int = Field(100, alias="HORIZON_AI_MAX_REQUESTS")
    horizon_ai_timeout: int = Field(60, alias="HORIZON_AI_TIMEOUT")
    horizon_ai_daily_budget: float = Field(10.0, alias="HORIZON_AI_DAILY_BUDGET")

    # Phase 8 Bug Bounty Operations ENV overrides
    horizon_programs_enabled: bool = Field(True, alias="HORIZON_PROGRAMS_ENABLED")
    horizon_campaigns_enabled: bool = Field(True, alias="HORIZON_CAMPAIGNS_ENABLED")
    horizon_submission_enabled: bool = Field(True, alias="HORIZON_SUBMISSION_ENABLED")
    horizon_automatic_submission: bool = Field(False, alias="HORIZON_AUTOMATIC_SUBMISSION")
    horizon_external_integrations_enabled: bool = Field(False, alias="HORIZON_EXTERNAL_INTEGRATIONS_ENABLED")
    horizon_ai_program_assistance: bool = Field(False, alias="HORIZON_AI_PROGRAM_ASSISTANCE")
    horizon_research_automated_actions: bool = Field(False, alias="HORIZON_RESEARCH_AUTOMATED_ACTIONS")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @property
    def app(self) -> AppSettings:
        return AppSettings(
            name=self.app_name,
            env=self.app_env,
            debug=self.debug,
            auto_reload=self.auto_reload,
            secure_cookies=self.secure_cookies,
        )

    @property
    def database(self) -> DatabaseSettings:
        return DatabaseSettings(url=self.database_url)

    @property
    def security(self) -> SecuritySettings:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return SecuritySettings(jwt_secret=self.jwt_secret, cors_origins=origins)

    @property
    def logging(self) -> LoggingSettings:
        return LoggingSettings(level=self.log_level)

    @property
    def plugins(self) -> PluginSettings:
        return PluginSettings()

    @property
    def intelligence(self) -> IntelligenceSettings:
        return IntelligenceSettings(enabled=self.horizon_intelligence_enabled)

    @property
    def ai(self) -> AISettings:
        return AISettings(
            enabled=self.horizon_ai_enabled,
            copilot_enabled=self.horizon_ai_enabled,
            provider=self.horizon_ai_provider,
            model=self.horizon_ai_model,
            max_requests_per_assessment=self.horizon_ai_max_requests,
            timeout_seconds=self.horizon_ai_timeout,
            daily_budget=self.horizon_ai_daily_budget,
        )

    @property
    def programs(self) -> ProgramSettings:
        return ProgramSettings(enabled=self.horizon_programs_enabled)

    @property
    def campaigns(self) -> CampaignSettings:
        return CampaignSettings(enabled=self.horizon_campaigns_enabled)

    @property
    def submission(self) -> SubmissionSettings:
        return SubmissionSettings(
            enabled=self.horizon_submission_enabled,
            automatic_submission=self.horizon_automatic_submission,
        )

    @property
    def external_integrations(self) -> ExternalIntegrationSettings:
        return ExternalIntegrationSettings(enabled=self.horizon_external_integrations_enabled)

    @property
    def research(self) -> ResearchSettings:
        return ResearchSettings(automated_actions=self.horizon_research_automated_actions)

    @property
    def workers(self) -> WorkerSettings:
        return WorkerSettings()

    @property
    def queue(self) -> QueueSettings:
        return QueueSettings()

    @property
    def event_bus(self) -> EventBusSettings:
        return EventBusSettings()

    @property
    def storage(self) -> StorageSettings:
        return StorageSettings()

    @property
    def rate_limit(self) -> DistributedRateLimitSettings:
        return DistributedRateLimitSettings()

    @property
    def observability(self) -> ObservabilitySettings:
        return ObservabilitySettings()

    @property
    def feature_flags(self) -> FeatureFlagsSettings:
        return FeatureFlagsSettings()


BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent


def load_settings() -> Settings:
    env = os.getenv("RECONX_ENV", "development")
    config_file = Path(f"config/{env}.yaml")
    if not config_file.exists():
        config_file = BASE_DIR / f"config/{env}.yaml"

    kwargs = {}
    if config_file.exists():
        with open(config_file) as f:
            yaml_config = yaml.safe_load(f) or {}

            # Map nested yaml to flat fields
            app_cfg = yaml_config.get("app", {})
            if "name" in app_cfg:
                kwargs["app_name"] = app_cfg["name"]
            if "env" in app_cfg:
                kwargs["app_env"] = app_cfg["env"]
            if "debug" in app_cfg:
                kwargs["debug"] = app_cfg["debug"]
            if "auto_reload" in app_cfg:
                kwargs["auto_reload"] = app_cfg["auto_reload"]
            if "secure_cookies" in app_cfg:
                kwargs["secure_cookies"] = app_cfg["secure_cookies"]

            db_cfg = yaml_config.get("database", {})
            if "url" in db_cfg:
                kwargs["database_url"] = db_cfg["url"]

            log_cfg = yaml_config.get("logging", {})
            if "level" in log_cfg:
                kwargs["log_level"] = log_cfg["level"]

    # Environment variables have highest precedence over file configuration
    if os.getenv("DATABASE_URL"):
        kwargs["database_url"] = os.getenv("DATABASE_URL")
    if os.getenv("APP_ENV"):
        kwargs["app_env"] = os.getenv("APP_ENV")
    if os.getenv("JWT_SECRET"):
        kwargs["jwt_secret"] = os.getenv("JWT_SECRET")
    elif os.getenv("HORIZON_JWT_SECRET"):
        kwargs["jwt_secret"] = os.getenv("HORIZON_JWT_SECRET")
    else:
        app_env = kwargs.get("app_env", os.getenv("APP_ENV", "development"))
        if app_env == "production":
            kwargs["jwt_secret"] = ""
        else:
            secret_file = BASE_DIR / "data" / ".jwt_secret"
            try:
                if secret_file.exists():
                    # Keep persisted development signing material owner-readable only.
                    os.chmod(secret_file, 0o600)
                    val = secret_file.read_text(encoding="utf-8").strip()
                    if len(val) >= 32 and val.lower() not in {
                        "password123", "secret", "admin", "reconx", "changeme", "test",
                        "c4f8a9e2d1b74a3f8c5e6d0a7b9c2e1f4a8b0c3d5e7f9a1b3c5d7e9f1a3b5c7d",
                        "production_random_secret_at_least_32_characters_long", "insecure-default", "default"
                    }:
                        kwargs["jwt_secret"] = val
                if "jwt_secret" not in kwargs:
                    secret_file.parent.mkdir(parents=True, exist_ok=True)
                    new_sec = secrets.token_hex(32)
                    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
                    fd = os.open(str(secret_file), flags, 0o600)
                    with os.fdopen(fd, "w", encoding="utf-8") as f:
                        f.write(new_sec)
                    os.chmod(secret_file, 0o600)
                    kwargs["jwt_secret"] = new_sec
            except Exception as exc:
                raise RuntimeError(
                    "Unable to securely read or create the development JWT secret file; "
                    "correct its permissions or provide JWT_SECRET."
                ) from exc
    if os.getenv("LOG_LEVEL"):
        kwargs["log_level"] = os.getenv("LOG_LEVEL")
    debug_env = os.getenv("DEBUG")
    if debug_env is not None:
        kwargs["debug"] = debug_env.lower() in ("true", "1", "yes")
    if os.getenv("RECONX_CORS_ORIGINS"):
        kwargs["cors_origins"] = os.getenv("RECONX_CORS_ORIGINS")

    settings_instance = Settings(**kwargs)
    raw_db = settings_instance.database_url
    if raw_db.startswith("sqlite+aiosqlite:///") and not raw_db.startswith("sqlite+aiosqlite:////"):
        rel = raw_db[len("sqlite+aiosqlite:///"):]
        settings_instance.database_url = f"sqlite+aiosqlite:///{BASE_DIR / rel}"
    elif raw_db.startswith("sqlite:///") and not raw_db.startswith("sqlite:////"):
        rel = raw_db[len("sqlite:///"):]
        settings_instance.database_url = f"sqlite:///{BASE_DIR / rel}"

    return settings_instance


settings = load_settings()
