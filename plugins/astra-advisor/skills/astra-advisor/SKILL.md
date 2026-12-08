---
name: astra-advisor
description: Route a concrete independent review to Sol Low, Astra Low, or Astra Medium. Use when explicitly requested, for consequential unresolved technical decisions, or when evidence contradicts two plausible diagnoses. Skip routine changes.
---

# Independent consultation

Sol owns the plan, implementation, verification, and final answer.

| Situation | Role | Model and reasoning |
| --- | --- | --- |
| Routine fix or a check that a test can settle | Work directly | Sol Medium |
| A narrow review of a proposed change, test gap, or localized regression | `sol_reviewer` | GPT-6.2 Sol Low |
| A specific unresolved technical question with bounded impact, or two credible diagnostic hypotheses ruled out by evidence | `astra_advisor_low` | GPT-6.2 Astra Low |
| Risk to durable data, authorization, payments, production contracts, or difficult state coordination | `astra_advisor` | GPT-6.2 Astra Medium |
| Required review of an IT.club teaching article | `astra_advisor` | GPT-6.2 Astra Medium |

Pick the relevant role directly. A busy port, lock, unavailable dependency, or two retries of the same failed guess do not trigger consultation. Ask again only if concrete new evidence changes the question or leaves a consequential risk unresolved. For IT.club teaching articles, follow the project standard for full materials and repeated review with the same reviewer.

## User requests

- «Сделай сам» skips discretionary consultation.
- «Спроси у Астры» and «устрой независимое ревью» select Astra Medium unless the user names another setting.
- «Дай на быструю проверку» selects Sol Low.
- «Экономный режим» skips discretionary consultation except for substantive unresolved risk to data, access, or production.
- Explicit model or effort choices take precedence over defaults. If explicitly asked to skip even required article review, report the draft as unreviewed.

## Start and verify

Resolve `<skill-dir>` to the directory of this loaded SKILL.md.

1. Start a fresh native subagent without inherited chat. Use the named role if supported. When only model overrides are available, set the exact model and effort from the table and explicitly require read-only review with no delegation or external calls. Use a short prompt and only the relevant paths or excerpts. Include one concrete question, constraints, evidence, and the proposed options if relevant. Keep article material complete where required.
2. Generate a UUID (for example via `uuidgen`) and use `advisor_` plus the UUID without hyphens as the agent task name when supported. Include a standalone line `advisor-consultation: ROLE UUID` in the initial prompt. Ask for the recommendation, a concrete failure case, and the smallest check that can distinguish the options.
3. Continue independent work. Wait for the advice before making the decision it covers. Verify relevant claims with the owning code or a test.
4. After verification, record the result with `python3 <skill-dir>/scripts/stats.py record UUID ROLE OUTCOME`. Use `found_issue`, `changed_decision`, `confirmed`, `inconclusive`, or `unavailable`. Keep prompts, code, and personal data out of the outcome log. If the advice affected the outcome, briefly say how.
5. For a local usage report run `python3 <skill-dir>/scripts/stats.py report --days 7`. Token counts come from the session logs. The report estimates Standard credits, separate from the shared subscription allowance.
