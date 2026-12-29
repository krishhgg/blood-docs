---
title: Webhooks
description: Tell your own systems about deployments.
tags: [events, integration]
---
# Webhooks

Lumen sends a POST request to your endpoint when something happens.

## Event types

Subscribe to `deployment.created`, `deployment.succeeded`, `deployment.failed` and `domain.verified`.

## Verify the signature

Compute an HMAC of the raw body with your signing secret and compare it with the `Lumen-Signature` header.

```ts
const expected = createHmac("sha256", secret).update(rawBody).digest("hex");
if (!timingSafeEqual(Buffer.from(expected), Buffer.from(signature))) {
  return new Response("bad signature", { status: 401 });
}
```

## Redelivery

We try for 24 hours. Answer with any 2xx status within five seconds, then do slow work later.
