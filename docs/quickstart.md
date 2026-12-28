---
title: Blood Docs Quickstart
description: Build this guide from Markdown, try a page of your own and recover from a failed build.
---

# Your first page

Turn this guide into a single HTML file you can read offline. Then try a small edit that breaks a build and see how Blood Docs keeps the last good copy.

## Build the command

Start at the root of the Blood Docs checkout with Blood 0.0.23 on your path. You need Clang 16 or later on Linux or the Xcode Command Line Tools on macOS. The first fetch needs a network connection if the locked packages are missing.

```sh
blood --version
blood pkg fetch
blood build bdocs.cli.main -o ./blood-docs --release
./blood-docs --help
```

Look for `build --page INPUT.md --out OUTPUT.html` in the help text. Keep this terminal in the checkout for the rest of the guide.

## Render this guide

Choose an existing output directory. The following commands create `dist` if needed and replace any previous `quickstart.html` there.

```sh
mkdir -p dist
./blood-docs build --page docs/quickstart.md --out dist/quickstart.html
```

### Check the result

This build finishes quietly. Open `dist/quickstart.html` in your browser and follow [Café notes](#café-notes) from the contents. Try the two links named “Check the result”. Each jumps to its own section, even with JavaScript disabled.

## Write a page

### Café notes

Use a fresh directory for the experiment so your own notes stay safe. The lines between the two sets of dashes are YAML frontmatter. Here the browser tab gets a short title while the article keeps its full heading.

```sh
notes=$(mktemp -d)
cat > "$notes/brew.md" <<'MARKDOWN'
---
title: Café log
toc_depth: 2
---
# Morning brew

## First cup

Use 15 g of coffee and 250 g of water.
MARKDOWN
./blood-docs build --page "$notes/brew.md" --out "$notes/brew.html"
printf '%s\n' "$notes/brew.html"
```

Open the printed path. Leave the tab open and use the same shell for the next steps so `$notes` still points to your experiment.

| Field | Effect |
| --- | --- |
| `title` | Sets the tab title. A blank or missing title falls back to the first nonblank H1, then Blood Docs. |
| `description` | Adds a description to the document head. |
| `toc_depth` | Sets the deepest heading in the contents. The default includes H2 through H4. Use 6 to include H5 and H6. |
| `toc` | Set to `false` to hide the contents. A depth below 2 or no matching headings also leaves them out. |
| `draft` | Set to `true` to prevent publication. |

## Recover from a failed build

Save the HTML, then give the source an unfinished header. Run the build on its own so you can see the error.

```sh
cp "$notes/brew.html" "$notes/saved.html"
printf '%s\n' '---' 'title: Second cup' > "$notes/brew.md"
./blood-docs build --page "$notes/brew.md" --out "$notes/brew.html"
```

Expect `BD_FM_ERROR` and an unterminated YAML frontmatter message. Compare the files before closing the header and adding a new heading.

```sh
cmp "$notes/saved.html" "$notes/brew.html"
printf '%s\n' '---' '# Afternoon brew' >> "$notes/brew.md"
./blood-docs build --page "$notes/brew.md" --out "$notes/brew.html"
```

### Check the result

The comparison should print nothing. Reload the tab after the successful build. The tab title now reads **Second cup** and the page says **Afternoon brew**.

> Keep your Markdown as the source of truth. Editing the generated file by hand loses those edits on the next successful build.

## Share the file

You can copy this guide’s HTML on its own. Its styles and navigation are built in. For other pages, relative links and images resolve from the HTML file’s location. Copy any local assets yourself and check the links from the destination. Remote images still need a network connection.
