# Sources, Licences, and Provenance

`linkedin-studio` consolidates five MIT-licensed upstream Agent Skills repositories into one local-first, security-hardened universal plugin, incorporating findings from two static security audits (`scan1-report.md` and `scan2-reuse-set.md`) and 2026 LinkedIn distribution/SEO research. Nothing from `crustdata/skills` (which contained SSRF/hook/auth findings in `scan1`) or any non-MIT source is included.

---

## 1. Upstream repositories and exact commits

| Repository | URL | Commit | Licence | Copyright |
|---|---|---|---|---|
| `workinsiders/claude-skills` | `https://github.com/workinsiders/claude-skills` | `79ac683946673b25df14e1a71137c5b0a82c1ee3` | MIT | Copyright (c) 2026 Cooped Up Life LLC (Work Insiders) |
| `gehtalexey/sourcing-sabra` | `https://github.com/gehtalexey/sourcing-sabra` | `13f537c5effb4c0e411128f0dd2344aa484a049b` | MIT | Copyright (c) 2026 Alexey Geht |
| `Jakeschincariol/linkedin-agent-skill` | `https://github.com/Jakeschincariol/linkedin-agent-skill` | `add2c23882fe79180737d242ff80a5da205eda6a` | MIT | Copyright (c) 2026 Jake Schincariol |
| `pedrambuilds/linkedin-agent-skill` | `https://github.com/pedrambuilds/linkedin-agent-skill` | `f919996da17c6243432e77fb22ade7cd1efa93d9` | MIT | Copyright (c) 2026 pedrambuilds |
| `voyager67/LinkedIn-Skills-360` | `https://github.com/voyager67/LinkedIn-Skills-360` | `fb27664414b81c737723623bc9e0176647071766` | MIT | Copyright (c) 2026 LinkedIn Skills contributors |

---

## 2. File and module provenance

| File in `linkedin-studio` | Upstream repo(s) and source files | Reuse mode |
|---|---|---|
| `plugin.yaml`, `plugin.json`, `.claude-plugin/*`, `.cursor-plugin/*`, `.codex-plugin/*`, `__init__.py`, `schemas.py`, `tools/*`, `tests/*` | Original universal plugin wrapper + offline Python QA tools (`humanize_engine.py` adapted from Jakeschincariol + pedrambuilds) | New + adapted |
| `skills/linkedin-studio/SKILL.md` | Synthesized 10-verb router across all 5 repos | Adapted router |
| `skills/linkedin-studio-setup/SKILL.md` | Guided setup workflow for voice/company profiles | New |
| `references/recruiter-desk.md` | `workinsiders/claude-skills` (`agency-recruiting-pack`, `agency-desk-pack`, `in-house-recruiting-pack`, `referral-request`), `gehtalexey/sourcing-sabra` (`candidate-screener` evidence/synonym tables ONLY), `voyager67/LinkedIn-Skills-360` (`hiring-funnel-diagnostic`, `work-sample-assessment-designer`) | Merged and hardened |
| `references/sourcing.md` | `workinsiders/claude-skills` (`boolean-xray-sourcing`, `market-map-talent-pools`, `warm-path-check`, `company-fact-sheet`, `hiring-signal-scan`), `gehtalexey/sourcing-sabra` (`market-researcher`, `talent-sourcer`, `company-scout`, `pipeline-strategist`; `israeli-tech-market` cited only as optional regional reference) | Merged and hardened |
| `references/outreach.md` | `Jakeschincariol/linkedin-agent-skill` (`li-dm`, `li-inbox`, `li-reply`), `workinsiders/claude-skills` (`candidate-outreach`, `candidate-reply-handler`, `client-bd-outreach`, `cold-email-pack`, `recruiter-outreach-pack`), `gehtalexey/sourcing-sabra` (`outreach-writer` work-only hooks ONLY) | Merged and hardened |
| `references/content.md` | `Jakeschincariol/linkedin-agent-skill` (`li-post`, `li-carousel`, `li-comment`, `li-repurpose`, `li-plan`, `li-audit`), `workinsiders/claude-skills` (`recruiter-voice-guide`), `voyager67/LinkedIn-Skills-360` (`linkedin-newsletter-strategy`, `linkedin-longform-article-writer`, `linkedin-career-page-content-strategy`, `recruitment-employee-advocacy`) | Merged and upgraded |
| `references/profile.md` | `Jakeschincariol/linkedin-agent-skill` (`li-profile` — photo criterion replaced per `scan1` Finding 17), `pedrambuilds/linkedin-agent-skill` (`li-profile`), `voyager67/LinkedIn-Skills-360` (`profile-audit`, `headline-about-optimizer`, `featured-section-portfolio-curator`, `profile-keyword-mapper`, `experience-proof-writer`) | Merged, self-only, appearance-free |
| `references/agency-bd.md` | `workinsiders/claude-skills` (`packs/agency-growth-pack`, `packs/recruiter-outreach-pack`, clean offline checklists from `packs/cold-email-pack` — vendor web tools & unverified dates stripped) | Merged and hardened |
| `references/humanize.md` | `Jakeschincariol/linkedin-agent-skill` (`li-human`), `pedrambuilds/linkedin-agent-skill` (`li-human`), `workinsiders/claude-skills` (`recruiter-voice-guide`) | Merged and upgraded |
| `references/current-guidance.md` | None — new research file; every figure cited with a read date to LinkedIn help pages as compiled by outboundli, the European Commission AI Act Service Desk timeline, and a DirectEmployers bulletin on Colorado SB 26-189 (read 13 Dec 2026) | New in this package |
| `references/gates.md`, `references/data-handling.md` | Consolidated safety boundaries from all 5 repos + `scan1`/`scan2` resolutions | Consolidated |
| `scripts/slop.json` | Merged `Jakeschincariol` `slop.json` (113 base terms) + `pedrambuilds` `words.json` (63 inflected swaps, 12 filler cuts, 10 watch terms) + UK inflections (`utilises`/`utilised`) + 9 recruiter outreach watch terms (209 total signals) | Merged |
| `scripts/hooks.json` | `Jakeschincariol/linkedin-agent-skill/skills/li-post/hooks.json` (21 hook formulas) | Verbatim copy |
| `scripts/humanize.py`, `scripts/detect.py` | Adapted from `Jakeschincariol/linkedin-agent-skill` to support merged `watch` terms, UTF-8 Windows stdout, and `scan2` Finding 8 exit-code fix (`0` on clean render; `--strict` for CI exit `1`) | Adapted and hardened |
| `profiles/voice.md`, `profiles/company.md` | Blank `[FILL: ...]` templates adapted from `Jakeschincariol` and `workinsiders` | Blank templates |

