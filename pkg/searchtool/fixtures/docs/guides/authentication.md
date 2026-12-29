---
title: Authentication
description: Protect pages and call the API as a user or a machine.
tags: [security, login]
---
# Authentication

## Password protect a preview

Set a shared password for every preview, or require a Lumen account.

## Single sign-on

Connect any SAML or OpenID Connect provider. Members then sign in with their work account.

## API tokens

Create a token under Account, then send it as a bearer token. Give each token the smallest scope that works.

```sh
curl -H "Authorization: Bearer $LUMEN_TOKEN" https://api.lumen.example/v1/projects
```

## Rotate a leaked token

Revoke it first, then create a new one. Requests with the old token fail within a minute.

## Two-factor authentication

Scan the code with an authenticator app and store the recovery codes somewhere safe. Owners can require it for the whole team.
