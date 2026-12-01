# ReconX Stage 38 — CSS and Asset Fingerprinting

## 1. Implementation (`ingestion.py`, `rules.py`)

- **CSS Rules (`7` `css_pattern_regex` rules)**:
  - `css.tailwind.asset`: `Tailwind CSS` (matches `tailwindcss v...`, `--tw-ring-offset`, `--tw-bg-opacity`)
  - `css.bootstrap.asset`: `Bootstrap` (banner & `/bootstrap-*.css` versioned filenames)
  - `css.bulma.asset`, `css.foundation.asset`, `css.mui.js` (`Material UI`), `css.chakra.js` (`Chakra UI`), `css.antd.js` (`Ant Design`).
- **Asset URL & Source-Map Signatures (`13` `asset_path_regex` rules)**:
  - Identifies `/_next/static/`, `/_app/immutable/` (SvelteKit), `jquery-X.Y.Z.min.js`, `dayjs`, `.ts/.tsx` & `tsconfig` source maps (`TypeScript`), and analytics/CDN script URLs.
- **Asset Scope Isolation**: Every evidence signal emitted by `_scan_asset_text` attaches `TechScopeLevel.ASSET` and populates `asset_associations` on the correlated `TechDetectionRecord`, unless overridden by `enable_asset_level_detection=False`.
- **Byte & Asset Limits**: Controlled via `max_assets_processed` (default `2,000`) and `max_response_metadata_bytes`.
