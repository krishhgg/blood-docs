---
title: Databases
description: Connect a function to Postgres, MySQL or Redis.
tags: [storage, sql]
---
# Databases

## Connect to Postgres

Store the connection string as `DATABASE_URL`. Use a pooled address, because each function instance opens its own connection.

## Connection pooling

A pooler shares a few database connections among many callers. Without it you will see "too many clients".

## Run migrations

Apply schema changes in the build step, before the new code receives traffic. Keep each change compatible with the version that is still running.

## Backups

Managed databases are copied every night. Restore to any minute of the past seven days.

## Redis for sessions

Use a key for each session and let it expire on its own.
