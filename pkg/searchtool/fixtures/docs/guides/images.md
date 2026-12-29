---
title: Image optimization
description: Resize and convert pictures on request.
tags: [performance, media]
---
# Image optimization

Ask for a width and a format, and Lumen creates the picture once and stores it.

## Resize an image

Add `?w=800` to the address. The height follows, so the picture is never stretched.

## Modern formats

Browsers that accept AVIF or WebP receive them automatically. Others get JPEG or PNG.

## Remote sources

List the hosts you trust in `images.remote`. Pictures from any other host are refused.
