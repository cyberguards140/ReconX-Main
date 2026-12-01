# STAGE 45 — Universal Change Taxonomy

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## 8 Change Families & 95 Change Types

Stage 45 defines `95` typed `ChangeType` enums spanning `8` `ChangeFamily` domains: `asset_lifecycle`, `domain_dns`, `network`, `web`, `javascript_api`, `technology`, `infrastructure`, and `relationship`.

Families are cleanly filterable via CLI `--family`, API `change_family`, and Dashboard V2 `#s45FamilySelect`.
