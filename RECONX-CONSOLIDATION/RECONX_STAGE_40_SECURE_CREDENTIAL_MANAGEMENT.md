# ReconX Stage 40 — Secure Credential Management & AES-256-GCM Vault Report

**Source:** [secrets_vault.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/secrets_vault.py) (`LocalSecretVault`, `SecretVaultKeyError`), [security.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/security.py) (`mask_secret`, `redact_secrets_from_text`), [persistence.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/persistence.py) (`ext_provider_credential_refs`)

---

## 1. Encryption & Key Separation Architecture
- **Cipher & KDF:** Authenticated `AES-256-GCM` (`cryptography.hazmat.primitives.ciphers.aead.AESGCM`) with Associated Authenticated Data `b"reconx-stage40-vault-v1"`, per-record 16-byte random salt (`salt_b64`) and 12-byte random nonce (`nonce_b64`), and 256-bit key derived via `PBKDF2HMAC(SHA256, iterations=120_000)`.
- **Strict Separation:** SQLite table `ext_provider_credential_refs` stores **ONLY** `ciphertext_b64`, `nonce_b64`, `salt_b64`, `key_version`, and `masked_preview` (e.g. `VT-K************7788`). Zero plaintext columns exist in `p400_31`.
- **External Key Storage:** Master key resolved exclusively in priority order: (1) explicit override, (2) `RECONX_EXT_SECRET_KEY` / `RECONX_SECRET_KEY` environment variable, (3) `0o600` key file `data/.ext_intel_master_key`.
- **Zero Plaintext Fallback:** Missing or wrong master keys raise `SecretVaultKeyError` cleanly upon decryption (`validate_credential` surfaces clean error without leaking ciphertexts or crashing unrelated providers).
- **Environment Variable Fallback (`ENV_CREDENTIAL_HINTS`):** Supports `VT_API_KEY`, `SHODAN_API_KEY`, `CENSYS_API_ID`+`CENSYS_API_SECRET`, `ABUSECH_AUTH_KEY`, etc. directly from process env without persisting plaintext into SQLite.

## 2. Verification Summary
- Passed `test_stage40_vault_aes256gcm_rotation_deletion_env_and_key_loss`: encryption, rotation (`rotated_at` update), key-loss failure (`SecretVaultKeyError`), deletion across RAM + SQLite, and env-var resolution without DB write.
- Passed `test_stage40_rest_api_auth_routes_and_dashboard_v2` & `test_stage40_cli_all_commands_and_json_cleanliness`: confirmed zero plaintext or ciphertext returned over REST JSON or printed on CLI stdout.
