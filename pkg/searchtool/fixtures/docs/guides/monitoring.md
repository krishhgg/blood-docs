---
title: Logs and monitoring
description: See what your site is doing and hear about problems first.
tags: [observability]
---
# Logs and monitoring

## Read logs

Run `lumen logs --follow` to watch requests live. Logs are kept for three days, or 30 on paid plans.

## Alerts

Send a message to email or chat when the error rate or the latency passes a limit you choose.

## Tracing

Functions report spans in the OpenTelemetry format. Set `OTEL_EXPORTER_OTLP_ENDPOINT` to send them to your own collector.

## Uptime checks

We request a path every minute from three continents. Two failures in a row open an incident.
