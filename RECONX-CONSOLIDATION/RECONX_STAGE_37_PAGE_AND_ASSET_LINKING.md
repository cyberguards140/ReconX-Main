# ReconX Stage 37 — Page & Asset Linking Report

## 1. Upstream Sources Linked
`StageCommunicationIngestor.collect_all` correlates pages and scripts from four complementary ReconX stages plus manual inputs:
1. **Stage 30 (`application_structure_service`)**: Imports `ApplicationPage`, `PageComponentCategory`, `ApplicationResource`, and referenced JS assets into `PageIdentity` & `FrontendAssetIdentity`.
2. **Stage 31 (`asset_intelligence_service`)**: Imports `WebAsset` script/chunk/source-map categories, SHA-256 content hashes, library identifications, and third-party flags.
3. **Stage 32 (`js_discovery_service`)**: Imports `JsAssetInventoryItem` (`script_category`, `hosting_classification`, `framework`, `source_map_url`, `referring_pages`) and links page IDs onto `FrontendAssetIdentity.page_ids`.
4. **Stage 33 (`js_endpoint_service`) & Manual Inputs**: Associates static scripts/inline blocks (`raw_js_sources`, `raw_pages`) cleanly by `normalized_url` (with query tokens redacted).

## 2. Orphaned Asset Auditing
Any discovered frontend JavaScript asset (`asset.asset_id`) that yields zero call sites during extraction is explicitly recorded as `UnmatchedKind.ASSET_WITHOUT_API_REFS` (`PossibleExplanation.NOT_DISCOVERED`) rather than silently dropped.
