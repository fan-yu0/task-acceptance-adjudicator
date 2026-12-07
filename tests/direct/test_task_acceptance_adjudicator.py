import json
import sys


TASK = "task-001"
SUBMISSION = "sub-001"
BRIEF_URL = "https://market.example.org/tasks/task-001"
EVIDENCE_URL = "https://worker.example.org/submissions/sub-001"
DUE = "2026-12-31"
SUBMITTED = "2026-12-15"
REWARD = 1_000_000

BRIEF = (
    "Build a small agent task runner. Required acceptance criteria: "
    "working implementation, tests, documentation, and a live demo. "
    "The worker must show public evidence for each criterion. Due 2026-12-31."
)

EVIDENCE = (
    "Task 001 delivery. Implementation: https://github.com/worker/agent-runner. "
    "Tests: 24 passing in CI. Docs: https://docs.worker.example.org/agent-runner. "
    "Demo: https://agent-runner.example.org. Integration: used by two teams."
)


def _mock(vm, brief=BRIEF, evidence=EVIDENCE, finding=None):
    vm.mock_web(
        r".*market\.example\.org/tasks/task-001.*",
        {"status": 200, "body": brief},
    )
    vm.mock_web(
        r".*worker\.example\.org/submissions/sub-001.*",
        {"status": 200, "body": evidence},
    )
    if finding is not None:
        vm.mock_llm(r".*TASK ACCEPTANCE REVIEW.*", json.dumps(finding))


def _finding(present=15, consistency="consistent", reasoning="Criteria linked."):
    return {
        "present": present,
        "consistency": consistency,
        "reasoning": reasoning,
    }


def _register(contract, vm, publisher, mask=15, due=DUE, reward=REWARD):
    vm.sender = publisher
    contract.register_task(
        TASK,
        "Agent task runner",
        "Acme Worker",
        BRIEF_URL,
        mask,
        reward,
        due,
    )


def _warp(vm, date):
    timestamp = date + "T12:00:00Z"
    vm.warp(timestamp)
    gl = sys.modules.get("genlayer.gl")
    if gl is not None and hasattr(gl, "message_raw"):
        gl.message_raw["datetime"] = timestamp


def _submit(
    contract,
    vm,
    submitter,
    submitted=SUBMITTED,
    evidence_url=EVIDENCE_URL,
    warp=True,
):
    if warp:
        _warp(vm, submitted)
    vm.sender = submitter
    contract.submit_work(
        SUBMISSION,
        TASK,
        evidence_url,
        submitted,
    )


