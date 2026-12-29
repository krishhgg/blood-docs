---
title: Slow pages
description: Find out where the time goes.
tags: [performance]
---
# Slow pages

## Measure first

Open the network panel and compare time to first byte with download time.

## Large JavaScript bundles

Split code by route, and remove libraries that you load on every page but use on one.

## Slow database queries

Look for a query inside a loop. Add an index for the columns you filter by.

## Layout shift

Give pictures and embeds a width and a height, so text doesn't jump while they load.
