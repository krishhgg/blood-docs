---
title: Python SDK
description: Use the API from Python 3.10 or later.
tags: [python]
---
# Python SDK

## Install the package

```sh
pip install lumen-sdk
```

## Synchronous and async clients

`Client` blocks. `AsyncClient` works with `asyncio` and shares the same methods.

## Iterate over pages

`client.deployments.list()` follows the cursor for you, so a plain `for` loop sees every item.

## Set a timeout

Pass `timeout=5.0`. The default is 30 seconds.
