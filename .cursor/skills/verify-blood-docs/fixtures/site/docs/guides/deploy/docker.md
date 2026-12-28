---
title: Docker
description: Run the official image with a named volume.
---

![A producer, the log and two consumers](images/topology.svg)

## Run the image

```sh
docker run -p 7070:7070 -v kestrel:/data kestrel:1
```

## Upgrade

Stop the container, pull the new image and start it with the same volume. [Back to all options](./README.md).
