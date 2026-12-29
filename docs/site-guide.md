---
description: Build a documentation site with several pages, a sidebar and your own colours, step by step.
---

# Build a site

Make a small site with four pages from an empty folder, then change it until it is yours. Every command and every output here is run by a test, so yours should look the same.

You need the `blood-docs` command on your path. The [Quickstart](quickstart.md#build-the-command) shows how to build it.

## Start with two pages

Pages are Markdown files in a folder named `docs`. No configuration is needed yet.

```sh
mkdir -p kestrel/docs/guides
cd kestrel
cat > docs/index.md <<'EOF'
# Kestrel

A small message queue. Start with the [install guide](guides/install.md).
EOF
cat > docs/guides/install.md <<'EOF'
# Install

Download the binary and put it on your path.

## Check it

Run `kestrel --version`.
EOF
blood-docs build
```

```text
Built 2 pages and 0 assets in dist: 6 files written, 0 unchanged, 0 removed.
```

The site is in `dist`. Links start at the root of the site, so look at it through a web server instead of opening the files: run `python3 -m http.server -d dist` in another terminal and open `http://localhost:8000`.

`docs/index.md` is the home page, and `docs/guides/install.md` is at `/guides/install/`. Folders become groups in the sidebar. The first heading is the title of a page.

## Name and order pages

Lines between two `---` at the top of a page are its frontmatter. Add a page that comes second and has a badge in the sidebar, and put the install guide first.

```sh
cat > docs/guides/send.md <<'EOF'
---
sidebar_position: 2
sidebar_label: Send
badge: New
description: Put a message in a queue.
---
# Send a message

First [check your installation](install.md#check-it).

![A message goes into the queue](queue.svg)
EOF
cat > docs/guides/queue.svg <<'EOF'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 1"><path d="M0 0h4v1H0z"/></svg>
EOF
{ printf '%s\n' '---' 'sidebar_position: 1' '---'; cat docs/guides/install.md; } > install.tmp
mv install.tmp docs/guides/install.md
blood-docs build
```

```text
Built 3 pages and 1 asset in dist: 7 files written, 1 unchanged, 2 removed.
```

The two removed files belonged to the old search index, whose file names change with its content.

Pages without a position come after those with one, in the order of their file names. Link to a page by its file, with `#` and the heading's id for a section. Other files in `docs`, such as the image, are copied to the same place in the site.

The [reference](reference.md#frontmatter) lists every field.

## Let the build find mistakes

Every link is checked. Break one:

```sh
cat > docs/faq.md <<'EOF'
# Questions

Read [how to install](guides/instal.md).
EOF
blood-docs build
```

```text
docs/faq.md:3:23: error: BD_SITE_BROKEN_LINK 'guides/instal.md' does not match any page (looked for '/guides/instal')
Build failed with 1 error. The output folder was not changed.
```

The line starts with the file, the line and the column. The old site stays as it was until a build succeeds.

```sh
cat > docs/faq.md <<'EOF'
# Questions

Read [how to install](guides/install.md).
EOF
blood-docs build
```

```text
Built 4 pages and 1 asset in dist: 7 files written, 2 unchanged, 2 removed.
```

## Configure the site

Settings are in `blood-docs.toml`, next to the `docs` folder. Give the site a name, a colour and a link to its source.

```sh
cat > blood-docs.toml <<'EOF'
title = "Kestrel"

[theme]
accent_light = "#0f766e"
accent_dark = "#5eead4"

[nav]
repo_url = "https://example.com/kestrel"
edit_link_base = "https://example.com/kestrel/edit/main/docs"

[[nav.header_links]]
label = "Questions"
href = "/faq"
EOF
blood-docs build
```

The setting `title` stands above the first `[section]`. Below one, it would belong to that section. A mistake like that gives a warning:

```sh
cp blood-docs.toml good.toml
cat >> blood-docs.toml <<'EOF'

[serach]
enabled = false
EOF
blood-docs build
```

```text
blood-docs.toml:15:2: warning: BD_CFG_UNKNOWN_KEY unknown key [serach], so it changes nothing
  hint: did you mean 'search'?
Built 4 pages and 1 asset in dist: 0 files written, 9 unchanged, 0 removed, with 1 warning.
```

```sh
mv good.toml blood-docs.toml
```

The [reference](reference.md#configuration) lists every setting. A `docs.json` from Mintlify also works, as far as Blood Docs knows its settings.

## Write the sidebar yourself

A sidebar in the configuration replaces the one made from the folders. An entry is a page, a link or a group.

```sh
cat >> blood-docs.toml <<'EOF'

[[nav.sidebar]]
title = "Start"
items = ["index", "guides/install"]

[[nav.sidebar]]
title = "Use"
items = [
    { path = "guides/send", label = "Send a message" },
    { label = "Status", href = "https://status.example.com" },
]
EOF
blood-docs build
```

A page that is not in this sidebar, like the questions, is still built and can be linked.

## Drafts and hidden pages

`draft: true` in the frontmatter leaves a page out of the site. `hidden: true` builds it, but keeps it out of the sidebar and the search index and asks search engines to skip it.

## Versions and languages

Pages of an older version go into a folder of their own, such as `docs/v1`, and a translation into one named like its language, such as `docs/de`. List them in the configuration, and every page links to its counterparts. The reference has an example for [versions](reference.md#versions) and for [languages](reference.md#languages).

## Put it online

Copy the contents of `dist` to any host for static files. For a site that is not at the root of its host, such as `https://example.com/kestrel/`, set `base_path = "/kestrel"` above the first `[section]` and build again. Links in the pages stay as you wrote them.

Do not edit files in `dist`. The next build stops when it finds an edited one. Leave `dist/.blood-docs-files` there: it lists the files that the build may replace.
