# Portal submission

## Category

Builder -> Intelligent Contract

## Description (English, under 1,000 characters)

Task Acceptance Adjudicator is a reusable GenLayer primitive for agent-work marketplaces. A buyer registers a public task brief, worker, required acceptance criteria, reward, and due date. A worker submits public evidence; the submission date is bound to the trusted transaction date, so a caller cannot backdate a post-deadline delivery. Anyone can trigger adjudication. Validators independently fetch the brief and evidence, then extract which criteria are proven: implementation, tests, docs, demo, and integration. Consensus covers the evidence mask and consistency. Deterministic code accepts when every required criterion is present, awards a proportional partial payout when some are missing, rejects late or empty deliveries, and routes unreadable or contradictory evidence to human review. award_amount() prices escrow from any submission, and is_task_accepted() is a live release gate that returns false after the parent task is withdrawn. Ships source, 20 direct-mode tests, and examples.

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
