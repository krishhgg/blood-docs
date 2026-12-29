---
title: Error codes
description: What each error means and what to do about it.
slug: /errors
---

Errors arrive as JSON with a stable `code`.

## KST_E_MESSAGE_EXCEEDS_CONFIGURED_MAXIMUM_BYTES

The message is larger than [`max_message_bytes`](./configuration.md#max-message-bytes). Split it, or raise the limit.

## KST_E_STREAM_LOCKED

Another process has the data folder open.
