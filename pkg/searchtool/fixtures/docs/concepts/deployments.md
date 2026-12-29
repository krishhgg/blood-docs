---
title: How deployments work
description: Immutable releases and atomic switches.
---
# How deployments work

## Immutable releases

A deployment never changes after it is built. Each has a permanent address, which makes old versions easy to compare.

## Atomic switch

Readers see either the old release or the new one, never a mixture.

## Skew protection

A browser tab that was opened before a release keeps talking to the functions of its own release for a day.
