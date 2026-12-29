---
title: REST API
description: Manage projects and deployments over HTTP.
tags: [http, api]
---
# REST API

Send requests to `https://api.lumen.example/v1`. Bodies are JSON.

## Pagination

Lists return 50 items and a `next_cursor`. Pass it back as `cursor` to get the following page. A missing cursor means you reached the end.

## Rate limits

You may send 600 requests a minute. Beyond that you receive status 429 and a `Retry-After` header.

## Errors

Failures carry a `code`, a `message` and a `request_id`. Quote the last one when you contact support.

## Idempotency keys

Send `Idempotency-Key` with a POST request. Repeating the request returns the first result instead of creating a duplicate.

## List deployments

```http
GET /v1/projects/{projectId}/deployments?limit=20
```
