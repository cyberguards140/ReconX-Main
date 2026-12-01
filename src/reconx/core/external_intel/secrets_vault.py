"""
ReconX Stage 40 — Authenticated AES-256-GCM Local Secret Vault & Environment Credential Resolver.

Security guarantees (Section 8):
- Never stores plaintext secrets in source code, Git, logs, exports, API responses, or SQLite columns.
- Derives 256-bit keys via PBKDF2-HMAC-SHA256 from an external master key (`RECONX_EXT_SECRET_KEY`,
  `RECONX_SECRET_KEY`, or `0o600` file `data/.ext_intel_master_key`) kept strictly separate from SQLite DB.
- NEVER silently falls back to plaintext if ciphertext cannot be decrypted or the master key is missing;
  raises `SecretVaultKeyError` cleanly.
"""

from __future__ import annotations

import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
from typing import Dict, List, Optional, Tuple

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from reconx.core.external_intel.models import AuthScheme, CredentialRef
from reconx.core.external_intel.security import mask_secret, register_runtime_secret


class SecretVaultKeyError(RuntimeError):
    """Raised explicitly when the encryption key is missing or ciphertext fails authenticated decryption."""


_DEFAULT_KEY_FILE = Path(__file__).resolve().parents[4] / "data" / ".ext_intel_master_key"

ENV_CREDENTIAL_HINTS: Dict[str, List[str]] = {
    "securitytrails": ["RECONX_EXT_SECURITYTRAILS_KEY", "SECURITYTRAILS_API_KEY"],
    "whoisxml": ["RECONX_EXT_WHOISXML_KEY", "WHOISXML_API_KEY"],
    "dnsdumpster": ["RECONX_EXT_DNSDUMPSTER_KEY", "DNSDUMPSTER_API_KEY"],
    "ipinfo": ["RECONX_EXT_IPINFO_TOKEN", "IPINFO_TOKEN"],
    "ip2location": ["RECONX_EXT_IP2LOCATION_KEY", "IP2LOCATIONIO_API_KEY"],
    "certspotter": ["RECONX_EXT_CERTSPOTTER_KEY", "CERTSPOTTER_API_KEY"],
    "shodan": ["RECONX_EXT_SHODAN_KEY", "SHODAN_API_KEY"],
    "censys": ["RECONX_EXT_CENSYS_CREDENTIALS", "CENSYS_API_ID"],
    "urlscan": ["RECONX_EXT_URLSCAN_KEY", "URLSCAN_API_KEY"],
    "virustotal": ["RECONX_EXT_VIRUSTOTAL_KEY", "VT_API_KEY", "VIRUSTOTAL_API_KEY"],
    "abuseipdb": ["RECONX_EXT_ABUSEIPDB_KEY", "ABUSEIPDB_API_KEY"],
    "alienvault_otx": ["RECONX_EXT_OTX_KEY", "OTX_API_KEY"],
    "urlhaus": ["RECONX_EXT_URLHAUS_KEY", "ABUSECH_AUTH_KEY", "URLHAUS_AUTH_KEY"],
    "threatfox": ["RECONX_EXT_THREATFOX_KEY", "ABUSECH_AUTH_KEY", "THREATFOX_AUTH_KEY"],
}


def _derive_key(master_secret: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=120_000,
    )
    return kdf.derive(master_secret.encode("utf-8"))


