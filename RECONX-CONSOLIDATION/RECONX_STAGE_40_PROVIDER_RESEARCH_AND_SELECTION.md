# ReconX Stage 40 — External Intelligence Provider Research & Selection Report

**Research Basis:** Official provider documentation & existing ReconX source audit (`2026-11-28`). Unverified limits or enterprise pricing are explicitly marked rather than invented.

---

## 1. Comprehensive Provider Research Evaluation Matrix (`25` Evaluated Candidates)

| Provider ID | Name | Categories | Base URL & Verified Endpoints | Auth Mechanism | Documented Free Tier & Limits | Classification & Rationale |
|---|---|---|---|---|---|---|
| `crtsh` | crt.sh CT Logs | CT, Domain | `https://crt.sh/?q=%25.{domain}&output=json` (`GET`) | None (`requires_credentials=False`) | Free community DB; no official limit, ~5s spacing recommended to avoid HTTP 502/504 | **Existing integration to reuse** + **Recommended** (Stage 10/17 engine) |
| `alienvault_otx` | AlienVault OTX | Threat, Domain, URL | `https://otx.alienvault.com/api/v1/indicators/domain/{d}/passive_dns`, `/url_list`, `/general`, `/IPv4/{ip}/general` | `X-OTX-API-KEY` header (optional for basic public, recommended) | Free community account & public community rate limits | **Existing integration to reuse** + **Recommended** |
| `urlscan` | urlscan.io | URL Historical, Tech/Infra, Reputation | `https://urlscan.io/api/v1/search/?q=domain:{d}` (`GET`); submission `POST /scan/` gated behind disclosure opt-in | `API-Key` header (optional for search, required for scan submit) | Public search ~60 req/min noted; higher with free/paid API key | **Existing integration to reuse** + **Recommended** (read-only default) |
| `wayback` | Internet Archive CDX | URL Historical | `https://web.archive.org/cdx/search/cdx` (`GET`) | None | Free public archive; ~15 req/min recommended | **Existing integration to reuse** + **Recommended** |
| `commoncrawl` | Common Crawl Index | URL Historical | `https://index.commoncrawl.org/collinfo.json` (`GET`) | None | Free public archive | **Existing integration to reuse** + **Recommended** |
| `hackertarget` | HackerTarget Host Search | Domain, DNS | `https://api.hackertarget.com/hostsearch/?q={d}` (`GET`) | None / optional API key | Free public tier (~20 req/min) | **Existing integration to reuse** + **Optional** |
| `threatminer` | ThreatMiner | Domain, Threat | `https://api.threatminer.org/v2/domain.php?q={d}&rt=5` (`GET`) | None | Public community rate limits | **Existing integration to reuse** + **Optional** |
| `rdap_org` | RDAP.org | Domain, IP/ASN | `https://rdap.org/domain/{d}` (`GET`) | None | Public RFC 7480 registry lookup | **Existing integration to reuse** |
| `google_dns` | Google Public DNS DoH | DNS Intelligence | `https://dns.google/resolve?name={d}&type={t}` (`GET`) | None | Public JSON DoH resolver (live DNS, not passive DNS history) | **Recommended** |
| `cloudflare_doh` | Cloudflare DNS DoH | DNS Intelligence | `https://cloudflare-dns.com/dns-query?name={d}&type={t}` (`GET`, `Accept: application/dns-json`) | None | Public JSON DoH resolver (live DNS, not history) | **Recommended** |
| `ripestat` | RIPEstat Data API | IP & ASN | `https://stat.ripe.net/data/network-info/data.json`, `/announced-prefixes/data.json`, `/bgp-state/data.json` | None | Free public RIPE NCC research datasets | **Recommended** (replaces unstable BGPView) |
| `ipinfo` | ipinfo.io | IP & ASN, Tech/Infra | `https://ipinfo.io/{ip}/json` (`GET`) | Bearer token or `?token=` | IPinfo Lite free account: 50,000 req/month (100k w/ attribution); keyless 1,000/day shared | **Recommended** (**Requires credentials** recommended) |
| `ip2location` | IP2Location.io | IP & ASN | `https://api.ip2location.io/v2/?ip={ip}` (`GET`) | `ip2location-api-key` header / `key` | Keyless 1,000/day; free registered API key 50,000/month | **Optional** (**Requires credentials** for full fields) |
| `certspotter` | SSLMate Cert Spotter v1 | CT | `https://api.certspotter.com/v1/issuances?domain={d}&include_subdomains=true` | `Authorization: Bearer {key}` or Basic Auth | Limited evaluation unauthenticated; paid tiers per SSLMate plan | **Recommended** (optional auth / key recommended) |
| `securitytrails` | SecurityTrails v1 | Domain, DNS History, Infra | `https://api.securitytrails.com/v1/ping`, `/account/usage`, `/domain/{d}`, `/domain/{d}/subdomains`, `/history/{d}/dns/{t}` | `APIKEY` header | Limited free eval quota on verified signup; paid commercial plans; HTTP 429 on quota/rate limit | **Recommended** (**Requires credentials**, limited free / paid) |
| `whoisxml` | WhoisXML API | Domain, DNS History | `https://subdomains-api.whoisxmlapi.com/api/v1`, `dnshistory.whoisxmlapi.com/api/v1` | `apiKey` parameter / header | 500 free credits on signup (1–5 credits/query); credit packs paid | **Optional** (**Requires credentials**) |
| `dnsdumpster` | DNSdumpster Official API | Domain, DNS | `https://api.dnsdumpster.com/domain/{domain}` (`GET`) | `X-API-Key` header | Free: 50 req/day & 50 records/req; Plus ($49/yr+) up to 200 records; requires attribution | **Optional** (**Requires credentials**) |
| `shodan` | Shodan REST API | Internet Assets, Infra | `https://api.shodan.io/api-info`, `/shodan/host/{ip}`, `/dns/domain/{d}`, `/shodan/host/search` | `key` credential (`param`) | Passive index; API access & search credits require free/paid Shodan membership | **Recommended** (**Requires credentials**, credits for bulk search) |
| `censys` | Censys Search API v2 | Internet Assets, CT | `https://search.censys.io/api/v2/hosts/{ip}`, `/v2/hosts/search`, `/v2/certificates/{sha256}` | HTTP Basic (`API_ID` + `API_SECRET`) | Tiered concurrency (1+ free, 25 paid); 25 RPS IP leaky bucket (`429`/`503`) | **Recommended** (**Requires credentials** — dual key+secret) |
| `virustotal` | VirusTotal API v3 | Reputation, Domain, URL | `https://www.virustotal.com/api/v3/domains/{d}`, `/ip_addresses/{ip}`, `/urls/{id}` (`GET`) | `x-apikey` header | Free public key: strictly **4 req/min & 500 req/day** | **Recommended** (**Requires credentials**; submit gated) |
| `abuseipdb` | AbuseIPDB API v2 | Reputation, IP | `https://api.abuseipdb.com/api/v2/check?ipAddress={ip}&maxAgeInDays=90` (`GET`) | `Key` header (`Accept: application/json`) | Free registered API key tier (daily quota varies by verification) | **Recommended** (**Requires credentials**) |
| `urlhaus` | URLhaus (abuse.ch) | Reputation, URL | `https://urlhaus-api.abuse.ch/v1/` (`POST`) (`url`, `host`) | `Auth-Key` header (free auth.abuse.ch registration) | Free community use with mandatory `Auth-Key` | **Recommended** (**Requires credentials** via free registration) |
| `threatfox` | ThreatFox (abuse.ch) | Reputation, IoC | `https://threatfox-api.abuse.ch/api/v1/` (`POST` `{query}`) | `Auth-Key` header (free auth.abuse.ch registration) | Free community use with mandatory `Auth-Key` | **Recommended** (**Requires credentials** via free registration) |
| `maxmind` | MaxMind GeoIP2 / GeoLite2 | IP & ASN | `https://geoip.maxmind.com` / `geolite.info` | Account ID + License Key (Basic Auth) | Paid prepaid queries / GeoLite2 free account (`30` DB downloads/24h; web API 429 on error burst) | **Optional** (`Requires credentials` + subscription/DB) |
| `zoomeye` | ZoomEye API | Internet Assets | `https://api.zoomeye.ai` (`API-KEY` header) | `API-KEY` header | Point-based credits (`1-2 RPS`); paid credit packages for deep search | **Optional** (`Requires paid points` for scale) |
| `fofa` | FOFA API v1 | Internet Assets | `https://fofa.info/api/v1/` | `email` + `key` | **Requires paid subscription** & F-coin deduction | **Optional** (`Requires paid subscription`; disabled default) |
| `domaintools` | DomainTools API | Domain Intelligence | Enterprise APIs (`Iris`, `DNSDB`) | Enterprise API key/HMAC | Enterprise quote pricing; lower tiers web UI only | **Not suitable** as free/personal default |
| `bgpview` | BGPView | IP & ASN | Legacy `https://api.bgpview.io/` | None | Documented uptime instability / deprecation in ecosystem | **Not suitable** (superseded by `RIPEstat`) |

---

## 2. Privacy, Terms & Ethical Boundaries Adopted
1. **No Auto-Registration or Payments:** Users supply their own keys cleanly via CLI, API, or `env`.
2. **Disclosure Confirmation Gate:** Public submission endpoints (`POST` to VirusTotal/urlscan active scan) remain strictly disabled (`enable_public_submissions=False`) unless explicitly enabled AND scope disclosure is confirmed; private IPs (`RFC1918`, loopback, link-local), `.local`, `.internal`, cookies, auth headers, and bodies are NEVER transmitted to external providers.
3. **Retention Differentiation:** Raw provider payloads respect configurable cache/retention TTLs (`respect_provider_retention_limits=True`) without erasing native ReconX provenance.
4. **No Fake Support:** Offline / keyless tests use deterministic mock HTTP transports so regression never consumes live quotas or fails offline.
