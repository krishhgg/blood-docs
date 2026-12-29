---
title: Build failures
description: What to do when a build stops.
tags: [errors, debugging]
---
# Build failures

## Command not found

The tool isn't in your dependencies. Add it to `package.json` rather than relying on a global install.

## Out of memory

The process was killed with exit code 137. Raise the heap with `NODE_OPTIONS=--max-old-space-size=6144`, or generate fewer pages at once.

## Works locally but fails in CI

Compare the Node version and the case of file names. Linux treats `Header.tsx` and `header.tsx` as two files.

## Lockfile is out of date

Run the install command on your computer and commit the lockfile.
