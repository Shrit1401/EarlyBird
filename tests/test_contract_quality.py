from earlybird.contract_quality import classify_contract_quality


def test_ceiling_only_idiq_is_low_score() -> None:
    cq = classify_contract_quality(
        award_type=None,
        description="IDIQ contract ceiling",
        obligation_amount=None,
        award_amount=500_000_000,
        potential_total_value=500_000_000,
    )
    assert cq.ceiling_only is True
    assert cq.score <= 3


def test_funded_award_high_score() -> None:
    cq = classify_contract_quality(
        award_type=None,
        description="Services",
        obligation_amount=2_000_000,
        award_amount=2_000_000,
        potential_total_value=None,
    )
    assert cq.label == "new_funded_award"
    assert cq.score == 22


def test_task_order_and_modification_are_below_funded_award() -> None:
    funded = classify_contract_quality(
        award_type=None,
        description="Services",
        obligation_amount=2_000_000,
        award_amount=2_000_000,
        potential_total_value=None,
    )
    task = classify_contract_quality(
        award_type=None,
        description="Task order for services",
        obligation_amount=2_000_000,
        award_amount=2_000_000,
        potential_total_value=None,
    )
    mod = classify_contract_quality(
        award_type=None,
        description="Modification to existing award",
        obligation_amount=2_000_000,
        award_amount=2_000_000,
        potential_total_value=None,
    )
    assert funded.score > task.score > mod.score
