---
title: Producers
description: Send messages safely, in batches, and retry without creating duplicates.
sidebar_position: 1
toc_depth: 3
---

A producer is anything that can make an HTTP request. This guide builds up from one message to a batch that is safe to retry.

## Sending

Post a body to a stream. The stream is created on first use, so a typo makes a new stream instead of an error.

```sh
curl -X POST http://127.0.0.1:7070/streams/orders -d 'hello'
```

## Batching

Send many messages in one request by separating them with newlines. The whole batch is written with one disk flush.

| Batch size | Messages per second | Median latency | 99th percentile |
| ---------: | ------------------: | -------------: | --------------: |
| 1          | 4,100               | 0.2 ms         | 0.9 ms          |
| 100        | 210,000             | 0.5 ms         | 1.8 ms          |
| 1,000      | 640,000             | 1.6 ms         | 4.2 ms          |

### Choosing a size

Start with 100. Go higher only if you can afford to lose or resend that many messages at once.

#### Memory per batch

A batch is held in memory until it is flushed.

## Retries

> Give each batch a key. If Kestrel has already stored a batch with that key, it returns the original position and writes nothing.

```js
async function send(stream, batch) {
  const key = crypto.randomUUID();
  for (let attempt = 0; attempt < 5; attempt++) {
    const response = await post(stream, batch, { "idempotency-key": key });
    if (response.ok) return response.json();
    await delay(100 * 2 ** attempt);
  }
  throw new Error(`could not write ${batch.length} messages to ${stream}`);
}
```

Keys are remembered for 24 hours. See [`idempotency_window`](/reference/configuration#idempotency_window) to change that.
