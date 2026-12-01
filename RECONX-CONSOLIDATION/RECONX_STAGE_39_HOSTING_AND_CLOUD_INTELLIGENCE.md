# ReconX Stage 39 — Hosting & Cloud Intelligence Report

**Source:** [rules.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/rules.py#L84-L103), [ingestion.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/ingestion.py#L232-L353)

## 1. Hosting, Cloud IaaS & Managed Platform Separation
- **Cloud Providers (`4`):** AWS, Microsoft Azure, GCP, Oracle Cloud Infrastructure.
- **Hosting Providers (`6`):** DigitalOcean, Vultr, Linode / Akamai Cloud, Hetzner Online, OVHcloud, Scaleway.
- **Managed Platforms (`7`):** Cloudflare Pages / Workers, Vercel (`X-Vercel-Id`, `cname.vercel-dns.com`), Netlify (`X-Nf-Request-Id`), Render (`X-Render-Origin-Server`), Fly.io (`Fly-Request-Id`), Railway, GitHub Pages (`.github.io`).
- **Evidence Correlation:** Combines Stage 14 ASN/RDAP ownership (`IPNetworkDossier`) with Stage 15 curated CIDR ranges (`cloud_dataset_manager`), DNS CNAMEs, and HTTP platform headers.

## 2. Verification & Limitations
- Verified in `test_stage39_multi_stage_reuse_and_conservative_origin_edge` (`hetzner` AS24940 attributed on `origin.corp.example`, distinct from Cloudflare edge on `app.corp.example`) and tested across CLI (`hosting`) & API (`/hosting`).
- Does not treat CDN edge ASNs (e.g. AS13335 Cloudflare or CloudFront CIDRs) as customer origin hosting.
