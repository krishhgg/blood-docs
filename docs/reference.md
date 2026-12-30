---
description: Every setting of blood-docs.toml and every frontmatter field, with its default and an example.
---

# Reference

New here? Start with [Build a site](site-guide.md).

## Configuration

Blood Docs reads `blood-docs.toml`, `blood-docs.json` or `docs.json` from the project folder, whichever it finds first. Every setting is optional. The tables show full names: `theme.preset` is `preset` under `[theme]`, and `[]` stands for each entry of a list. `blood-docs.json` has the same names as nested objects.

A name that Blood Docs does not know, or that has no effect yet, gives a warning. A wrong type or value is an error.

### Site

These stand above the first `[section]` of the file.

| Setting | Type | Default | What it does |
| --- | --- | --- | --- |
| `title` | text | `"Documentation"` | Name of the site, in the header and in every browser title. |
| `base_path` | text | `"/"` | Path of the site on its host. Starts with `/`. |
| `src_dir` | text | `"docs"` | Folder with the pages, relative to the project. |
| `out_dir` | text | `"dist"` | Folder for the finished site, relative to the project. `--out` wins over it. |
| `cache_dir` | text | `".blood-docs/cache"` | Folder for what the next build can reuse. |
| `clean_urls` | true or false | `true` | `true` gives `/guides/install/`, `false` gives `/guides/install.html`. |
| `description` | text | `""` | No effect yet. Each page has its own `description`. |
| `base_url` | text | `""` | No effect yet. It is for the full address of the site. |

```toml
title = "Kestrel"
base_path = "/kestrel"
src_dir = "content"
out_dir = "public"
cache_dir = ".cache/docs"
clean_urls = false
```

### Theme

Files are named from the content folder, such as `images/logo.svg`. A web address works too. The logo and the icon are looked for in the folder of the page's version and language first: with a `logo.svg` in each, the pages of `de/v1` use their own.

| Setting | Type | Default | What it does |
| --- | --- | --- | --- |
| `theme.preset` | text | `"default"` | The look. `"minimal"` and `"editorial"` are not available yet and give a warning. |
| `theme.accent_light` | text | `"#2563eb"` | Colour of links and marks on a light page, as a CSS colour. |
| `theme.accent_dark` | text | `"#60a5fa"` | The same on a dark page. |
| `theme.dark_mode` | text | `"system"` | `"system"` follows the reader's device. `"light"` and `"dark"` are fixed. `"toggle"` acts like `"system"` with a warning. |
| `theme.custom_css` | list of texts | `[]` | Style sheets to load after the built-in one, in this order. |
| `theme.logo_light` | text | none | Logo in place of the title, on a light page. Also used on a dark page if `logo_dark` is missing. |
| `theme.logo_dark` | text | none | Logo on a dark page. Also used on a light page if `logo_light` is missing. |
| `theme.favicon` | text | none | Icon of the browser tab. |
| `theme.font_sans` | text | none | CSS font for all text. The font is not downloaded, so load it in `custom_css` if readers may not have it. |
| `theme.font_mono` | text | none | CSS font for code. |
| `theme.zero_js_reading` | true or false | `true` | No effect yet. The pages never need JavaScript. |

```toml
[theme]
preset = "default"
accent_light = "#0f766e"
accent_dark = "#5eead4"
dark_mode = "system"
custom_css = ["styles/extra.css"]
logo_light = "images/logo.svg"
logo_dark = "images/logo-dark.svg"
favicon = "images/icon.svg"
font_sans = "Inter"
font_mono = "JetBrains Mono"
```

### Navigation

