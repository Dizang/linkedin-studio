# LinkedIn Studio

A single, local-first, zero-dependency plugin for **Hermes Agent**, **Antigravity (AGY)**, **Claude Code**, **Cursor**, **Codex**, and open Agent Skills.

Consolidates the strongest recruiting, sourcing, agency BD, personal profile positioning, and humanized content workflows from five security-audited MIT Agent Skills packs plus 2026 LinkedIn distribution and SEO best practices — with strict human-in-the-loop safety gates and six offline Python QA tools.

## Non-negotiable guarantees

- **Nothing sends, posts, scrapes, or logs in.** Every output is a copy-paste block with counts and labels.
- **Nothing is invented.** Missing pay ranges, fees, metrics, or client names become `[confirm: ...]` placeholders.
- **People decide.** Evidence tables and qualitative checklists support human judgment — zero automated GO/NO-GO verdicts, zero candidate numeric scores, zero protected-trait or facial-appearance screening.
- **100% local & offline.** Zero external dependencies, zero API calls, zero vendor web tools, zero uploads.

## 10 modes, 1 router (`skills/linkedin-studio/SKILL.md`)

| Verb | What it does |
|---|---|
| `role` | Messy HM notes -> role brief, 4-6 outcomes, scorecard, JD cleanup, pay brief, calibration, work-sample design |
| `source` | Warm paths, market map, tiered pools, company scout, 6 search angles, validated Boolean + Google X-ray + ATS strings |
| `screen` | Full CV/profile + scorecard -> criterion-by-criterion evidence table (`[missing evidence]`), title/tech normalization — no verdict/score |
| `interview` | Structured interview kit, depth probes, Never-Ask list, blank evidence form, debrief, scheduling, reference checks |
| `outreach` | `<200`-char zero-ask invite, first DM, **1 follow-up (+4d) then stop**, single-channel, mandatory opt-out, 2026 benchmarks |
| `triage` | Sorts pasted replies/inbox/comments into Candidate, Applicant, Referral, Agency Spam, Noise + drafted replies & action log |
| `close` | Offer pre-close, qualitative 7-factor counter-offer checklist (no tenure points/score), stage rejections, keep-warm, funnel diagnostic |
| `post` | 21 hooks, 2026 Interest Graph rules (saves/dwell time, 60-90m window), 6-10 slide PDF carousels, 9 comment types, repurposing, newsletters, company pages, audits |
| `profile` | **Your own** LinkedIn profile only (hard refusal on candidates): 100-pt non-appearance audit, 2026 SEO headline, About, Experience, Featured |
| `bd` | Specialty positioning, exclusive pitch, fee proposals, objection replies, placement case studies, PSL bid gate, key-client/90-day plans, offline email QA |

Plus `linkedin-studio-setup` for guided setup of `voice.md` (from 3 real writing samples) and local `company.md`.

## 6 offline Python tools (native in Hermes, CLI everywhere else)

| Hermes tool | Standalone CLI | What it does |
|---|---|---|
| `linkedin_studio_humanize` | `scripts/humanize.py` | 3-pass cleaner (invisible chars, typography, merged **209-term** slop/watch lexicon) + structural tell flags |
| `linkedin_studio_detect` | `scripts/detect.py` | 5-check local AI-tell panel (`BURSTINESS`, `SPECIFICITY`, `SLOP DENSITY`, `FINGERPRINT`, `VOICE`) + before/after delta |
| `linkedin_studio_hooks` | `scripts/hooks.json` | Filter/query all 21 hook formulas with patterns, examples, `best_for`, and `trap` |
| `linkedin_studio_check_copy` | `scripts/check_copy.py` | Pre-send channel QA (`invite` <200 chars & zero asks, mobile fold, hashtags/links, opt-out line, `[FILL:]`/`[confirm:]`, Gate 4 guard) |
| `linkedin_studio_check_boolean` | `scripts/check_boolean.py` | Boolean/X-ray validator (balanced quotes/parens, LinkedIn vs X-ray syntax, OR-group bloat, bare generic title traps, Gate 4 guard) |
| `linkedin_studio_profile_status` | — | Read-only health check for `voice.md`, `company.md`, lexicons, and stray data files |

## Installation

### Hermes Agent
```bash
hermes plugins install Dizang/linkedin-studio
hermes plugins enable linkedin-studio
```
Optional: store your filled `voice.md` and `company.md` outside the plugin folder and point `plugins.entries.linkedin-studio.settings.profiles_dir` at that private local directory.

### Claude Code
```text
/plugin marketplace add Dizang/linkedin-studio
/plugin install linkedin-studio@linkedin-studio-marketplace
```

### Antigravity (AGY)
```bash
agy plugin install https://github.com/Dizang/linkedin-studio
```
Or clone directly into `.agents/plugins/linkedin-studio/` (or `~/.gemini/config/plugins/linkedin-studio/`).

### Cursor / Codex / Open Agent Skills
- **Cursor / Codex:** Point plugin discovery at this repository (`.cursor-plugin/plugin.json` and `.codex-plugin/plugin.json` included).
- **Open Agent Skills CLI:** `npx skills add Dizang/linkedin-studio`

### Standalone CLI usage (Python 3.10+, zero external dependencies)
```bash
python3 skills/linkedin-studio/scripts/humanize.py draft.txt -o clean.txt --report
python3 skills/linkedin-studio/scripts/detect.py draft.txt clean.txt
python3 skills/linkedin-studio/scripts/check_copy.py invite invite.txt
python3 skills/linkedin-studio/scripts/check_boolean.py linkedin '("Backend Engineer" OR "Platform Engineer") AND Python'
```

## Running tests

```bash
python3 -m unittest discover -s tests -v
```

## Provenance & Licence

MIT Licensed. See [SOURCES.md](./SOURCES.md) for all five upstream MIT repositories, exact commit SHAs, full licence texts, and security-audit resolutions.
