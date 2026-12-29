# Site Builder

Turn a folder of compiled Markdown pages into one linked site. `bdocs.site` reads no files: you pass it the configuration, a summary of each page and the asset paths. The `blood-docs` CLI does not call it yet, so a small driver stands in for the CLI here.

## Sub-features

- Routes from `index.md`, `README.md`, nested folders, Unicode names and the frontmatter `slug`.
- Base path, clean or `.html` URLs, and locale and version prefixes.
- Drafts are never written. Hidden pages are written but kept out of navigation.
- Paths outside the content folder, and asset paths that name no file, are errors.
- Output collisions name both sources and point at the `slug` line when a slug caused them.
- A sidebar per locale and version, generated from folders or taken from the configuration.
- Breadcrumbs, previous and next pages, and an outline that follows `toc` and `toc_depth`.
- Broken pages, `#anchors` and assets, each with file, line and column. They are errors when `strict_links` is on.
- Links and image sources in compiled HTML rewritten to their final URLs.
- One shared stylesheet with light and dark colors, named after its contents.

## How to get to it (user POV)

Compile each page, keep `bdocs.site.PageSummary.from_page(page)` and release the page. Then call `bdocs.site.plan_site(config, summaries, assets)`. Each entry in `site.pages` has an `address` with its canonical `route`, the `href` to link to and the `output_path` to write. A draft has no address. `site.issues` lists the problems. Call `issue.locate(src)` with the source of `issue.page` to add the line and column.

Lay content out as `[locale/][version/]page.md`. The version folder is the version `id`. Pages outside those folders belong to the default locale and version. Defaults have no URL prefix unless the version sets a `path`, which then applies to every page of that version. A slug replaces the whole path below the prefixes.

Call `Lookup.new(site)` and `plan_navigation(config, site, summaries, lookup)` for the sidebars and each page's neighbours. A generated sidebar starts with the home page, then follows `sidebar_position` and then natural name order. A folder takes its label, link and position from its `index.md` or `README.md`. With `auto_sidebar` off, the configured groups are used instead. A listed page that does not exist fails the build when `strict_links` is on. Other locales and versions reuse the shared sidebar and leave out pages they do not have.

A listed path or a configured link may name a file (`guide.md`), a folder (`guide/`) or a route (`/guide`). `guide.md` and `guide/index.md` are never mixed up. A file name means that file, wherever a slug has moved it. A route means the page published there, and only without one the page that a slug moved away. A configured link looks in its own locale and version first, also for assets, and is refused when that locale or version has the page as a draft. An empty link, a draft, or an address of another host without `external = true` is refused. Sidebars stop at 64 levels, and a page below that is reported. Problems are in `nav.issues`, and `nav.has_errors()` says whether to stop.

Call `check_links(config, site, lookup, summaries)` for every link problem, or `check_page_links` for one page. Both return issues to pass through `locate`. For many issues on one page, use one `Locator`, which reads the source once. An image must point at an asset, never at a page or a folder. `write_article(out, page, site, lookup)` copies a page's compiled HTML with its links rewritten, at the positions the compiler recorded in `html_start`. The compiled page itself keeps the links as written, so it stays valid when the base path, a slug or a prefix changes.

`build_stylesheet(config.theme, issues)` returns the stylesheet's output path and contents. It also colors the `tok-*` classes of highlighted code. A color or font that is not a plain CSS value is an error, and the default is used in its place.

Serve the output folder at the base path. The base path appears in links but not in file names.

## Driving it with verify-blood-docs.sh

Run this after launch and doctor, from the repository root.

```sh
(
set -eu
SKILL="$PWD/.cursor/skills/verify-blood-docs"
SCRIPT="$SKILL/scripts/verify-blood-docs.sh"
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"
"$SKILL/scripts/build-site-driver.sh" "/tmp/blood-docs-verify-scratch-${RUN_ID}/bin/site-driver"

"$SCRIPT" drive site-routes -- site-driver routes "$SKILL/fixtures/site"
diff "$SKILL/fixtures/site/expected/routes.txt" "$EV/site-routes.stdout"

"$SCRIPT" drive site-navigation -- site-driver navigation "$SKILL/fixtures/site"
diff "$SKILL/fixtures/site/expected/navigation.txt" "$EV/site-navigation.stdout"

"$SCRIPT" drive --expect-exit 1 site-collisions -- site-driver routes "$SKILL/fixtures/broken-site"
diff "$SKILL/fixtures/broken-site/expected/routes.txt" "$EV/site-collisions.stdout"

"$SCRIPT" drive --expect-exit 1 site-broken-sidebar -- site-driver navigation "$SKILL/fixtures/broken-site"
diff "$SKILL/fixtures/broken-site/expected/navigation.txt" "$EV/site-broken-sidebar.stdout"

"$SCRIPT" drive site-check -- site-driver check "$SKILL/fixtures/site"
test ! -s "$EV/site-check.stdout"

"$SCRIPT" drive --expect-exit 1 site-broken -- site-driver check "$SKILL/fixtures/broken-site"
diff "$SKILL/fixtures/broken-site/expected/check.txt" "$EV/site-broken.stdout"

"$SCRIPT" drive site-html -- site-driver html "$SKILL/fixtures/site"
diff "$SKILL/fixtures/site/expected/html.txt" "$EV/site-html.stdout"
)
```

## Gotchas

- The driver is built in a temporary copy of the workspace with one extra package. Nothing in the repository depends on it.
- `RoutePath.to_output_rel_path` would include a base path if the route had one. The site builder adds the base path to links only.
- Two outputs that differ only in case, or in how an accent is encoded, are an error on every system. Default macOS and Windows disks would keep only one of them.
- `pkg/site/src/path_key_tables.blood` is generated. To move to a newer Unicode version, run `python3 tools/unicode_tables.py` in `pkg/site` with a Python that has it.
- The compiler records the block around a link, not the link itself. `locate` searches that block for the destination. A reference link, or one written with escapes, is reported at the start of its block. A copy of the same link inside a code span earlier in the block can take its place.
- The compiler resolves a link without an extension against the page's route. From `guides/index.md`, write `setup.md` rather than `setup`, which means `/setup`.
- `theme.preset` accepts only `default`, and `dark_mode = "toggle"` follows the system setting. Both warn.
- Links inside raw HTML are not in the compiler's link list. They are neither checked nor rewritten, so write them as final URLs with the base path.
