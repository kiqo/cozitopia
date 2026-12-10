# Agent Guidelines

## Branch naming

Name every branch `<feature>-<what-is-changed>`, `fix-<feature>-<bug-details>` or `<type>-<what-is-changed>` in lowercase kebab-case.

Examples:
- `checklist-add-support-for-assignee-import`
- `fix-checklist-assign-all-without-homies`
- `repo-add-apache-license`

Top-level features: `checklist`, `calendar`, `homes`, `members`, `auth`, `profile`, `homedocs`.

## Docs

Docs are written in the private `cozitopia-docs` repository, never in this repository or in the app. Follow its `AGENTS.md`: prefer Mermaid diagrams over image or SVG files. Use the terms from `GLOSSARY.md`; decisions are in `docs/adr/`.

Types for changes that belong to no feature: `repo`, `ci`, `docs`, `build`.

## UI text

Never document anything in the UI: no help texts, explanations or hints. Keep the text a user sees to the minimum (labels, short titles, errors).
