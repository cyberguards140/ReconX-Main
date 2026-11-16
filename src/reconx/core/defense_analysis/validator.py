class DefenseValidator:
    """Evaluates proposed attack paths against known defensive postures."""

    def evaluate_path(self, path: dict) -> dict:
        severity = path.get("severity", "LOW")
        entry = path.get("entry_node")

        # In a real environment, this cross-references the WAF/Security configurations
        # Here we apply logical defense estimation
        status = "VULNERABLE"
        mitigations = []

        if entry and hasattr(entry, "value") and "admin" in str(entry.value):
            mitigations.append("Ensure VPN/Zero-Trust requirement for /admin routes")
            mitigations.append("Implement robust JWT validation")

        elif entry and hasattr(entry, "type") and getattr(entry.type, "value", None) == "SECRET":
            mitigations.append("Rotate secret immediately")
            mitigations.append("Remove hardcoded keys from JS bundles")

        else:
            mitigations.append("Implement strict rate-limiting")

        return {
            "path_id": path["path_id"],
            "defense_status": status,
            "recommended_mitigations": mitigations,
            "residual_risk": severity,
        }


defense_validator = DefenseValidator()
