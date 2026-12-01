# ReconX Stage 36 — Sensitivity Classification Report

## 1. Conservative Heuristic Classification (`security.py`)

`classify_sensitivity` labels parameters descriptively using `SensitivityLabel` without claiming confirmed vulnerabilities or exploitable leaks:

| `SensitivityLabel` | Trigger Heuristics & Word Lists |
|---|---|
| `authentication_related` | `authorization`, `proxy-authorization`, `x-api-key`, `api_key`, `apikey`, `token`, `access_token`, `refresh_token`, `id_token`, `password`, `passwd`, `pwd`, `secret`, `client_secret`, `private_key`, `credential`, `signature`, `jwt`, `bearer`, `x-auth-token`, etc. |
| `session_related` | `session`, `sessionid`, `session_id`, `jsessionid`, `phpsessid`, `sid`, `cookie`, `set-cookie`, `csrf`, `xsrf`, `nonce`, `state` |
| `personal_data_candidate` | `email`, `phone`, `mobile`, `ssn`, `dob`, `birth_date`, `address`, `street`, `zipcode`, `postal_code`, `first_name`, `last_name`, `credit_card`, `card_number`, `cvv`, `iban`, `latitude`, `longitude`, `geolocation` (checked against name & `structural_path`) |
| `internal_metadata_candidate` | `file`, `filepath`, `filename`, `path`, `dir`, `redirect`, `redirect_uri`, `next`, `return_url`, `callback`, `dest`, `url`, `uri`, `host`, `internal_id`, `tenant_id`, `org_id`, `debug`, `trace` |
| `potentially_sensitive` | Custom researcher-supplied names via `--sensitive-name` (`ParameterConfig.custom_sensitive_names`) |
| `no_sensitivity_signal` | Benign names (`page`, `sort`, `limit`, `city`, etc.) |
| `unknown` | Empty or stripped identifier |

Every label retains `sensitivity_reasons: List[str]` for complete human auditability. Can be suppressed on non-secret metadata classification via `--no-classify-sensitivity`, though mandatory secret value redaction stays enforced unconditionally.
