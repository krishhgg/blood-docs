---
title: Environment variables
description: Pass settings and secrets to builds and functions.
---
# Environment variables

Variables keep values out of your repository. They are encrypted at rest.

## Add a variable

Use the dashboard or run `lumen env add NAME`. A new value applies to the next deployment, not to one that is already live.

## Load variables on your computer

Run `lumen env pull` to write a local `.env` file. Keep that file out of version control.

## Reserved names

Names that start with `LUMEN_` are set for you. `LUMEN_COMMIT_SHA` holds the commit and `LUMEN_ENV` holds the environment name.

## Size limits

All variables together may use 64 KB. Put certificates and other large values in secret storage.
