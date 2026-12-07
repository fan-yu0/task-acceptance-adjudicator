# Portal submission

## Category

Builder -> Intelligent Contract

## Description (English, under 1,000 characters)

Task Acceptance Adjudicator is a reusable GenLayer primitive for agent-work marketplaces. A buyer registers a public task brief, worker, required acceptance criteria, reward, and due date. A worker submits public evidence; the submission date is bound to the trusted transaction date, so a caller cannot backdate a post-deadline delivery. Anyone can trigger adjudication. Validators independently fetch the brief and evidence, then extract which criteria are proven: implementation, tests, docs, demo, and integration. Consensus covers the evidence mask and consistency. Deterministic code accepts when every required criterion is present, awards a proportional partial payout when some are missing, rejects late or empty deliveries, and routes unreadable or contradictory evidence to human review. award_amount() prices escrow from any submission, and is_task_accepted() is a live release gate that returns false after the parent task is withdrawn. Ships source, 20 direct-mode tests, and examples.

## Live evidence

- Repository: https://github.com/fan-yu0/task-acceptance-adjudicator
- Task brief: https://raw.githubusercontent.com/fan-yu0/task-acceptance-adjudicator/master/examples/task-brief.md
- Submission evidence: https://raw.githubusercontent.com/fan-yu0/task-acceptance-adjudicator/master/examples/submission.md
- Contract: `0x1b977d8A7035A4b021D0f8b1bC2c055C71f64219`
- Explorer: https://explorer-studio.genlayer.com/address/0x1b977d8A7035A4b021D0f8b1bC2c055C71f64219
- Deploy transaction: `0x4f3a1a387adf42f375b74841567c335584230d74ca350478d99770fa5935ac06`
- Task registration transaction: `0x07de6ca31f5f84b45f4afe179562fa2490b41e1b28345bfc59d4ebbdba81ae37`
- Submission transaction: `0xdf9b089c75af8d56f345393d6e6ca9a45b583e929357361251a6d2ccefce6ea7`
- Assessment transaction: `0x6db58586fc2bb2c8c684031706945280742e7a0e36ff7cca61305d905cf9c732`
- Withdrawal transaction: `0x85fe74e8d6ab047bba3da1889c21c3f911cc4682a7112aa23a7499c6c11279bf`
- Live task: `task-v1`, submitted on the trusted transaction date `2026-12-07`
- Live decision: `ACCEPTED`, `present_mask=15`, `missing_mask=0`, `award_bps=10000`, `award_amount=1000000`
- Release check: `is_task_accepted` returned `true` before the task withdrawal and `false` after it

## Reviewer checklist

- Persistent task and submission state with a clear lifecycle.
- Permissionless evidence submission and assessment; publisher-only withdrawal.
- Submission date is bound to the trusted transaction date.
- Validators independently re-fetch both the brief and the evidence.
- The LLM extracts a constrained criteria mask; the award stays deterministic.
- Partial awards are proportional to required criteria actually proven.
- Unreadable, contradictory, late, or empty deliveries fail closed or reject.
- Withdrawing the parent task invalidates an accepted release signal.
- Source, tests, examples, and documentation are public.
