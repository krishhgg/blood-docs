---
title: Quickstart
description: Send a message with curl and read it back, in about a minute.
sidebar_position: 1
---

You need a Linux or macOS machine and `curl`. Nothing here needs root.

## Start the server

```sh
kestrel serve --data ./data --listen 127.0.0.1:7070
```

The server creates `./data` if it is missing and prints one line when it is ready. Leave it running and open a second terminal.

## Send a message

```sh
curl -X POST http://127.0.0.1:7070/streams/orders \
  -H 'content-type: application/json' \
  -d '{"id": 1042, "total": 1890}'
```

Kestrel answers with the position it wrote:

```json
{"stream": "orders", "position": 0}
```

## Read it back

```js
const response = await fetch("http://127.0.0.1:7070/streams/orders?from=0");
for (const message of await response.json()) {
  console.log(message.position, message.body);
}
```

The message stays in the stream after you read it. [Consumers](guides/consumers.md#saving-your-position) explains how to remember where you stopped.

## Next steps

1. Learn how [batching](./guides/producers.md#batching) raises throughput.
2. Decide [where to run it](guides/deploy/).
3. Keep the [error codes](reference/error-codes.md) nearby.
