---
description: Build a documentation site with several pages, a sidebar and your own colours, step by step.
---

# Build a site

Go from an empty folder to a site that is ready to publish. The commands build on each other, so run them in order in one terminal. They are tested word for word, and so is every output shown here, so yours should be the same.

You need the `blood-docs` command on your path. The [Quickstart](quickstart.md#build-the-command) shows how to build it in a checkout. There, `export PATH="$PWD:$PATH"` puts it on the path of this terminal.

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

The site is in `dist`. Links start at the root of the site, so look at it through a web server instead of opening the files: run `python3 -m http.server -d dist` in another terminal and open `http://localhost:8000`. Stop it with Ctrl+C before you start another one, because both use port 8000.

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

Links to pages, headings and files of the site are checked. Web addresses are not. Break a link:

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

## Links and images

- Link to the file of a page, as in `[install](install.md)`. The link starts in the folder of the file it stands in. Add `#` and the id of a heading for a section.
- `[install](/guides/install)` starts at the top of the whole site. In a page of an old version or a translation it leads out of there, so link to the file instead.
- An image is written `![What it shows](queue.svg)`. The build checks that the file exists, but not that it is an image.

Links from pages that were written for other tools often end in `/`. The [reference](reference.md#links-headings-and-html) says how those are read, and how a heading gets its id.

## Name, colours and logo

Settings are in `blood-docs.toml`, next to the `docs` folder.

```sh
cat > docs/logo.svg <<'EOF'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 20"><path fill="#0f766e" d="M0 10 20 0v20zM30 5h50v10H30z"/></svg>
EOF
cat > blood-docs.toml <<'EOF'
title = "Kestrel"

[theme]
accent_light = "#0f766e"
accent_dark = "#5eead4"
logo_light = "logo.svg"
favicon = "logo.svg"

[nav]
repo_url = "https://example.com/kestrel"
edit_link_base = "https://example.com/kestrel/edit/main/docs"

[[nav.header_links]]
label = "Questions"
href = "/faq"
EOF
blood-docs build
```

```text
Built 4 pages and 2 assets in dist: 6 files written, 4 unchanged, 1 removed.
```

Pages follow the light or dark setting of the reader's device. `dark_mode = "light"` or `"dark"` under `[theme]` fixes one, and `custom_css` adds style sheets of your own.

The setting `title` stands above the first `[section]`. Below one, it would belong to that section. A mistake like that, or a wrong name, gives a warning:

```sh
cp blood-docs.toml good.toml
cat >> blood-docs.toml <<'EOF'

[serach]
enabled = false
EOF
blood-docs build
```

```text
blood-docs.toml:17:2: warning: BD_CFG_UNKNOWN_KEY unknown key [serach], so it changes nothing
  hint: did you mean 'search'?
Built 4 pages and 2 assets in dist: 0 files written, 10 unchanged, 0 removed, with 1 warning.
```

```sh
mv good.toml blood-docs.toml
```

The [reference](reference.md#configuration) lists every setting. A `docs.json` from Mintlify is supported only in part: the reference says [which names work](reference.md#names-from-mintlify).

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

## Add an old version

Pages of another version go into a folder with its name. The current version stays where it is.

```sh
mkdir -p docs/v1/guides
cat > docs/v1/index.md <<'EOF'
# Kestrel 1

The old message queue. Start with the [install guide](guides/install.md).
EOF
cat > docs/v1/guides/install.md <<'EOF'
# Install version 1

Download the binary and put it on your path.
EOF
cat >> blood-docs.toml <<'EOF'

[[versions.versions]]
id = "v2"
label = "2.x"

[[versions.versions]]
id = "v1"
label = "1.x"
deprecated = true
sidebar = [{ title = "Version 1", items = ["index", "guides/install"] }]
EOF
blood-docs build
```

The first version in the list is the current one, unless `default_version` names another. Every page now has a list of versions. It leads to the same page in the other version, or to its start page. A link in the header, footer or sidebar, like the one to the questions, looks in the version of the page first and then in the whole site. Pages of version 1 carry a note that it is deprecated. Write your own with `banner = "…"`.

## Add a language

A translation goes into a folder named like the language. Pages that are not translated yet are simply missing there, and the list of languages leads to a start page instead.

```sh
mkdir -p docs/de
cat > docs/de/index.md <<'EOF'
# Kestrel

Eine kleine Warteschlange für Nachrichten.
EOF
cat >> blood-docs.toml <<'EOF'

[[i18n.locales]]
code = "en"
label = "English"

[[i18n.locales]]
code = "de"
label = "Deutsch"
sidebar = [{ title = "Start", items = ["index"] }]
EOF
blood-docs build
```

The words of the page frame, such as "On this page", stay English. A language that is written from right to left needs `dir = "rtl"`.

## Publish it

Copy the contents of `dist` to any host for static files. If the site is not at the root of its host, tell Blood Docs the path. This makes a site for `https://example.com/kestrel/`:

```sh
{ echo 'base_path = "/kestrel"'; cat blood-docs.toml; } > new.toml
mv new.toml blood-docs.toml
blood-docs build
mkdir public
cp -R dist public/kestrel
```

To look at it, run `python3 -m http.server -d public` and open `http://localhost:8000/kestrel/`. You do not have to change the links in your pages for this.

The next build stops when it has to replace a file in `dist` that somebody edited, so make changes in `docs`. Leave `dist/.blood-docs-files` there: it lists the files that the build may replace.

## Keep it in Git

Commit `docs` and `blood-docs.toml`, and leave out what a build makes:

```sh
rm -r public
echo 'dist/' >> .gitignore
```

`.blood-docs/cache` holds what the next build can reuse. It keeps itself out of Git. You can delete it at any time, and the next build then does all the work again.

## What does not work yet

- **A server that reloads while you write.** Run `blood-docs build` again after a change. It writes only what changed.
- **Search on the page.** The build writes a search index to `assets/bdocs-search/`, but there is no search box that uses it. `enabled = false` under `[search]` leaves the index out.
- **Components and expressions in MDX.** `.mdx` files are read as Markdown, so the page shows tags, `{expressions}` and `import` lines as text.
- **HTML in Markdown.** It is shown as text, with a warning.
- **Pages from an OpenAPI description, math and Mermaid diagrams.**
- **Feeds, a sitemap and `llms.txt`.**
