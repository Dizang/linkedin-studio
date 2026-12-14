<!-- Upstream sources: Jakeschincariol/linkedin-agent-skill (skills/li-human, humanize.py, detect.py, slop.json), pedrambuilds/linkedin-agent-skill (skills/li-human/words.json), workinsiders/claude-skills (recruiter-voice-guide), plus scan2 finding 8 fix -->

# Humanizer and copy QA gate

Every prose deliverable (`post`, `outreach`, `triage`, `profile`, `bd`, and candidate/client messages in `role`, `interview`, `close`) passes through local, zero-dependency Python checks. Nothing is uploaded. Do not eyeball this step — run the tools.

## Option A: Native plugin tools (preferred in Hermes Agent)

Call these in-process tools directly (no shell PATH issues, no scratch files needed):

1. `linkedin_studio_humanize(text=...)` — runs the 3-pass cleaner (invisible chars, typography, merged 190-term replace/cut lexicon) and reports the 19 LinkedIn/recruiter watch terms and 11 structural tells.
2. Rewrite every flagged structural tell and watch term by hand while preserving meaning and `voice.md`.
3. `linkedin_studio_detect(text=before_draft, compare_text=final_draft)` — scores all five local signals and computes the exact before/after delta.
4. `linkedin_studio_check_copy(text=final_draft, channel=...)` — enforces channel character/word limits, invite zero-ask check, mobile fold length, hashtag/link caps, email opt-out line, `[FILL:]` / `[confirm:]` markers, banned openers, and Gate 4 protected-trait checks.

## Option B: Standalone CLI scripts (Claude Code, Antigravity, Cursor, Codex, terminal)

Run with Python 3.10+ from the skill directory (on Windows, prefer `py -3` or your active venv/Hermes Python if bare `python` hits the Microsoft Store stub):

```bash
python3 scripts/humanize.py draft.txt -o clean.txt --report
python3 scripts/detect.py draft.txt clean.txt
python3 scripts/check_copy.py post clean.txt
```

`scripts/detect.py` exits `0` whenever the panel renders cleanly (resolving `scan2` Finding 8). Pass `--strict` in CI/automation if you want exit status `1` on `REVIEW` or `FLAGGED`.

Both tools and scripts share `scripts/slop.json`: **209 merged terms** (131 single-word swaps, 59 phrase swaps/cuts from Jakeschincariol + Pedram inflections, and 19 LinkedIn/recruiter watch terms like `thrilled to`, `humbled to`, `excited to announce`, `I hope this finds you well`), plus 17 invisible character classes, 11 typographic substitutions, and 11 structural tells.

## What is fixed automatically vs. rewritten by hand

**Auto-cleaned (`humanize`):**
1. **Invisible characters:** Deletes zero-width spaces/joiners (`U+200B..200D`), word joiners (`U+2060`), BOMs (`U+FEFF`), soft hyphens (`U+00AD`), bidi marks, Unicode tag characters (`U+E0000-U+E007F`), and any remaining Unicode `Cf` format character; normalizes non-breaking/narrow/thin/em/en spaces to regular spaces.
2. **Typography:** Converts em dash (`—`) to comma + space (cleaning up splices), en dash (`–`) to hyphen/comma, curly quotes to straight quotes, horizontal ellipsis (`…`) to `...`, bullets/middle dots to `-`, arrows to `->`.
3. **Slop lexicon:** Replaces/cuts 190 stock AI words, inflections, and filler phrases (`delve/delves/delved/delving`, `leverage/leverages/leveraged`, `utilize/utilise/utilises`, `robust`, `seamless`, `crucial`, `paramount`, `tapestry`, `it's worth noting that`, `in today's digital landscape`, `needless to say`, `that being said`, etc.) while preserving capitalization and protecting URLs/emails.

**Flagged for manual rewrite (never auto-rewritten):**
- `"It's not just X, it's Y"` / `"Not only X but also Y"` -> Say the one thing you mean; delete the setup half.
- **Rule-of-three triads** (`A, B, and C.`) -> Use two items or four, or split the rhythm.
- **One-word rhetorical reveal lines** (`The result?`, `The catch?`, `The kicker?`) -> Answer inline.
- **Announcement filler** (`Here's what I learned`, `In summary`, `In conclusion`) -> State the point directly.
- **Cliché emoji** (rocket, fire, bulb, sparkle, dart) -> One max, never those five (zero if `voice.md` says none).
- **Hashtag walls (5+)** -> Max 3 relevant hashtags at the bottom of posts; zero in DMs/emails.
- **Reflex engagement bait** (`Thoughts?`, `Agree?`, `Who else?`) -> Ask one concrete question only this post could ask.
- **Uniform sentence length** (CV < 0.35) or **uniform bullet length** -> Mix short punchy lines with longer natural ones.
- **Watch terms & recruiter AI tells:** `thrilled to`, `humbled to`, `excited to share`, `excited to announce`, `passionate about`, `results-driven`, `I hope this finds you well`, `I came across your profile`, `just checking in`, `just bumping this`, `exciting opportunity`, `rockstar`, `ninja`.

## Reading the five-check detection panel

Each check scores 0 to 100 (higher = more human):
- **BURSTINESS:** Sentence-length variation (target CV >= 0.55). Mix 4-6 word lines with 20-30 word sentences.
- **SPECIFICITY:** Concrete numbers and proper nouns per 100 words (target 4+). Use real user-supplied facts only (never invent — use `[confirm: ...]`).
- **SLOP DENSITY:** Lexicon + watch-term hits per 100 words (target 0.0).
- **FINGERPRINT:** Invisible chars, em dashes, curly quotes, ellipses, hard spaces per 1k chars (target 0).
- **VOICE:** Contractions (target ~3/100w), personal pronouns (target ~8/100w), structural tells, uniform bullets.

**Formula & verdicts:**
- `HUMAN SCORE = 0.6 * mean(five checks) + 0.4 * min(five checks)` (the weakest check pulls the verdict down).
- `PASS`: overall >= `70.0` **and** every check >= `55.0`.
- `REVIEW`: overall >= `50.0` (or >= `70.0` with one check < `55.0`).
- `FLAGGED`: overall < `50.0`.
- **Short-text floor (<25 words or <4 sentences, e.g. 200-char invites):** `BURSTINESS`, `SPECIFICITY`, and `VOICE` default to `50.0` (`too short to judge`), capping verdict at `REVIEW`. Still run the checks to confirm `SLOP DENSITY = 100` and `FINGERPRINT = 100`, run `check_copy`, and note the short-text floor honestly.

## Honest claims only

These five checks are **local heuristics** modelled on signals public detectors measure. They run entirely offline and upload nothing. They are **not** GPTZero, Originality, Copyleaks, Winston, or Turnitin, do not call external APIs, and cannot promise third-party verdicts. Never tell a user their text is "undetectable".
