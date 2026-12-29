---
title: Configuration
description: Settings in lumen.toml for version 2.
version: "2.0"
locale: en
---
# Configuration

Version 2 reads `lumen.toml`.

## Build settings

Set `build.command` and `build.output`.

## Upgrade from version 1

Run `lumen migrate-config`. It rewrites `lumen.json` as TOML and keeps a backup.
