---
title: Functions
description: Run server code without managing servers.
tags: [serverless, backend]
---
# Functions

Put a file in the `functions` folder and it becomes an endpoint.

## Write a handler

A handler receives a request and returns a response.

```ts
export default async function handler(request: Request) {
  const { searchParams } = new URL(request.url);
  return Response.json({ hello: searchParams.get("name") });
}
```

## Choose a region

Functions run in Frankfurt unless you pick another region. Put them close to your database, not close to your readers.

## Timeouts and memory

A function may run for 10 seconds and use 256 MB. Paid plans raise both. Work that takes longer belongs in a background job.

## Cold starts

An idle function is unloaded after 15 minutes. The next request waits while it loads again. Smaller bundles start faster.

## Stream a response

Return a `ReadableStream` to send output as it is produced, for example while a language model is still writing.
