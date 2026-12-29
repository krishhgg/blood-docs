# Site Builder

Turn a folder of compiled Markdown pages into one linked site. `bdocs.site` reads no files: you pass it the configuration, a summary of each page and the asset paths. `blood-docs build` does the reading and writing (see [build-site.md](build-site.md)). A small driver calls the package directly here, to show its routes, navigation and links as text.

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
- Finished pages that need no JavaScript: skip link, sidebar, breadcrumbs, outline, previous and next, footer, light and dark.
- One shared stylesheet with light and dark colors, named after its contents.
- A key per page that changes only when that page's output does.

## How to get to it (user POV)

Compile each page, keep `bdocs.site.PageSummary.from_page(page)` and release the page. Then call `bdocs.site.plan_site(config, summaries, assets)`. Each entry in `site.pages` has an `address` with its canonical `route`, the `href` to link to and the `output_path` to write. A draft has no address. `site.issues` lists the problems. Call `issue.locate(src)` with the source of `issue.page` to add the line and column.

Lay content out as `[locale/][version/]page.md`. The version folder is the version `id`. Pages outside those folders belong to the default locale and version. Defaults have no URL prefix unless the version sets a `path`, which then applies to every page of that version. A slug replaces the whole path below the prefixes.

Call `Lookup.new(site)` and `plan_navigation(config, site, summaries, lookup)` for the sidebars and each page's neighbours. A generated sidebar starts with the home page, then follows `sidebar_position` and then natural name order. A folder takes its label, link and position from its `index.md` or `README.md`. With `auto_sidebar` off, the configured groups are used instead. A listed page that does not exist fails the build when `strict_links` is on. Other locales and versions reuse the shared sidebar and leave out pages they do not have.

A listed path or a configured link may name a file (`guide.md`), a folder (`guide/`) or a route (`/guide`). `guide.md` and `guide/index.md` are never mixed up. A file name means that file, wherever a slug has moved it. A route means the page published there, and only without one the page that a slug moved away. A configured link looks in its own locale and version first, also for assets, and is refused when that locale or version has the page as a draft. An empty link, a draft, or an address of another host without `external = true` is refused. Sidebars stop at 64 levels, and a page below that is reported. Problems are in `nav.issues`, and `nav.has_errors()` says whether to stop.

Call `check_links(config, site, lookup, summaries)` for every link problem, or `check_page_links` for one page. Both return issues to pass through `locate`. For many issues on one page, use one `Locator`, which reads the source once. An image must point at an asset, never at a page, a heading or a folder. An address that ends in `/`, `/.` or `/..` names a folder, also when a dot is written `%2e`, or the separator `\`, `%2f` or `%5c`, so it never opens a file of that name. `write_article(out, page, site, lookup)` copies a page's compiled HTML with its links rewritten, at the positions the compiler recorded in `html_start`. The compiled page itself keeps the links as written, so it stays valid when the base path, a slug or a prefix changes.

`Plan.new(config, summaries, assets)` does all of the above in one call. Then, for each page with an address, call `plan.render_page(i, page, out)` with one reused `html.Buffer` and write the result to `output_path`. Write `plan.stylesheet` too, and copy the assets. Colors and fonts in the theme must be plain CSS values. `url()`, an unknown function, an unclosed quote or bracket, or a character that could end the declaration is an error. A logo, favicon or stylesheet must name an asset or a web address. With only one logo set, both color schemes use it. `plan.issues` holds every problem except broken links, which come from `plan.link_issues(i)`. The plan never holds page HTML, so pages can be compiled, rendered and released one at a time.

To skip work on a rebuild, call `plan.replace_page(i, summary)` for a changed page. It returns `false` when the change reaches other pages, and then the site needs a new plan. `plan.shared` is a digest of everything that pages show besides their own content. Pass it to `Graph.set_site`, which decides what to render. `plan.linked_pages(i)` names the pages whose headings `plan.link_issues(i)` looks at. `plan.pack_part` and `Plan.from_parts` save a plan and read it back.

A sidebar of up to 150 entries is fully open. A larger one opens only the sections around the current page, and a section of more than 80 pages shows 40 with links to the rest. A closed section links to its first page. A section with only outside links has no page to open it, so it stays open. On small screens the sidebar opens from the Menu button through the Popover API. Browsers without it list the pages after the text.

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

# Fails if any finished page breaks the NoScripts policy.
"$SCRIPT" drive site-build -- site-driver build "$SKILL/fixtures/site" "$EV/site-out"
(cd "$EV/site-out" && find . -name '*.html' | sed 's|^\./||' | LC_ALL=C sort) > "$EV/site-html.txt"
sed -n 's|.* -> \(.*\.html\)$|\1|p' "$SKILL/fixtures/site/expected/routes.txt" | LC_ALL=C sort | diff - "$EV/site-html.txt"
)
```

Then open the pages in Chromium. This needs Node and `playwright-core`. Without a browser, say so and skip it.

```sh
PLAYWRIGHT=/path/to/playwright-core CHROMIUM=/path/to/chromium \
  node .cursor/skills/verify-blood-docs/scripts/check-site.mjs \
  "/tmp/blood-docs-verify-evidence-${RUN_ID}/site-out" /kestrel "/tmp/blood-docs-verify-evidence-${RUN_ID}/site-shots"
```

It turns JavaScript off and visits every page at 320, 768, 1024 and 1280 pixels in both color schemes. It fails on sideways page scroll, visible text below 4.5:1 contrast (counting transparency, and with the menu open), a request to another host, a console message, a dead link or anchor, a duplicate id, a footer that is not below the text, or a page without exactly one `h1`. It then uses only the keyboard to reach the skip link, outline and menu. `fixtures/highlighted.html` stands in for highlighted code. Look at the screenshots too, because a page can pass and still look wrong.

## Gotchas

- The driver is built in a temporary copy of the workspace with one extra package. Nothing in the repository depends on it.
- `RoutePath.to_output_rel_path` would include a base path if the route had one. The site builder adds the base path to links only.
- Two outputs that differ only in case, or in how an accent is encoded, are an error on every system. Default macOS and Windows disks would keep only one of them.
- `pkg/site/src/path_key_tables.blood` is generated. To move to a newer Unicode version, run `python3 tools/unicode_tables.py` in `pkg/site` with a Python that has it.
- The compiler records the block around a link, not the link itself. `locate` searches that block for the destination. A reference link, or one written with escapes, is reported at the start of its block. A copy of the same link inside a code span earlier in the block can take its place.
- The compiler resolves a link without an extension against the page's route. From `guides/index.md`, write `setup.md` rather than `setup`, which means `/setup`.
- The compiler puts each Markdown table in `<div class="bdocs-scroll">`, so a wide table scrolls and the page does not. A table written as raw HTML gets no wrapper.
- Wide code blocks scroll by keyboard only where the browser makes scroll areas focusable, as Chromium and Firefox do.
- `theme.preset` accepts only `default`, and `dark_mode = "toggle"` follows the system setting. Both warn.
- Links inside raw HTML are not in the compiler's link list. They are neither checked nor rewritten, so write them as final URLs with the base path.
