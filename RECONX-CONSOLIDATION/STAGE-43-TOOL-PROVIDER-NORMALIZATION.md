# STAGE 43 — External Provider & Tool Ecosystem Normalization

- **External Providers (`provider_identity`, `provider_observation`, `external_source_record`):** Namespaces every record cleanly by `(provider_id, query_type, source_record_id_or_hash)` so Stage 40 `shodan:rec-1` and `censys:rec-1` NEVER collide and independent provider confidences/timestamps remain accessible.
- **Stage 42 Tool Health Entities (`tool_identity`, `executable_identity`, `tool_version`, `adapter_identity`, `health_check_record`, `dependency_identity`):** Normalizes tool slugs (`subfinder`, `httpx`) cleanly while preserving POSIX filesystem case on resolved paths (`executable_identity:tool_id|os.path.normpath(path)`) so identity collisions (`python-httpx` in venv vs PD `httpx`) remain strictly distinct.
