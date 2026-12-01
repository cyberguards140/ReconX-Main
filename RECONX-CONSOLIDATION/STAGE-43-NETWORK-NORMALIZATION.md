# STAGE 43 — Network, IP, CIDR, ASN & Service Normalization

**Reused Dependencies:** Stage 39 `normalize_ip_address` & Python `ipaddress` module.

## Rules Enforced & Tested

- **`ipv4` & `ipv6`:** Strips enclosing `[...]` & IPv6 zone IDs (`%eth0`), unwraps IPv4-mapped IPv6 (`::ffff:192.0.2.1` -> `ipv4:192.0.2.1`), compresses IPv6 per RFC 5952 (`2001:0db8:0000:0000:0000:0000:0000:0001` == `[2001:db8::1]` -> `ipv6:2001:db8::1`), records `rfc_scope` (`PUBLIC`, `PRIVATE`, `LOOPBACK`, etc.). Invalid tokens (`999.999.999.999`) fail safely cleanly.
- **`cidr`:** Canonicalizes network ranges via `ipaddress.ip_network(..., strict=False)` retaining version and prefix length.
- **`asn` & `as_org`:** Extracts numeric 32-bit ASN (`as13335` -> `AS13335`), rejects zero/overflow values, normalizes organization names without losing case-insensitive matching key.
- **`network_service` / `port` / `protocol` / `service_banner`:** Keys services deterministically on `host:port/protocol` (`80/tcp`, `443/tcp`, and `53/udp` remain 3 separate entities when `preserve_port_protocol_distinction=True`); banner hashes distinguish banner observations without conflating distinct ports.