| Setting | Type | Default | What it does |
| --- | --- | --- | --- |
| `nav.auto_sidebar` | true or false | `true` | Makes the sidebar from the folders when `nav.sidebar` is empty. `false` leaves it out. |
| `nav.sidebar` | list | `[]` | Groups of the sidebar, in this order. |
| `nav.sidebar[].title`, `nav.sidebar[].group` | text | required | Name of the group. Use either name. |
| `nav.sidebar[].collapsed` | true or false | `false` | Shows only the group's name, as a link to its first page, until the reader is on one of its pages. |
| `nav.sidebar[].items`, `nav.sidebar[].pages` | list | `[]` | Entries of the group. Use either name. An entry can be just a page's path, such as `"guides/install"`. |
| `nav.sidebar[].items[].path`, `nav.sidebar[].items[].page` | text | none | Makes the entry a page. |
| `nav.sidebar[].items[].label` | text | the page's own | Text of a page or link. A link needs `label` or `title`. |
| `nav.sidebar[].items[].badge` | text | the page's own | Short mark after a page, such as `"New"`. |
| `nav.sidebar[].items[].href`, `nav.sidebar[].items[].url` | text | none | Makes the entry a link. |
| `nav.sidebar[].items[].external` | true or false | `true` | Which addresses a link may have, see below. |
| `nav.sidebar[].items[].title`, `nav.sidebar[].items[].group` | text | none | With `items`, makes the entry a group inside the group. `title` also works in place of `label`. |
| `nav.sidebar[].items[].items`, `nav.sidebar[].items[].pages` | list | `[]` | Entries of the inner group. |
| `nav.sidebar[].items[].collapsed` | true or false | `false` | The same for the inner group. |
| `nav.header_links` | list | `[]` | Links at the top of every page. |
| `nav.footer_links` | list | `[]` | Links at the bottom, with the same settings as `header_links`. |
| `nav.header_links[].label`, `nav.header_links[].title` | text | required | Text of the link. |
| `nav.header_links[].href`, `nav.header_links[].url` | text | required | A page or file of this site, such as `/faq`, or a web address. |
| `nav.header_links[].external` | true or false | `false` | Which addresses the link may have, see below. |
| `nav.repo_url` | text | none | Adds a "Source" link to the header. |
| `nav.edit_link_base` | text | none | Adds "Edit this page" to every page: this address followed by the file's path. |
| `nav.sidebar[].icon` | text | none | No effect yet. |
| `nav.sidebar[].items[].icon` | text | none | No effect yet. Only for a group. |

A link of the sidebar, header or footer can always lead to a page or file of this site, to an `https://` or `http://` address, or to a `mailto:` address. With `external = true` it can also have an address that starts with `//`, a path on this host that is not part of the site, such as `/blog`, or only an id, such as `#top`. With `external = false` these stop the build. If `markdown.strict_links` is `false`, they give a warning instead, and the link is left out.

```toml
[nav]
auto_sidebar = false
repo_url = "https://example.com/kestrel"
edit_link_base = "https://example.com/kestrel/edit/main/docs"
header_links = [{ label = "Blog", href = "/blog", external = true }]
footer_links = [{ label = "Questions", href = "/faq" }]

[[nav.sidebar]]
title = "Guides"
collapsed = true
items = [
    "guides/install",
    { path = "guides/send", label = "Send", badge = "New" },
    { label = "Status", href = "https://status.example.com" },
    { title = "More", items = ["guides/limits"] },
]
```

### Search

| Setting | Type | Default | What it does |
| --- | --- | --- | --- |
| `search.enabled` | true or false | `true` | Writes a search index to `assets/bdocs-search/`. The pages have no search box yet. |
| `search.mode` | text | `"lexical"` | No effect yet. |
| `search.modal` | text | `"dedicated"` | No effect yet. |
| `search.max_results` | number | `10` | No effect yet. |
| `search.typo_tolerance` | true or false | `true` | No effect yet. |
| `search.max_edit_distance` | number | `2` | No effect yet. |

```toml
[search]
enabled = false
```

### Versions

Each version has a folder of its own in the content folder, named like its `id`. The default version stays outside such a folder.

| Setting | Type | Default | What it does |
| --- | --- | --- | --- |
| `versions.versions` | list | `[]` | The versions. |
| `versions.enabled` | true or false | `true` when versions are listed | `false` turns them off. Their folders are then ordinary folders. |
| `versions.default_version` | text | the first one | `id` of the version without a prefix in its addresses. |
| `versions.versions[].id` | text | required | Name of the version and of its folder. |
| `versions.versions[].label` | text | the `id` | Name that readers see. |
| `versions.versions[].path` | text | the `id` | Prefix in the addresses of its pages. |
| `versions.versions[].banner` | text | none | Text at the top of every page of this version. |
| `versions.versions[].deprecated` | true or false | `false` | `true` shows a standard sentence there when `banner` is not set. |
| `versions.versions[].sidebar` | list | `nav.sidebar` | Sidebar of this version. |
| `versions.versions[].header_links` | list | `nav.header_links` | Links at the top of this version. |
| `versions.current_label` | text | `"Latest"` | No effect yet. The list shows the `label` of each version. |

```toml
[versions]
enabled = true
default_version = "v2"

[[versions.versions]]
id = "v2"
label = "2.x"

[[versions.versions]]
id = "v1"
label = "1.x"
path = "old"
banner = "Version 1 gets no more fixes."
deprecated = true
header_links = [{ label = "Changes", href = "/changes" }]
sidebar = [{ title = "Old guides", items = ["guides/install"] }]
```

