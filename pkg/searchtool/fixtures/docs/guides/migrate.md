---
title: Migrate from another host
description: Move an existing site to Lumen.
---
# Migrate from another host

## Before you begin

Lower the TTL of your DNS records. List redirects, headers, forms and environment variables that the old host provides.

## Import settings

Run `lumen import`. It understands Netlify, Vercel and Apache `.htaccess` files, and prints whatever it could not convert.

## Check the preview

Compare status codes for your most visited pages. Pay attention to addresses with trailing slashes.

## Switch traffic

Change the DNS record. Keep the old site running until its logs are quiet.
