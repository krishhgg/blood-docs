---
title: Edge network
description: How a request travels from the reader to your code.
---
# Edge network

## Points of presence

Requests enter at the nearest of 60 locations and travel on our own backbone after that.

## Routing order

Redirects run first, then headers, then static files, then functions. The first match wins.

## Compression

Text is sent with Brotli when the browser supports it, or with gzip. Pictures and video are left alone.
