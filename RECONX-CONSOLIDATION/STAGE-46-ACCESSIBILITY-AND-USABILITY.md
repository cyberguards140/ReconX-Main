# STAGE 46 — Accessibility & Usability

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Non-Mouse & Color-Independent Access

- `#attackSurfaceCanvas` provides `tabindex="0"`, ARIA `role="region"` / `aria-label`, keyboard zoom (`+`/`-`), reset (`0`), and pan (`ArrowLeft/Right/Up/Down`).
- Non-color edge encodings (`solid`, `dashed`, `dotted`, `double_wave` + `[DIRECT]`, `[DERIVED]`, `[INFERRED]`, `[CONFLICT!]`, `[UNOBSERVED]`) guarantee color never conveys status alone.
- `#stage46Workbench` Accessible Nodes & Edges Table provides a full HTML table alternative with keyboard-focusable inspection controls.