def test_all_required_criteria_are_accepted(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _submit(contract, direct_vm, direct_bob)
    _mock(direct_vm, finding=_finding(present=15))

    contract.assess(SUBMISSION)

    result = contract.get_submission(SUBMISSION)
    assert result["state"] == 1
    assert result["decision"] == 1
    assert result["present_mask"] == 15
    assert result["missing_mask"] == 0
    assert result["award_bps"] == 10000
    assert int(contract.award_amount(SUBMISSION)) == REWARD
    assert contract.is_task_accepted(SUBMISSION) is True


def test_extra_criteria_do_not_block_acceptance(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice, mask=15)
    _submit(contract, direct_vm, direct_bob)
    _mock(direct_vm, finding=_finding(present=31))

    contract.assess(SUBMISSION)

    result = contract.get_submission(SUBMISSION)
    assert result["decision"] == 1
    assert result["missing_mask"] == 0
    assert result["award_bps"] == 10000


def test_missing_demo_is_partial(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice, mask=15)
    _submit(contract, direct_vm, direct_bob)
    _mock(direct_vm, finding=_finding(present=7))

    contract.assess(SUBMISSION)

    result = contract.get_submission(SUBMISSION)
    assert result["decision"] == 2
    assert result["present_mask"] == 7
    assert result["missing_mask"] == 8
    assert result["award_bps"] == 7500
    assert int(contract.award_amount(SUBMISSION)) == 750_000
    assert "demo" in result["missing"]
    assert contract.is_task_accepted(SUBMISSION) is False


def test_only_implementation_is_partial(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice, mask=15)
    _submit(contract, direct_vm, direct_bob)
    _mock(direct_vm, finding=_finding(present=1))

    contract.assess(SUBMISSION)

    result = contract.get_submission(SUBMISSION)
    assert result["decision"] == 2
    assert result["award_bps"] == 2500
    assert int(contract.award_amount(SUBMISSION)) == 250_000


def test_no_required_criterion_is_rejected(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice, mask=15)
    _submit(contract, direct_vm, direct_bob)
    _mock(direct_vm, finding=_finding(present=16))

    contract.assess(SUBMISSION)

    result = contract.get_submission(SUBMISSION)
    assert result["decision"] == 3
    assert result["award_bps"] == 0
    assert int(contract.award_amount(SUBMISSION)) == 0
    assert "no required acceptance criterion" in result["reasoning"]


def test_late_submission_is_rejected(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _submit(contract, direct_vm, direct_bob, submitted="2027-01-01")
    _mock(direct_vm, finding=_finding(present=15))

    contract.assess(SUBMISSION)

    result = contract.get_submission(SUBMISSION)
    assert result["decision"] == 3
    assert result["award_bps"] == 0
    assert "due date" in result["reasoning"]


def test_backdated_submission_is_rejected(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _warp(direct_vm, "2027-01-01")
    try:
        _submit(contract, direct_vm, direct_bob, submitted=SUBMITTED, warp=False)
        raised = False
    except Exception:
        raised = True
    assert raised is True


def test_unreadable_brief_needs_review(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _submit(contract, direct_vm, direct_bob)
    _mock(direct_vm, brief="")

    contract.assess(SUBMISSION)

    result = contract.get_submission(SUBMISSION)
    assert result["decision"] == 4
    assert result["consistency"] == "insufficient"
    assert result["present_mask"] == 0
    assert result["award_bps"] == 0


def test_unreadable_evidence_needs_review(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _submit(contract, direct_vm, direct_bob)
    _mock(direct_vm, evidence="")

    contract.assess(SUBMISSION)

    result = contract.get_submission(SUBMISSION)
    assert result["decision"] == 4
    assert result["consistency"] == "insufficient"


def test_conflicting_evidence_needs_review(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _submit(contract, direct_vm, direct_bob)
    _mock(direct_vm, finding=_finding(present=15, consistency="conflicting"))

    contract.assess(SUBMISSION)

    result = contract.get_submission(SUBMISSION)
    assert result["decision"] == 4
    assert result["consistency"] == "conflicting"
    assert result["award_bps"] == 0


def test_duplicate_submission_is_rejected(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _submit(contract, direct_vm, direct_bob)
    try:
        _submit(contract, direct_vm, direct_bob)
        raised = False
    except Exception:
        raised = True
    assert raised is True


def test_invalid_required_mask_is_rejected(
    direct_vm, direct_deploy, direct_alice
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    direct_vm.sender = direct_alice
    try:
        contract.register_task(
            TASK,
            "Agent task runner",
            "Acme Worker",
            BRIEF_URL,
            0,
            REWARD,
            DUE,
        )
        raised = False
    except Exception:
        raised = True
    assert raised is True


def test_invalid_due_date_is_rejected(
    direct_vm, direct_deploy, direct_alice
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    direct_vm.sender = direct_alice
    try:
        contract.register_task(
            TASK,
            "Agent task runner",
            "Acme Worker",
            BRIEF_URL,
            15,
            REWARD,
            "2026-02-30",
        )
        raised = False
    except Exception:
        raised = True
    assert raised is True


def test_only_task_publisher_can_withdraw_submission(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _submit(contract, direct_vm, direct_bob)
    direct_vm.sender = direct_bob
    try:
        contract.withdraw_submission(SUBMISSION)
        raised = False
    except Exception:
        raised = True
    assert raised is True


def test_withdrawn_task_rejects_new_submission(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    direct_vm.sender = direct_alice
    contract.withdraw_task(TASK)
    try:
        _submit(contract, direct_vm, direct_bob)
        raised = False
    except Exception:
        raised = True
    assert raised is True


def test_withdrawn_task_invalidates_existing_acceptance(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _submit(contract, direct_vm, direct_bob)
    _mock(direct_vm, finding=_finding(present=15))

    contract.assess(SUBMISSION)
    assert contract.is_task_accepted(SUBMISSION) is True

    direct_vm.sender = direct_alice
    contract.withdraw_task(TASK)

    assert contract.get_task(TASK)["state"] == 2
    assert contract.is_task_accepted(SUBMISSION) is False


def test_fail_closed_leader_requires_the_exact_payload(direct_deploy):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    good = {
        "present": 0,
        "consistency": "insufficient",
        "reasoning": "task brief or submission evidence could not be read",
    }
    assert contract._is_fail_closed(good) is True
    assert contract._is_fail_closed(
        {"present": 1, "consistency": "insufficient", "reasoning": good["reasoning"]}
    ) is False
    assert contract._is_fail_closed(
        {"present": 0, "consistency": "consistent", "reasoning": good["reasoning"]}
    ) is False
    assert contract._is_fail_closed(
        {"present": 0, "consistency": "insufficient", "reasoning": "short"}
    ) is False
    assert contract._is_fail_closed("garbage") is False


def test_unknown_submission_has_no_award(direct_deploy):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    assert int(contract.award_amount("missing")) == 0
    assert contract.is_task_accepted("missing") is False


def test_list_by_task_returns_only_its_submissions(
    direct_vm, direct_deploy, direct_alice, direct_bob
):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _submit(contract, direct_vm, direct_bob)

    assert contract.list_by_task(TASK) == [SUBMISSION]
    assert contract.list_by_task("other-task") == []


def test_policy_meta_is_stable(direct_deploy):
    contract = direct_deploy("contracts/task_acceptance_adjudicator.py")
    policy = contract.policy_meta()
    assert policy["policy_version"] == "task-acceptance-v1"
    assert policy["accepted"] == 1
    assert policy["partial"] == 2
    assert policy["rejected"] == 3
    assert policy["review_required"] == 4
    assert policy["implementation"] == 1
    assert policy["tests"] == 2
    assert policy["docs"] == 4
    assert policy["demo"] == 8
    assert policy["integration"] == 16
    assert policy["all_criteria"] == 31
