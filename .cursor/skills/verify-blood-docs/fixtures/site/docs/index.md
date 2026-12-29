---
title: Kestrel
description: A small, durable message queue that runs as one binary and keeps every message on disk until you say otherwise.
---

Kestrel accepts messages over HTTP, writes them to an append-only log and hands them to consumers in order. There is no broker cluster to run and no client library to install.

Start with the [quickstart](quickstart.md). It takes a message from `curl` to a running consumer. If you already have Kestrel running, the [producer guide](guides/producers.md) and the [consumer guide](guides/consumers.md) cover the parts you will touch every day.

## How it fits together

![A producer sends to the Kestrel log, and two consumers read from it](guides/deploy/images/topology.svg)

A **producer** appends to a named stream. A **consumer** reads from a position in that stream and moves the position forward when its work is done. Kestrel stores both, so either side can restart without losing its place.

## What it does not do

- It does not route or transform messages. One stream in, the same stream out.
- It does not replicate between machines. See [bare metal](guides/deploy/bare-metal.md#backups) for backups.
- It does not promise exactly-once delivery. Read [ordering and delivery](concepts/順序と配信.md#重複) for what it promises instead.
