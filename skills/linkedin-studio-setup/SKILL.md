---
name: linkedin-studio-setup
description: Guided setup for LinkedIn Studio voice and company profiles
---

# LinkedIn Studio Setup

Use this workflow when first installing `linkedin-studio`, when `voice.md` or `company.md` still contain `[FILL: ...]` markers, or when checking plugin health.

## Step 1: Run health check

Call `linkedin_studio_profile_status` (or inspect `skills/linkedin-studio/profiles/voice.md` and `company.md`). Report:
- Whether `voice.md` and `company.md` exist and how many `[FILL: ...]` markers remain.
- Whether `slop.json` (209 merged terms) and `hooks.json` (21 formulas) loaded cleanly.
- Whether any stray working files (`.txt`, `.csv`, `.pdf`, `.docx`) were accidentally saved inside the plugin folder.

## Step 2: Choose safe local storage for confidential desk facts

If the user is an agency or plans to record fee rates, guarantee terms, conversion terms, or internal pay bands in `company.md`:
- Recommend keeping their filled `voice.md` and `company.md` in a private local folder outside any synced, shared, or git-tracked directory (for example `~/private/linkedin-studio-profiles/`) and setting `profiles_dir` in Hermes plugin config (`plugins.entries.linkedin-studio.settings.profiles_dir`).
- Never store candidate CVs, candidate contact lists, or client rosters in `voice.md`, `company.md`, or the plugin directory.

## Step 3: Build `voice.md` from 3 real writing samples (never guess)

Ask the user for **three real pieces they actually wrote and liked** (LinkedIn posts, outreach DMs, or emails — with third-party names, emails, and private details removed):
1. Analyze their real openings, sentence length habits, contraction usage, pronoun style, sign-off, tone, words they naturally use, and words they dislike.
2. Draft a populated `voice.md` using only real facts supplied by the user — leave any unprovided item blank or delete the line rather than inventing placeholder facts.
3. Show the draft for confirmation before saving locally.

## Step 4: Fill `company.md` (only real facts)

Walk through the sections the user actually needs (in-house TA vs staffing agency vs solo recruiter) and delete sections that do not apply. Leave unknown items blank so downstream workflows emit `[confirm: ...]` instead of guessing.

## Step 5: Verify readiness

Re-run `linkedin_studio_profile_status` and confirm `ready_for_prose: true`, zero stray data files, and zero leftover `[FILL: ...]` markers in active sections.
