---
title: Scheduled jobs
description: Run a function on a timetable.
tags: [cron]
---
# Scheduled jobs

A scheduled job calls a function at fixed times. Times are in UTC.

## Cron syntax

Five fields give the minute, hour, day of month, month and weekday.

```toml
[[jobs]]
schedule = "0 6 * * 1"
path = "/functions/report"
```

## Retries

A failed run is tried three more times with a growing delay. Make the job safe to run twice.

## Pause a schedule

Turn the job off in the dashboard. Runs you miss while it is paused are not replayed.
