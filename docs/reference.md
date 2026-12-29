---
description: Every setting of blood-docs.toml and every frontmatter field, with its default and an example.
---

# Reference

New here? Start with [Build a site](site-guide.md).

## Configuration

Blood Docs reads `blood-docs.toml`, `blood-docs.json` or `docs.json` from the project folder, whichever it finds first. Every setting is optional. The tables show full names: `theme.preset` is `preset` under `[theme]`, and `[]` stands for each entry of a list. `blood-docs.json` has the same names as nested objects.

A name that Blood Docs does not know, or that [does nothing yet](#settings-that-do-nothing-yet), gives a warning. A wrong type or value is an error.

### Site

These stand above the first `[section]` of the file.

| Setting | Default | What it does |
| --- | --- | --- |
| `title` | `"Documentation"` | Name of the site, in the header and in every browser title. |
| `base_path` | `"/"` | Path of the site on its host. Starts with `/`. |
| `src_dir` | `"docs"` | Folder with the pages, relative to the project. |
| `out_dir` | `"dist"` | Folder for the finished site, relative to the project. `--out` wins over it. |
| `cache_dir` | `".blood-docs/cache"` | Folder for what the next build can reuse. |
| `clean_urls` | `true` | `true` gives `/guides/install/`, `false` gives `/guides/install.html`. |

```toml
title = "Kestrel"
base_path = "/kestrel"
src_dir = "content"
out_dir = "public"
cache_dir = ".cache/docs"
clean_urls = false
```

### Theme

Files are named from the content folder, such as `images/logo.svg`. A web address works too.

| Setting | Default | What it does |
| --- | --- | --- |
| `theme.preset` | `"default"` | The look. `"minimal"` and `"editorial"` are not available yet and give a warning. |
| `theme.accent_light` | `"#2563eb"` | Colour of links and marks on a light page, as a CSS colour. |
| `theme.accent_dark` | `"#60a5fa"` | The same on a dark page. |
| `theme.dark_mode` | `"system"` | `"system"` follows the reader's device. `"light"` and `"dark"` are fixed. `"toggle"` acts like `"system"` with a warning. |
| `theme.custom_css` | `[]` | Style sheets to load after the built-in one, in this order. |
| `theme.logo_light` | none | Logo in place of the title, on a light page. Also used on a dark page if `logo_dark` is missing. |
| `theme.logo_dark` | none | Logo on a dark page. Also used on a light page if `logo_light` is missing. |
| `theme.favicon` | none | Icon of the browser tab. |
| `theme.font_sans` | none | CSS font for all text. The font is not downloaded, so load it in `custom_css` if readers may not have it. |
| `theme.font_mono` | none | CSS font for code. |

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

| Setting | Default | What it does |
| --- | --- | --- |
| `nav.auto_sidebar` | `true` | Makes the sidebar from the folders when `nav.sidebar` is empty. `false` leaves it out. |
| `nav.sidebar` | `[]` | Groups of the sidebar, in this order. |
| `nav.sidebar[].title`, `nav.sidebar[].group` | required | Name of the group. Use either name. |
| `nav.sidebar[].collapsed` | `false` | Shows only the group's name, as a link to its first page, until the reader is on one of its pages. |
| `nav.sidebar[].items`, `nav.sidebar[].pages` | `[]` | Entries of the group. Use either name. An entry can be just a page's path, such as `"guides/install"`. |
| `nav.sidebar[].items[].path`, `nav.sidebar[].items[].page` | none | Makes the entry a page. |
| `nav.sidebar[].items[].label` | the page's own | Text of a page or link. |
| `nav.sidebar[].items[].badge` | the page's own | Short mark after a page, such as `"New"`. |
| `nav.sidebar[].items[].href`, `nav.sidebar[].items[].url` | none | Makes the entry a link. |
| `nav.sidebar[].items[].external` | `true` | `false` requires the link to be a page or file of this site. |
| `nav.sidebar[].items[].title`, `nav.sidebar[].items[].group` | none | With `items`, makes the entry a group inside the group. `title` also works in place of `label`. |
| `nav.sidebar[].items[].items`, `nav.sidebar[].items[].pages` | `[]` | Entries of the inner group. |
| `nav.sidebar[].items[].collapsed` | `false` | The same for the inner group. |
| `nav.header_links` | `[]` | Links at the top of every page. |
| `nav.footer_links` | `[]` | Links at the bottom, with the same settings as `header_links`. |
| `nav.header_links[].label`, `nav.header_links[].title` | required | Text of the link. |
| `nav.header_links[].href`, `nav.header_links[].url` | required | A page or file of this site, such as `/faq`, or a web address. |
| `nav.header_links[].external` | `false` | `true` also allows a path on this host that is not part of the site. |
| `nav.repo_url` | none | Adds a "Source" link to the header. |
| `nav.edit_link_base` | none | Adds "Edit this page" to every page: this address followed by the file's path. |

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

| Setting | Default | What it does |
| --- | --- | --- |
| `search.enabled` | `true` | Writes a search index to `assets/bdocs-search/`. The pages have no search box yet. |

```toml
[search]
enabled = false
```

### Versions

Each version has a folder of its own in the content folder, named like its `id`. The default version stays outside such a folder.

| Setting | Default | What it does |
| --- | --- | --- |
| `versions.versions` | `[]` | The versions. |
| `versions.enabled` | `true` when versions are listed | `false` turns them off. Their folders are then ordinary folders. |
| `versions.default_version` | the first one | `id` of the version without a prefix in its addresses. |
| `versions.versions[].id` | required | Name of the version and of its folder. |
| `versions.versions[].label` | the `id` | Name that readers see. |
| `versions.versions[].path` | the `id` | Prefix in the addresses of its pages. |
| `versions.versions[].banner` | none | Text at the top of every page of this version. |
| `versions.versions[].deprecated` | `false` | `true` shows a standard sentence there when `banner` is not set. |
| `versions.versions[].sidebar` | `nav.sidebar` | Sidebar of this version. |
| `versions.versions[].header_links` | `nav.header_links` | Links at the top of this version. |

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

A path in a sidebar or a link means the page of the version and language that the reader is in. If that has no such page, it means the one of the default version or language. So `/` in the header of version 1 is the home page of version 1.

With more than one version or language, the header has a list of each. An entry leads to the same page there, which is the one with the same file path, or else to a start page. The banner links to the default version in the same way.

### Languages

Each language has a folder named like its `code`. The default language stays outside such a folder. With versions too, the language comes first: `docs/de/v1/guides/install.md`.

| Setting | Default | What it does |
| --- | --- | --- |
| `i18n.default_locale` | `"en"` | `code` of the language without a prefix in its addresses. |
| `i18n.locales` | `[]` | The languages. |
| `i18n.locales[].code` | required | Name of the language, such as `"de"`, for its folder and its addresses. |
| `i18n.locales[].label` | the `code` | Name that readers see. |
| `i18n.locales[].dir` | `"ltr"` | `"rtl"` for a language that is written from right to left. |
| `i18n.locales[].sidebar` | `nav.sidebar` | Sidebar of this language. A version's own sidebar wins over it. |
| `i18n.locales[].header_links` | `nav.header_links` | Links at the top of this language. |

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

| Setting | Default | What it does |
| --- | --- | --- |
| `markdown.syntax_highlight` | `true` | Colours code blocks. |
| `markdown.line_numbers` | `false` | Numbers the lines of every code block. |
| `markdown.strict_links` | `true` | `false` makes a broken link in a page a warning, so the site is still built. |
| `markdown.toc_min_depth` | `2` | Highest heading level in "On this page", from 1 to 6. |
| `markdown.toc_max_depth` | `4` | Deepest heading level in it. |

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

These are read and checked, and give a warning when you write them: `description`, `base_url`, `openapi`, `seo`, `rss`, `llms`, `mcp`, `plugins`, everything in `search` except `enabled`, `markdown.gfm`, `markdown.math`, `markdown.mermaid`, `theme.zero_js_reading`, `versions.current_label`, `fallback` of a language and `icon` of a sidebar group.

## Links, headings and HTML

A relative link starts in the folder of its file, also in `index.md`. From `guides/send.md`, the links `install.md`, `install` and `/guides/install` all name `guides/install.md`. A link that ends in `/` can also start at the page's own address, as in text written for tools that make every page a folder: `../install/` works there too. A page of the reader's version and language wins over one of another. An image must name an image file.

The id of a heading is its text in lower case, with one `-` for everything between letters, digits and `_`. `## Check it!` is `#check-it`. A second heading with the same text gets `-1`.

HTML in a page is shown as text, with a warning for each kind of tag.

## Frontmatter

Frontmatter stands at the very top of a page, as YAML between two `---` lines or as TOML between two `+++` lines.

| Field | Default | What it does |
| --- | --- | --- |
| `title` | first `#` heading, else the file name | Title in the browser, sidebar and search. Also shown as the heading when the page has none. |
| `description` | none | Description for search engines. Also shown under the title when the page has no `#` heading. |
| `slug` | the file's path | Address of the page, such as `start/here`, inside its version and language. |
| `sidebar_label` | the title | Shorter text for the sidebar. |
| `sidebar_position` | after those with one | Whole number that orders pages in their folder. On `index.md` it orders the folder. |
| `badge` | none | Short mark in the sidebar, such as `New`. |
| `tags` | `[]` | Extra words for the search index. |
| `toc` | `true` | `false` hides "On this page". |
| `toc_depth` | `markdown.toc_max_depth` | Deepest heading level in "On this page" for this page. |
| `hidden` | `false` | `true` builds the page, but leaves it out of sidebar and search and asks search engines to skip it. |
| `draft` | `false` | `true` leaves the page out of the site. |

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

`author`, `date`, `canonical`, `og_image`, `openapi` and `layout` are read, but do nothing yet.
