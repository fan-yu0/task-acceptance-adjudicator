# Task Acceptance Adjudicator

A reusable GenLayer primitive for agent-work marketplaces such as Taskmarket.

A buyer registers a public task brief, the worker, the required acceptance
criteria, a reward, and a due date. A worker submits public evidence. Anyone
can trigger adjudication. Validators independently fetch the brief and the
evidence, extract which criteria are actually proven, and reach consensus on a
constrained evidence mask. Deterministic contract code then accepts, partially
accepts, rejects, or routes the submission to human review, and prices the
award from the stored mask.

## Why it needs a judgement layer

"Did this delivery satisfy the task?" depends on prose: what the brief asked
for, what the worker actually shipped, and whether the evidence is real. An EVM
cannot read the repository, test output, docs, or demo. A single evaluator
becomes the party that decides whether the worker gets paid. GenLayer
validators each fetch the sources and agree on the evidence mask; only then
does the deterministic award rule run.

## Acceptance policy (`task-acceptance-v1`)

| Bit | Criterion |
| --- | --- |
| 1 | Working implementation or source repository |
| 2 | Tests, CI results, or other verification evidence |
| 4 | Documentation |
| 8 | Live demo, deployed artifact, or runnable example |
| 16 | Integration, adoption, users, or external reference |

Decision order:

1. Evidence is unreadable, contradictory, or off-topic -> `REVIEW_REQUIRED`.
2. Submitted after the task's due date -> `REJECTED`.
3. Every required bit is present -> `ACCEPTED`, award 10000 bps.
4. No required bit is present -> `REJECTED`, award 0 bps.
5. Some required bits are missing -> `PARTIAL`, award is the share of required
   criteria proven, rounded down.

`present_mask`, `missing_mask`, `award_bps`, consistency, and the full reasoning
trail are stored on-chain.

## Trusted submission date

`submit_work` accepts a `submitted_on` date only when it matches the
transaction's trusted UTC date. A caller cannot backdate a post-deadline
submission by supplying an earlier date. `assess` compares the stored trusted
date with the task's due date.

## Contract interface

| Function | Type | Notes |
| --- | --- | --- |
| `register_task(task_id, title, worker, brief_url, required_mask, reward, due_date)` | write | Registers a public brief, criteria mask, positive reward, and real calendar date |
| `submit_work(submission_id, task_id, evidence_url, submitted_on)` | write | Permissionless evidence submission; `submitted_on` must match the trusted transaction date |
| `assess(submission_id)` | write | Permissionless assessment; runs the consensus read |
| `withdraw_submission(submission_id)` | write | Task publisher only |
| `withdraw_task(task_id)` | write | Task publisher only |
| `is_task_accepted(submission_id)` | view | Release signal; false after the parent task is withdrawn |
| `award_amount(submission_id)` | view | `reward * award_bps // 10000` |
| `get_task(task_id)` | view | Brief, criteria, reward, due date, state |
| `get_submission(submission_id)` | view | Decision, masks, award bps, consistency, reasoning |
| `list_by_task(task_id)` | view | Submission ids for a task |
| `policy_meta()` | view | Frozen criteria and decision values |

Other contracts consume `award_amount(submission_id)` to release escrow, or
`is_task_accepted(submission_id)` for a boolean acceptance gate.

## Fail-closed evidence handling

If either the brief or the evidence cannot be read, the leader must return the
complete fail-closed payload: `present == 0`,
`consistency == "insufficient"`, and the exact reason
`task brief or submission evidence could not be read`. Validators reject a
bare zero mask, a wrong consistency label, a different reason, or a malformed
payload.

## Tests

```bash
python -m pytest tests/direct -q
```

The direct-mode tests mock both web fetches and the LLM call to exercise
acceptance, extra criteria, partial awards, rejection, late and backdated
submissions, unreadable and contradictory evidence, duplicate ids, invalid
masks and dates, publisher-only withdrawal, withdrawal invalidating an
acceptance, award arithmetic, fail-closed validation, listing, and policy
stability.

## Live deployment

| Field | Value |
| --- | --- |
| Network | GenLayer Studio |
| Contract | `0x1b977d8A7035A4b021D0f8b1bC2c055C71f64219` |
| Deploy tx | `0x4f3a1a387adf42f375b74841567c335584230d74ca350478d99770fa5935ac06` |
| Task | `task-v1` |
| Task registration tx | `0x07de6ca31f5f84b45f4afe179562fa2490b41e1b28345bfc59d4ebbdba81ae37` |
| Submission | `sub-v1` |
| Submission tx | `0xdf9b089c75af8d56f345393d6e6ca9a45b583e929357361251a6d2ccefce6ea7` |
| Assessment tx | `0x6db58586fc2bb2c8c684031706945280742e7a0e36ff7cca61305d905cf9c732` |
| Withdrawal tx | `0x85fe74e8d6ab047bba3da1889c21c3f911cc4682a7112aa23a7499c6c11279bf` |
| Live decision | `ACCEPTED` - implementation, tests, docs and deployed artifact evidenced |
| Masks | `present_mask=15`, `missing_mask=0` |
| Award | `award_bps=10000`, `award_amount=1000000` |
| Release check | `is_task_accepted` was `true` before withdrawal and `false` after |

The live scenario deliberately withdraws the parent task after acceptance. The
submission decision remains `ACCEPTED` for audit, while the release signal
flips to `false`. See `evidence/live.json` for the captured reads and
transactions.
