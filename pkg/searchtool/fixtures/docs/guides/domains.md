---
title: Custom domains
description: Serve your site from an address you own.
---
# Custom domains

Every project has a free `lumen.example` address. Add your own domain when you are ready.

## Add a domain

Enter the name in Settings, then create the DNS records we show you. An apex domain needs an A record. A subdomain needs a CNAME.

## HTTPS certificates

We issue a certificate as soon as DNS points here and renew it 30 days before it expires. Wildcard certificates need our name servers.

## Move DNS without downtime

Lower the TTL a day ahead, copy each record, then change the name servers. Leave the old zone in place for 48 hours.

## Domain is stuck on pending

Check for an old AAAA record, a CAA record that blocks our issuer, or a proxy in front of the domain.
