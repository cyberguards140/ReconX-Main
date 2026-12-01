# ReconX Stage 38 — Frontend Framework Intelligence

## 1. Supported Frontend Frameworks (`17` Rules, `12` Catalogue Entries)

Stage 38 detects and normalizes major SPA, SSR, and meta-framework ecosystems across HTML, JS, build manifests, headers, and Stage 32 records:

- **React** (`Meta`): `fe.react.html` (`data-reactroot`), `fe.react.js` (`__REACT_DEVTOOLS_GLOBAL_HOOK__`, `React.createElement`), `fe.react.banner` (exact version e.g., `18.2.0`), plus aliases (`reactjs`, `react.js`).
- **Next.js** (`Vercel`): `fe.nextjs.header` (`X-Powered-By: Next.js ...`), `fe.nextjs.html` (`__NEXT_DATA__`, `/_next/static/`), `fe.nextjs.js` (`_buildManifest.js`), plus Stage 32 inventory correlation.
- **Vue.js** (`Vue.js Core`) & **Nuxt** (`NuxtLabs`): scoped style attributes (`data-v-*`), `__VUE__`, banner version extraction, `window.__NUXT__`, `/_nuxt/`.
- **Angular** & **AngularJS** (`Google`): `ng-version="..."` (`EXPLICIT_DISCLOSED`), `ng-app`, `@angular/core`.
- **Svelte** / **SvelteKit**, **Astro**, **Gatsby**, and **Remix**: detected via generator tags, DOM roots, runtime globals, and immutable chunk paths.

Toggleable via `enable_frontend_framework_detection` and selectable via preset profile `frontend_and_js_stack`.