With this, `docs/guides/install.md` is at `/guides/install/`, and `docs/v1/guides/install.md` is at `/old/guides/install/`.

A page in a sidebar means the one of the version and language that the reader is in. `nav.sidebar` leaves out the pages that are missing there. A missing page is an error only where the sidebar was written for: for `nav.sidebar` the default version and language, for a version's own sidebar the default language, for a language's own the default version. It is a warning if `markdown.strict_links` is `false`.

A link in a header, footer or sidebar means that page too, but leads to the default version or language if it is missing. So `/` in the header of version 1 is the home page of version 1.

With more than one version or language, the header has a list of each. An entry leads to the same page there, which is the one with the same file path, or else to a start page. The banner links to the default version in the same way.

### Languages

Each language has a folder named like its `code`. The default language stays outside such a folder. With versions too, the language comes first: `docs/de/v1/guides/install.md`.

| Setting | Type | Default | What it does |
| --- | --- | --- | --- |
| `i18n.default_locale` | text | `"en"` | `code` of the language without a prefix in its addresses. |
| `i18n.locales` | list | `[]` | The languages. |
| `i18n.locales[].code` | text | required | Name of the language, such as `"de"`, for its folder and its addresses. |
| `i18n.locales[].label` | text | the `code` | Name that readers see. |
| `i18n.locales[].dir` | text | `"ltr"` | `"rtl"` for a language that is written from right to left. |
| `i18n.locales[].sidebar` | list | `nav.sidebar` | Sidebar of this language. A version's own sidebar wins over it. |
| `i18n.locales[].header_links` | list | `nav.header_links` | Links at the top of this language. |
| `i18n.locales[].fallback` | text | none | No effect yet. |

```toml
[i18n]
default_locale = "en"

[[i18n.locales]]
code = "en"
label = "English"

[[i18n.locales]]
code = "ar"
label = "العربية"
dir = "rtl"
header_links = [{ label = "أسئلة", href = "/faq" }]
sidebar = [{ title = "أدلة", items = ["guides/install"] }]
```

### Markdown

| Setting | Type | Default | What it does |
| --- | --- | --- | --- |
| `markdown.syntax_highlight` | true or false | `true` | Colours code blocks. |
| `markdown.line_numbers` | true or false | `false` | Numbers the lines of every code block. |
| `markdown.strict_links` | true or false | `true` | `false` makes broken links a warning, so the site is still built: those in pages, header, footer and sidebar, and pages that a sidebar lists but that do not exist. In header, footer and sidebar they are left out. A link in a page stays as it was written, or leads to the page if only the heading is missing. |
| `markdown.toc_min_depth` | number | `2` | Highest heading level in "On this page", from 1 to 6. |
| `markdown.toc_max_depth` | number | `4` | Deepest heading level in it. |
| `markdown.gfm` | true or false | `true` | No effect yet. Tables, task lists and the like are always on. |
| `markdown.math` | true or false | `false` | No effect yet. |
| `markdown.mermaid` | true or false | `false` | No effect yet. |

```toml
[markdown]
syntax_highlight = true
line_numbers = true
strict_links = false
toc_min_depth = 2
toc_max_depth = 3
```