class LocalSecretVault:
    """Manages encrypted credential envelopes in memory/SQLite without plaintext persistence."""

    def __init__(self, key_file: Optional[Path] = None, master_key_override: Optional[str] = None) -> None:
        self._key_file = key_file or _DEFAULT_KEY_FILE
        self._master_override = master_key_override
        self._records: Dict[str, Tuple[CredentialRef, Dict[str, str]]] = {}

    def _get_or_init_master_key(self, *, create_if_missing: bool) -> str:
        if self._master_override:
            return self._master_override
        env_key = os.getenv("RECONX_EXT_SECRET_KEY") or os.getenv("RECONX_SECRET_KEY")
        if env_key and len(env_key.strip()) >= 16:
            return env_key.strip()

        if self._key_file.exists():
            raw = self._key_file.read_text(encoding="utf-8").strip()
            if len(raw) < 16:
                raise SecretVaultKeyError(
                    f"Corrupted or undersized encryption key file at '{self._key_file}'. No plaintext fallback allowed."
                )
            return raw

        if not create_if_missing:
            raise SecretVaultKeyError(
                f"External secret vault key unavailable (missing env RECONX_EXT_SECRET_KEY and key file '{self._key_file}')."
            )

        self._key_file.parent.mkdir(parents=True, exist_ok=True)
        generated = secrets.token_hex(32)
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
        fd = os.open(str(self._key_file), flags, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(generated)
        return generated

    def encrypt_secret_payload(self, fields: Dict[str, str]) -> Dict[str, str]:
        if not fields or not any(str(v or "").strip() for v in fields.values()):
            raise ValueError("Cannot store empty credential payload.")
        master = self._get_or_init_master_key(create_if_missing=True)
        salt = os.urandom(16)
        nonce = os.urandom(12)
        aes = AESGCM(_derive_key(master, salt))
        plaintext = json.dumps({k: str(v).strip() for k, v in fields.items()}, sort_keys=True).encode("utf-8")
        ct = aes.encrypt(nonce, plaintext, b"reconx-stage40-vault-v1")
        for v in fields.values():
            register_runtime_secret(v)
        return {
            "ciphertext_b64": base64.b64encode(ct).decode("ascii"),
            "nonce_b64": base64.b64encode(nonce).decode("ascii"),
            "salt_b64": base64.b64encode(salt).decode("ascii"),
            "key_version": "aes256gcm-v1",
        }

    def decrypt_secret_payload(self, envelope: Dict[str, str]) -> Dict[str, str]:
        master = self._get_or_init_master_key(create_if_missing=False)
        try:
            salt = base64.b64decode(envelope["salt_b64"])
            nonce = base64.b64decode(envelope["nonce_b64"])
            ct = base64.b64decode(envelope["ciphertext_b64"])
            aes = AESGCM(_derive_key(master, salt))
            pt = aes.decrypt(nonce, ct, b"reconx-stage40-vault-v1")
            parsed = json.loads(pt.decode("utf-8"))
            for v in parsed.values():
                register_runtime_secret(str(v))
            return {str(k): str(v) for k, v in parsed.items()}
        except SecretVaultKeyError:
            raise
        except Exception as exc:
            raise SecretVaultKeyError(
                "Failed to decrypt stored credential with active encryption key; refusing plaintext fallback."
            ) from exc

    def set_credential(
        self,
        provider_id: str,
        fields: Dict[str, str],
        *,
        auth_scheme: AuthScheme = AuthScheme.HEADER_KEY,
        label: str = "default",
    ) -> Tuple[CredentialRef, Dict[str, str]]:
        clean_fields = {k: str(v).strip() for k, v in fields.items() if v and str(v).strip()}
        if not clean_fields:
            raise ValueError("Credential fields cannot be empty.")

        primary_val = next(iter(clean_fields.values()))
        if any(c in primary_val for c in ("\r", "\n", "\x00")):
            raise ValueError("Credential contains illegal control characters.")

        envelope = self.encrypt_secret_payload(clean_fields)
        prev = self._records.get(provider_id)
        now = datetime.now(timezone.utc)
        cred_ref = CredentialRef(
            cred_ref_id=prev[0].cred_ref_id if prev else f"ecred-{provider_id}",
            provider_id=provider_id,
            credential_label=label,
            auth_scheme=auth_scheme,
            source_kind="encrypted_vault",
            masked_preview=mask_secret(primary_val),
            key_version=envelope["key_version"],
            is_active=True,
            is_valid_format=len(primary_val) >= 6,
            created_at=prev[0].created_at if prev else now,
            rotated_at=now if prev else None,
        )
        self._records[provider_id] = (cred_ref, envelope)
        return cred_ref, envelope

    def load_stored_envelope(self, cred_ref: CredentialRef, envelope: Dict[str, str]) -> None:
        self._records[cred_ref.provider_id] = (cred_ref, envelope)

    def resolve_secret_fields(self, provider_id: str) -> Tuple[Optional[Dict[str, str]], Optional[CredentialRef]]:
        rec = self._records.get(provider_id)
        if rec is not None:
            cred_ref, envelope = rec
            if not cred_ref.is_active:
                return None, cred_ref
            return self.decrypt_secret_payload(envelope), cred_ref

        # Environment fallback without storing secret in DB
        for env_name in ENV_CREDENTIAL_HINTS.get(provider_id, []):
            val = os.getenv(env_name)
            if val and val.strip():
                v = val.strip()
                register_runtime_secret(v)
                if provider_id == "censys" and env_name == "CENSYS_API_ID":
                    sec = (os.getenv("CENSYS_API_SECRET") or "").strip()
                    if not sec:
                        continue
                    register_runtime_secret(sec)
                    return {"api_id": v, "api_secret": sec}, CredentialRef(
                        cred_ref_id=f"ecred-env-{provider_id}",
                        provider_id=provider_id,
                        credential_label="environment",
                        auth_scheme=AuthScheme.BASIC_AUTH,
                        source_kind="environment",
                        masked_preview=mask_secret(v),
                        env_var_name=f"{env_name}+CENSYS_API_SECRET",
                    )
                return {"api_key": v}, CredentialRef(
                    cred_ref_id=f"ecred-env-{provider_id}",
                    provider_id=provider_id,
                    credential_label="environment",
                    source_kind="environment",
                    masked_preview=mask_secret(v),
                    env_var_name=env_name,
                )
        return None, None

    def get_masked_status(self, provider_id: str) -> Optional[CredentialRef]:
        rec = self._records.get(provider_id)
        if rec is not None:
            return rec[0]
        _, env_ref = self.resolve_secret_fields(provider_id)
        return env_ref

    def list_masked_statuses(self) -> List[CredentialRef]:
        return [ref for ref, _ in self._records.values()]

    def delete_credential(self, provider_id: str) -> bool:
        return self._records.pop(provider_id, None) is not None
