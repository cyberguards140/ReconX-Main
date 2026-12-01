# STAGE 43 — Domain & DNS Normalization

**Reused Dependencies:** Stage 9 `DomainNormalizer` (PSL / `tldextract`), IDNA Punycode (`idna`), & Stage 13 conventions.

## Rules Enforced & Tested (`test_stage43_domain_dns_and_network_normalization`)

| Entity Type | Normalization Rules | Preserved Distinctions |
|---|---|---|
| `root_domain` | Strips URL/port/trailing dot, lowercases, Punycode-normalizes IDN, resolves PSL root domain (`example.com`). | Keeps registrable domains separate (`example.co.uk` vs `example.com`). |
| `subdomain` / `hostname` / `fqdn` / `nameserver` | Strips scheme/port/trailing dot (`API.EXAMPLE.COM.` -> `api.example.com`), unifies IDN Unicode & `xn--` Punycode (`bücher.example` == `xn--bcher-kva.example`). | Keeps wildcard `*.example.com` and distinct subdomain depths separate. |
| `vhost` | Lowercases virtual hostname while optionally binding `(ip, port)` context (`vhost:app.local@10.0.0.1:443`). | Avoids merging distinct IP/port vhosts prematurely. |
| `dns_record` / `mx_record` / `txt_record` / `caa_record` | Normalizes RRTYPE uppercase (`A`, `AAAA`, `MX`, `TXT`, `CAA`), FQDN lowercase, IP rdata canonical (`::ffff:`/IPv6), MX `priority target`, TXT whitespace cleanup. | Keeps `MX` vs `TXT` vs `CAA` and distinct `rdata` values strictly separate while preserving TTL metadata. |
