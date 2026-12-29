---
title: HTTP errors
description: What each status page means.
tags: [errors, status codes]
---
# HTTP errors

## 404 Not Found

The path has no file. Check the output folder and the letter case. Single-page apps need a rewrite to `index.html`.

## 502 Bad Gateway

The function crashed before it answered. Open the logs and look for the stack trace.

## 504 Gateway Timeout

The function was still running at its limit. Move slow work to a background job.

## CORS errors

The browser blocked a call to another origin. Answer the preflight request and send `Access-Control-Allow-Origin`.

## Too many redirects

Two rules point at each other. A proxy that forces HTTP while we force HTTPS does the same.
