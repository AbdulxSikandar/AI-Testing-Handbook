# docs

Rendered book chapters, kept in sync with the `.docx` masters produced for
each Part of *The Complete AI Testing Handbook for Salesforce QA Engineers*.

## Why this folder exists

The `.docx` files are the distributable, professionally formatted edition
of the book. This folder holds lightweight Markdown mirrors of each Part's
content, so:

- Code snippets and chapter cross-references in this repository can link
  to a plain-text version of the relevant chapter without requiring readers
  to open Word.
- Diffs between book revisions are readable in `git log` / pull requests,
  which a binary `.docx` diff can't provide.

## Sync policy

- This folder is **not** the source of truth for prose -- the `.docx`
  masters are. When a chapter is revised, its Markdown mirror here should
  be regenerated/updated in the same pull request.
- Code samples embedded in these Markdown files should be **copied from**
  the working, tested files elsewhere in this repository (e.g.,
  `playwright-java-framework/`, `qa-assistant/`) -- never hand-retyped,
  to avoid the two drifting apart.

## Current contents

| Folder | Book Part | Status |
|---|---|---|
| `part-vii-enterprise-projects/` | Part VII -- Enterprise Projects (Ch.59-65) | Synced |
| `part-viii-qa-assistant/` | Part VIII -- Build a Complete AI QA Assistant (Ch.66-74) | Synced |
| `part-x-interview-prep/` | Part X -- Interview Preparation (Ch.82-86) | Synced |

Parts not yet listed here have a `.docx` master but no Markdown mirror yet
-- add one when that Part is next revised, rather than backfilling all at
once.
