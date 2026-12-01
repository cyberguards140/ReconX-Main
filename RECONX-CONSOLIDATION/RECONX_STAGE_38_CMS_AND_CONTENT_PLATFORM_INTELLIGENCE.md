# ReconX Stage 38 — CMS and Content Platform Intelligence

## 1. Coverage (`8` Built-In Rules, `8` Catalogue Entries)

Controlled via `tech_intel.enable_cms_detection` (`--detect-cms / --no-detect-cms`):

- **WordPress** (`WordPress Foundation`): `cms.wp.meta` (`<meta name="generator" content="WordPress 6.5.2">`) extracting `EXPLICIT_DISCLOSED` versions, corroborated cleanly by `cms.wp.html` (`/wp-content/(?:themes|plugins)/`, `/wp-includes/js/`, `/wp-json/`).
- **Drupal** (`Drupal Association`): `X-Generator: Drupal ...` (`cms.drupal.header`) and `Drupal.settings` / `/sites/default/files/` (`cms.drupal.html`).
- **Joomla**, **Shopify** (`X-ShopId`), **Ghost**, and **Strapi** (`X-Powered-By: Strapi`).

All CMS rules operate strictly over passive HTML/HTTP observations without fuzzing admin paths or triggering active vulnerability checks.
