---
title: Consumers
description: Read a stream, save your position and recover from failures.
sidebar_position: 2
---

A consumer reads from a position and keeps going. Kestrel never pushes, so a slow consumer only slows itself.

## Reading

Ask for messages after a position. The request waits up to `wait` seconds when there is nothing new.

## Saving your position

Save the position **after** the work is done. If you save it first and then crash, the message is skipped.

## Failures

### Example

Return the message to the stream with a delay.

## Groups

### Example

Two workers in one group share a stream. Each message goes to one of them. The [first example](#example) and the [second](#example-1) can be combined.
