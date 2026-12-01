# STAGE 45 — Domain & DNS History

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Domain, Subdomain & Semantic RRSet Evolution

Tracks `new_hostname`, `changed_a_record`, `changed_aaaa_record`, `changed_cname`, `changed_mx`, `changed_ns`, `changed_txt`, `changed_caa`, and meaningful `changed_ttl` cutovers while normalizing RDATA sets (`semantic_set`) so record ordering permutations produce zero false changes.
