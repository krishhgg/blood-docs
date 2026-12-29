---
title: Projects and environments
description: How repositories, branches and settings fit together.
---
# Projects and environments

A project links one repository to one site.

## Production and preview

The production environment serves your main branch. Every other branch gets a preview with its own address.

## Monorepos

Several projects can share a repository. Give each project a root directory, and Lumen builds only the projects whose files changed.

## Rename or delete a project

Open Settings, then General. Deleting a project removes its deployments, domains and stored secrets. You can restore it for 30 days.

## Transfer a project to another team

The new team needs a free project slot. Domains and environment variables move too, but usage history stays behind.
