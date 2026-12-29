---
title: Caching
description: Control how long the edge and the browser keep a response.
tags: [performance, cdn]
---
# Caching

Static files are kept at the edge until the next deployment. Function responses are not kept unless you ask.

## Cache-Control

Send `Cache-Control: s-maxage=60` to keep a response at the edge for a minute. The browser follows `max-age` instead.

## Serve stale content while refreshing

With `stale-while-revalidate`, readers get the old copy at once while a fresh one is fetched behind the scenes.

## Purge

Run `lumen cache purge --tag products` to drop matching responses everywhere. It takes about two seconds to reach every location.

## Build cache

Dependencies and framework output are saved between builds. Clear them when a build behaves differently on your computer.
