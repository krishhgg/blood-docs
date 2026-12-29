---
title: Rollbacks
description: Return to an earlier deployment.
---
# Rollbacks

Every deployment is kept, so going back needs no build.

## Undo a bad release

Open Deployments, choose the last good one and select Promote. Traffic switches within seconds.

## What a rollback does not change

Database contents, environment variables and scheduled jobs stay as they are. Undo a schema migration yourself.

## Instant rollback from the terminal

```sh
lumen rollback dpl_8Fk2
```
