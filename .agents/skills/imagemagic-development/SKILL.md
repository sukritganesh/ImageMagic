---
name: imagemagic-development
description: Use when implementing or verifying an ImageMagic change, preparing its commit, or opening or reviewing its pull request.
---

# ImageMagic development

Start from the [repository working agreement](../../../AGENTS.md). Use the [contributor guide](../../../CONTRIBUTING.md) for the test command, commit conventions, and release procedure.

## Choose the right check

- Exercise the entry point a user would use. For a desktop change, open the source checkout’s launcher and try the changed interaction in the native window. The Start menu shortcut can point to a separate installation.
- For a change to saved sessions, images, or edits, open a copy of data created by the previous version. Check that the images, edit history, and save location still work.
- For documentation, check the instructions and resolve relative links from the file that contains them. Record which checks you ran and what remains unverified.

## Prepare a pull request

1. On a focused branch from current `main`, stage the intended files by path. Inspect `git diff --cached` and run `git diff --cached --check` before committing.
2. When asked to open a PR, target `main` and describe the behavior change and how you verified it. Git and GitHub’s PR page are sufficient for this workflow.
3. Before merging, check the latest commit, checks, and unresolved review threads. If you push a fix, repeat those checks on the new revision. Merge only with the user’s approval for the current revision, then verify that GitHub reports it merged.