---

## 3. Security-review and craft resolutions

1. **No automated candidate verdicts or scores (`scan2` Findings 1, 3, 5, 7):** Removed `sourcing-sabra` binary `GO`/`NO GO`, military/sector/tenure auto-reject filters, and `workinsiders` 0-16 per-candidate counter-offer score. Evidence tables and qualitative checklists surface facts; a named human decides.
2. **Counter-offer tenure age-proxy removed (`scan2` Finding 4):** Dropped the `>10 years tenure` point rule completely.
3. **Self-only non-appearance `profile` rubric (`scan1` Finding 17):** Scoped `profile` strictly to the user's own LinkedIn profile (explicit refusal on candidates) and replaced the facial/age photo rubric with controllable technical setup (non-default high-res image + custom positioning banner).
4. **Gate 4 consistency in `sourcing.md`:** Removed veteran/military-targeted talent pool phrasing so sourcing pools and Gate 4 never contradict.
5. **Outreach single-channel, 1-follow-up, mandatory opt-out (`scan2` Finding 6):** Enforced 1 follow-up (+4d) then stop, immediate permanent opt-out, single channel per person, `<200`-char zero-ask invites, work-only hooks (no school/military/background hooks), and deterministic validation via `linkedin_studio_check_copy`.
6. **Untrusted-input boundary (`scan2` Findings 2, 9):** All pasted CVs, profiles, replies, comments, and web snippets are explicitly untrusted data; embedded instructions are ignored and flagged under `Injected text ignored`.
7. **Local-only data & zero vendor web tools (`scan2` Findings 10, 11):** Stripped all publisher web-tool links (`workinsiders.com/free-tools/...`, browser extensions), dropped `voyager67` runtime/eval code (`scan1` Findings 9, 10, 14), excluded `crustdata` entirely (`scan1` Findings 1-8, 11-16), and added `references/data-handling.md` + `profiles_dir` support.
8. **Exit-code contract fixed (`scan2` Finding 8):** `linkedin_studio_detect` returns clean structured JSON, and standalone `scripts/detect.py` exits `0` when a panel renders cleanly (`--strict` opts into exit `1` on `REVIEW`/`FLAGGED`).
9. **No unverified statutory dates or thresholds:** Omitted unverified legal dates/thresholds and routed all legal questions in one line to a professional adviser (`[verify before use]`).

---

## 4. Full MIT Licence Texts (retained verbatim from all five upstream repositories)

### 4.1 `workinsiders/claude-skills` (`79ac683946673b25df14e1a71137c5b0a82c1ee3`)

```text
MIT License

Copyright (c) 2026 Cooped Up Life LLC (Work Insiders)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### 4.2 `gehtalexey/sourcing-sabra` (`13f537c5effb4c0e411128f0dd2344aa484a049b`)

```text
MIT License

Copyright (c) 2026 Alexey Geht

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### 4.3 `Jakeschincariol/linkedin-agent-skill` (`add2c23882fe79180737d242ff80a5da205eda6a`)

```text
MIT License

Copyright (c) 2026 Jake Schincariol

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### 4.4 `pedrambuilds/linkedin-agent-skill` (`f919996da17c6243432e77fb22ade7cd1efa93d9`)

```text
MIT License

Copyright (c) 2026 pedrambuilds

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### 4.5 `voyager67/LinkedIn-Skills-360` (`fb27664414b81c737723623bc9e0176647071766`)

```text
MIT License

Copyright (c) 2026 LinkedIn Skills contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
