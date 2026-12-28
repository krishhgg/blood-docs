---
title: Configuration
description: Every setting in kestrel.toml, with its default.
---

Kestrel reads `kestrel.toml` from the data folder. Every setting has a default, so an empty file is valid.

## `data_dir`

Where streams are stored. Defaults to the folder that contains `kestrel.toml`.

## `idempotency_window`

How long a batch key is remembered. Defaults to `24h`.

```toml
idempotency_window = "24h"
```

## `max_message_bytes`

The largest message Kestrel accepts. A larger one gets [`KST_E_MESSAGE_EXCEEDS_CONFIGURED_MAXIMUM_BYTES`](error-codes.md#kst_e_message_exceeds_configured_maximum_bytes).
