---
title: Quickstart
description: Publish your first site in five minutes.
tags: [beginner, tutorial]
---
# Quickstart

You need a Git repository and a Lumen account. No credit card is required.

## Install the command line tool

Download the installer or use your package manager.

```sh
curl -fsSL https://get.lumen.example/install.sh | sh
lumen --version
```

## Sign in from the terminal

Run `lumen login`. A browser window opens and asks you to confirm a short code.

## Create a project

Run `lumen init` in the root of your repository. It detects the framework, suggests a build command and writes `lumen.toml`.

## Publish the site

Run `lumen deploy --prod`. The first upload sends every file. Later uploads send only what changed.
