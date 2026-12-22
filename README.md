# WebHarvest Website

This repository is the canonical source for the public WebHarvest project website and its website-specific publishing tooling.

The application and IDE source code lives in [web-harvest](https://github.com/web-harvest/web-harvest).

## Migration status

The website source migration is in progress and tracked in [Issue #1](https://github.com/web-harvest/website/issues/1).

A source snapshot from `web-harvest/web-harvest:2.2.x` is present on the migration branch. All 115 files from `docs/web/**` are represented. The three large PNGs were transferred from the source Git object database and then replaced with display-sized PNG fallbacks and lossless WebP variants. The original blobs remain in Git history. See [SOURCE-SNAPSHOT.md](SOURCE-SNAPSHOT.md) and [MIGRATION-INVENTORY.md](MIGRATION-INVENTORY.md).

The application repository still contains `docs/web/**` on canonical `main` and must keep that tree until cutover criteria are met. No application source files were deleted in this migration.

GitHub Pages is selected for hosting; **`https://webharvest.org/`** is the intended canonical production URL per [DOMAIN.md](DOMAIN.md). The custom domain is **not connected yet**. DNS/TLS and production publishing need separate maintainer approval.

## Local preview

From a clean checkout of this repository:

```sh
python3 -m unittest discover -s tests -v
python3 scripts/fix_html_examples.py --check
python3 scripts/build_website.py preview
python3 -m http.server 8765 --bind 127.0.0.1 --directory ../dist/preview
```

Open `http://127.0.0.1:8765/` for a root-path smoke test, or serve the same folder under a subpath (as on `https://web-harvest.github.io/website/`) with:

```sh
mkdir -p ../dist/serve/website
cp -a ../dist/preview/. ../dist/serve/website/
python3 -m http.server 8765 --bind 127.0.0.1 --directory ../dist/serve
```

Then open `http://127.0.0.1:8765/website/`. Build output is written to `../dist/<mode>/` and is not committed.

Production package (sitemap and packaged `robots.txt` only—do not commit these into the repo root):

```sh
python3 scripts/build_website.py production
python3 scripts/check_package_links.py ../dist/production
```

## Intended ownership

- Public website pages and assets (HTML, CSS, JavaScript, images).
- Website-specific SEO metadata, sitemap and robots configuration.
- Website-only build, preview, validation and deployment scripts.
- Website deployment documentation.

## Explicitly out of scope

- Java application modules, Maven reactor and runtime tests.
- The embedded IDE web application under `webharvest-ide/src/main/resources/webapp/`.
- Maven-coupled documentation generators that require application source or compiled classes.
- Application artifact release publishing.

## Local sitemap generation

The standard-library-only generator requires an explicit canonical URL:

```sh
python3 scripts/generate_sitemap.py --base-url https://example.invalid --output /tmp/webharvest-sitemap.xml
```

The production hostname is `https://webharvest.org/`; the build script generates a sitemap into the **production package** only. Do not commit `sitemap.xml` or a `Sitemap:` line in the source `robots.txt`. Standalone generation for tests:

```sh
python3 scripts/generate_sitemap.py --base-url https://webharvest.org/ --output /tmp/webharvest-sitemap.xml
```

The generator also accepts `WEBSITE_BASE_URL`. It omits `lastmod` so clean checkouts produce identical sitemaps.

The website-only legacy example repair helper supports a safe check mode:

```sh
python3 scripts/fix_html_examples.py --check
```

Regenerate the display-sized PNG fallbacks and lossless WebP files with Pillow (WebP support required):

```sh
python3 scripts/optimize_images.py
```

Rewrite picture markup without touching image binaries:

```sh
python3 scripts/optimize_images.py --html-only
```

Run its tests from the repository root:

```sh
python3 -m unittest discover -s tests -v
```

## Deployment

A manually triggered [Publish GitHub Pages](.github/workflows/pages-publish.yml) workflow builds **preview** (default, `noindex`) or **production** packages. It runs only on `main` via `workflow_dispatch` and does not deploy automatically on pull requests. Custom domain, DNS, and production publishes require separate approval—see [DOMAIN.md](DOMAIN.md).

## Security

Do not commit credentials, private keys, personal machine paths or host-specific secrets. Deployment credentials, if needed, must be supplied through protected GitHub environments/secrets or an equivalent external secret store.

## License and notices

The project-authored WebHarvest website source snapshot is distributed under the BSD license reproduced in [LICENSE](LICENSE), consistent with the application repository's `2.2.x` project license declaration. [NOTICE](NOTICE) preserves project attribution and identifies third-party components; the corresponding upstream license texts are retained in [licences/](licences/).

This project-level license statement does not relicense independently authored third-party assets or override any notices embedded in individual files. Their applicable terms remain controlling.
