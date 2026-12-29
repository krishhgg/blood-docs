---
title: Command line reference
description: Every lumen command and flag.
tags: [terminal, cli]
---
# Command line reference

## lumen deploy

Build and upload the current folder. `--prod` publishes to production, `--skip-build` uploads an existing build, and `--dry-run` lists the files without sending them.

## lumen dev

Serve the project on your computer with live reload. Use `--port` to change the port from 4000 and `--host` to accept connections from other devices.

## lumen env

Add, list, pull and remove environment variables.

## lumen logs

Print recent requests. Filter with `--status 500` or `--since 2h`.

## Exit codes

0 means success, 1 a failed build, 2 a wrong argument and 3 a network problem.

## Shell completion

Run `lumen completion zsh` and add the output to your profile. Bash and fish work too.
