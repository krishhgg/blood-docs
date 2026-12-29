---
title: Configuration
description: Settings in lumen.json for version 1.
version: "1.0"
locale: en
---
# Configuration

Version 1 reads `lumen.json`. Upgrade to use the TOML file.

## Build settings

Set `buildCommand` and `publishDirectory`.

## Legacy routing table

List routes in order. The `handle: filesystem` entry marks where static files are checked.
