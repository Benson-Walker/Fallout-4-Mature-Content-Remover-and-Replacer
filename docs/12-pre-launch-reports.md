# 12. The two documents you read before the first launch

Spoiler-free. Generated, not hand-written, so nothing gets left out:
`scripts/report/make_reports.py` reads the build checker's results
(`scripts/verify/verify_build.py`), the hand-kept list of by-design items and the
evidence log, and writes both documents. They're regenerated after every build.

## 1. Remaining list (`remaining-list.md`)

Everything still in the game above the Teen line, one row per thing:

| Column | Meaning |
|---|---|
| Id | `R001`, `R002`… The details (what exactly, where) are in `spoilers/scans/remaining-details.md`, only if you choose to look |
| Type | Kind of content: strong language, gore props, flirting, revealing clothing… |
| Base game / add-on | Where it comes from |
| Kind of place | A spoken line, a terminal, a placed object, clothing… Never *which* place |
| Status | **not fixed**: a change didn't land, fix it before launch · **flagged**: can't be fixed without side effects, needs your decision · **avoidable** · **softened** · **unavoidable** · **by design** |
| Why | Spoiler-free reason |

Three sections:
- **Tier 1: must be gone.** Each item is fixed before the first launch, or you accept it
  **by id** in the decision log. Nothing is accepted for you.
- **Tier 2: reduced, a few leftovers OK** (decision 18).
- **Part of the game by design or by your decisions:** always listed, so nothing is
  hidden. Examples: the story's dark themes (softened), combat, the chems and drinks
  you chose to keep, and mild innuendo that a word scan can't detect.

## 2. Confidence report (`confidence-report.md`)

One row per Tier 1 area, with the evidence behind it:

| Level | Meaning |
|---|---|
| **High** | Every automatic check and every review for that area passed |
| **Medium** | Passed, but something is flagged (e.g. a gore material shared with normal models) |
| **Not yet checked** | A check or review hasn't been done yet |
| **Low** | A check failed |

**Verdict:** **READY FOR YOUR DECISION** only when every Tier 1 area is proven (no Low,
no Not yet checked) and no Tier 1 item is still "not fixed". Otherwise **NOT READY**,
with the reasons. "Ready" means you decide, not that it's clean: the report always
says a word scan can't see meaning.

## Inputs

| File | What | Kept by |
|---|---|---|
| `verify_results.json` + `verify_details.csv` | The build checker's output | `verify_build.py` |
| `remaining-manual.csv` | By-design items (start from `scripts/report/remaining-manual.template.csv`) plus anything the reviews find. Only its `details` column may name things | Claude, from the reviews |
| `evidence.csv` | Checks the tools can't run themselves: image reviews, the kill-camera mod's file check, the profile gore settings, the voice pilot. Start from `scripts/report/evidence.template.csv`; a blank status = not done | Claude, as each is done |

```
python3 scripts/report/make_reports.py --verify spoilers/scans/verify \
    --manual spoilers/scans/remaining-manual.csv --evidence spoilers/scans/evidence.csv \
    --out environment/reports --spoilers-out spoilers/scans
```

## Example (generated from the test data)

Synthetic, from the tests' "everything failed" world. Only the format is real:

```
## Tier 1: must be gone (12)
| R001 | Flirting           | Base game | a dialogue choice      | not fixed | still selectable |
| R002 | Gore props         | Base game | a placed object        | not fixed | still visible |
| R012 | Gore in scenery    | —         | scenery shared with normal models | flagged | can't be blanked without hiding ordinary things too |

Verdict: NOT READY.
| Gore props and decorations | Low  | FAIL: listed props … / WARN: shared materials … | gore image review: not done yet |
| Combat gore, blood and kill cameras | High | PASS: profile gore settings / PASS: kill-camera mod checked | — |
```

Tests: `python3 -I scripts/report/tests/test_make_reports.py`, 5 tests:
- READY only when everything is proven
- NOT READY when checks failed, or when reviews aren't done
- one item per thing, however many problems it has
- stable ids
- **no ids, editor ids, cell names or words leak into either document**