One block can have settings of its own after its language, such as ```` ```js title="send.js" {1,3-5} showLineNumbers ````: a title, highlighted lines and line numbers.

### Settings that do nothing yet

These sections are read and checked, but nothing uses them. So are the rows above that say "No effect yet". Writing one gives a warning.

| Setting | Type | Default | What it does |
| --- | --- | --- | --- |
| `openapi.specs` | list of texts | `[]` | No effect yet. |
| `openapi.route_prefix` | text | `"/api"` | No effect yet. |
| `openapi.playground` | true or false | `true` | No effect yet. |
| `openapi.proxy_url` | text | none | No effect yet. |
| `openapi.code_languages` | list of texts | `["curl", "js", "python", "go", "rust", "blood"]` | No effect yet. |
| `seo.sitemap` | true or false | `true` | No effect yet. |
| `seo.robots` | true or false | `true` | No effect yet. |
| `seo.og_image` | text | none | No effect yet. |
| `seo.auto_og_cards` | true or false | `false` | No effect yet. |
| `seo.twitter_handle` | text | none | No effect yet. |
| `seo.json_ld` | true or false | `true` | No effect yet. |
| `rss.enabled` | true or false | `false` | No effect yet. |
| `rss.changelog_dir` | text | none | No effect yet. |
| `rss.feed_path` | text | `"/rss.xml"` | No effect yet. |
| `rss.limit` | number | `50` | No effect yet. |
| `llms.enabled` | true or false | `true` | No effect yet. |
| `llms.full_text` | true or false | `true` | No effect yet. |
| `llms.raw_markdown` | true or false | `true` | No effect yet. |
| `mcp.enabled` | true or false | `false` | No effect yet. |
| `mcp.transport` | text | `"stdio"` | No effect yet. |
| `mcp.host` | text | `"127.0.0.1"` | No effect yet. |
| `mcp.port` | number | `4321` | No effect yet. |
| `plugins` | list | `[]` | No effect yet. |
| `plugins[].name` | text | required | No effect yet. |
| `plugins[].command` | text | none | No effect yet. |
| `plugins[].enabled` | true or false | `true` | No effect yet. |
| `plugins[].options` | table | none | No effect yet. |
| `plugins[].options_json` | text | `"{}"` | No effect yet. |

### Names from Mintlify

`docs.json` may use the names above and these of Mintlify. Others that Mintlify knows give a warning.

| Setting | What it stands for |
| --- | --- |
| `name` | `title` |
| `favicon` | `theme.favicon`, as text or with `light` and `dark` |
| `logo` | `theme.logo_light` and `theme.logo_dark`, as text or with `light` and `dark` |
| `colors` | `primary` is `theme.accent_light`, `light` is `theme.accent_dark`. `dark` only counts without `primary`. |
| `appearance` | `default` is `theme.dark_mode` |
| `fonts` | `family`, at the top or in `body`, is `theme.font_sans` |
| `navbar` | `links` is `nav.header_links` |
| `footer` | `links` is `nav.footer_links` |
| `navigation` | the sidebar, from `groups`, `tabs`, `pages` and `anchors`, and the `versions` and `languages` |
| `api` | No effect yet. |

`dropdowns`, `products`, `menu` and `global` in `navigation` stop the build, because their pages would be missing from the sidebar.

## Links, headings and HTML

A relative link starts in the folder of its file, also in `index.md`. From `guides/send.md`, the links `install.md`, `install` and `/guides/install` all name `guides/install.md`. Unless `clean_urls` is `false`, a link that ends in `/` can also start at the page's own address, as in text written for tools that make every page a folder: `../install/` works there too, and a page of the same version and language wins over one of another. A link in a page that starts with `/` is an address in the whole site: `/guides/install` in version 1 leads to the default version, and `/old/guides/install` to version 1 when its `path` is `old`. Only the links of header, footer and sidebar look in the version and language of the page first. A link that ends in `/` always means a page, so link to other files without it. A page with a `slug` can be linked by its file and by its new name.

The build checks that the links in a page to pages, headings and files of this site lead somewhere, and that the file of an image exists. It does not check web addresses, or whether the file really is an image.

The id of a heading is its text in lower case, with one `-` for everything between letters, digits and `_`. `## Check it!` is `#check-it`. A second heading with the same text gets `-1`.

HTML in a page is shown as text, with a warning for each kind of tag.

## Frontmatter

Frontmatter stands at the very top of a page, as YAML between two `---` lines or as TOML between two `+++` lines.

| Field | Type | Default | What it does |
| --- | --- | --- | --- |
| `title` | text | first `#` heading, else the file name | Title in the browser, sidebar and search. Also shown as the heading when the page has none. |
| `description` | text | none | Description for search engines. Also shown under the title when the page has no `#` heading. |
| `slug` | text | the file's path | Address of the page, such as `start/here`, inside its version and language. |
| `sidebar_label` | text | the title | Shorter text for the sidebar. |
| `sidebar_position` | number | after those with one | Whole number that orders pages in their folder. On `index.md` it orders the folder. |
| `badge` | text | none | Short mark in the sidebar, such as `New`. |
| `tags` | list of texts | `[]` | Extra words for the search index. |
| `toc` | true or false | `true` | `false` hides "On this page". |
| `toc_depth` | number | as `markdown.toc_max_depth` | Deepest heading level in "On this page" for this page. |
| `hidden` | true or false | `false` | `true` builds the page, but leaves it out of sidebar and search and asks search engines to skip it. |
| `draft` | true or false | `false` | `true` leaves the page out of the site. |
| `author` | text or list | none | No effect yet. |
| `date` | text | none | No effect yet. |
| `canonical` | text | none | No effect yet. |
| `og_image` | text | none | No effect yet. |
| `openapi` | text | none | No effect yet. |
| `layout` | text | none | No effect yet. |

```yaml
title: Send a message
description: Put a message in a queue.
slug: guides/send-a-message
sidebar_label: Send
sidebar_position: 2
badge: New
tags: [queue, publish]
toc: true
toc_depth: 3
hidden: false
draft: false
```

Other fields are allowed and ignored.
