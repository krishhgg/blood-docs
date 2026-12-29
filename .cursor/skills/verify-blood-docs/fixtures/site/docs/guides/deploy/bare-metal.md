---
title: Bare metal
description: Run Kestrel under systemd and back up its data folder.
---

## Install

Copy the binary to `/usr/local/bin` and create a user that owns the data folder.

## Backups

Kestrel's log files never change after they are closed, so a plain file copy is a valid backup.

```sh
rsync -a --delete /var/lib/kestrel/ backup:/kestrel/
```
