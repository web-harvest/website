# Domain and hosting status — webharvest.org

**Status updated:** 2026-12-22  
**Decision record:** [website#4](https://github.com/web-harvest/website/issues/4)  
**Transition policy:** [website#7](https://github.com/web-harvest/website/issues/7)  
**Publishing workflow:** [website#5](https://github.com/web-harvest/website/issues/5)

## Current decision

**GitHub Pages is selected** for hosting this repository’s static site.

**`https://webharvest.org/`** is the **canonical production URL** for the site (per #4). The custom domain is **not connected yet**; DNS, TLS, GitHub Pages custom-domain configuration, and a **production** Pages deploy still require **separate explicit maintainer approval**.

Until the domain is connected, the **preview** build may be published manually to the project Pages URL (`https://web-harvest.github.io/website/`). Preview packages apply **`noindex`** to every HTML page at build time; they must not be treated as the canonical indexed site.

The **Publish GitHub Pages** workflow blocks **production** mode unless the repository variable **`WEBHARVEST_PRODUCTION_ENABLED`** is set to `true`. That variable is **not set** today. Maintainer **Robert** should set it to `true` only after `https://webharvest.org/` is connected (DNS/TLS and GitHub Pages custom domain) and production publishing is explicitly approved. Preview runs are unaffected when the variable is unset.

The currently operating SourceForge-hosted public website remains the legacy/continuity endpoint during the transition. It is not a development source, upstream, mirror, or authority for code or documentation.

GitHub is the sole source of truth for application code, collaboration, CI, and releases. The `web-harvest/website` repository is the canonical source for website content and publishing tooling.

## Historical DNS/HTTP observation

The read-only inspection recorded on 2026-11-14 reported:

| Check | Observed result | Classification |
|---|---|---|
| DNS nameservers | Porkbun nameservers | Historical observation |
| Apex and `www` A records | `207.207.210.107`, `207.207.210.229` | Historical observation |
| HTTP | Porkbun parked “Coming Soon” page | Historical observation |
| HTTPS | TLS handshake failed in the inspection environment | Historical observation |
| Repository deployment | Domain was not serving this repository | Historical observation |

These are a dated snapshot, not live verification and not authorization to change anything. Re-check DNS and hosting directly before any production cutover.

## Launch prerequisites (production on webharvest.org)

Separate maintainer approval is still required for:

- Porkbun (or registrar) DNS changes and preservation of MX/TXT and verification records
- GitHub Pages custom domain and TLS for `webharvest.org`
- Setting **`WEBHARVEST_PRODUCTION_ENABLED`** to `true` and running the publish workflow in **production** mode, plus any redirect/cutover from the legacy site

Before production cutover:

- Inventory routes, assets, downloads, sitemap, robots directives, and canonical URLs (ongoing in this repository).
- Validate preview deployment and a tested rollback path.
- Prepare an old-URL-to-new-URL map and SEO continuity checks.

## Guardrails

- Keep the currently operating public website available until an approved cutover.
- Do not access, fetch, compare, synchronize, overwrite, redirect, or otherwise interact with SourceForge as part of development or migration.
- Do not change Porkbun DNS, registrar settings, GitHub Pages custom domain, production DNS/TLS, canonical live redirects, or run **production** publishing without explicit maintainer approval.
- Do not infer launch or DNS approval from merging a content, tooling, or preview-publishing PR.
- Preview builds use `noindex`; do not commit a production `sitemap.xml` or `Sitemap:` line in the source `robots.txt` until policy allows (see CI checks).

## Validation workflow

The website validation workflow runs on pull requests and pushes to `main`. It is non-deploying. The **Publish GitHub Pages** workflow is `workflow_dispatch` only and does not run on pull requests.