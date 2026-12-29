---
title: JavaScript SDK
description: Use the API from Node.js, Deno and the browser.
tags: [typescript, node]
---
# JavaScript SDK

## Install the package

```sh
npm install @lumen/sdk
```

## Create a client

```ts
import { createClient } from "@lumen/sdk";
const lumen = createClient({ token: process.env.LUMEN_TOKEN });
```

## Handle errors

Failed calls throw `LumenApiError`. Its `status` holds the HTTP status and `requestId` helps support find the call.

## getDeploymentById

Return one deployment, or `null` when it does not exist.

## Cancel a request

Pass an `AbortSignal`. The promise rejects with `AbortError`.
