---
title: Configuration
description: Every setting in lumen.toml.
tags: [settings, reference]
---
# Configuration

Lumen reads `lumen.toml` from the project root. Values in the dashboard override the file.

## Build settings

Choose the command that builds your site and the folder that holds the result.

```toml
[build]
command = "npm run build"
output = "dist"
node_version = "22"
```

## Redirects and rewrites

A redirect sends the reader to a new address. A rewrite serves different content at the same address.

```toml
[[redirects]]
from = "/blog/*"
to = "/articles/:splat"
status = 301
```

## Custom headers

Add response headers for a path, such as a content security policy or a longer browser lifetime for fonts.

## Trailing slashes

Set `trailing_slash` to `always`, `never` or `ignore`. Search engines treat the two forms as different pages, so pick one.
