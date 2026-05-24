from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ContractQuality:
    label: str
    score: int
    ceiling_only: bool
    notes: str


def classify_contract_quality(
    *,
    award_type: str | None,
    description: str | None,
    obligation_amount: float | None,
    award_amount: float | None,
    potential_total_value: float | None,
) -> ContractQuality:
    """Heuristic v0 contract quality classifier.

    This is intentionally conservative; it is better to under-score than to treat
    a ceiling as real near-term revenue.
    """
    text = f"{award_type or ''} {description or ''}".upper()

    # Ceiling-only detection: potential/ceiling present but no obligation signal.
    ceiling_only = False
    if potential_total_value is not None and (obligation_amount is None or obligation_amount == 0):
        # If award_amount is missing or equals potential, treat as ceiling-ish.
        if award_amount is None or abs(float(potential_total_value) - float(award_amount)) < 1e-6:
            ceiling_only = True

    if "MODIFICATION" in text or "MOD" in text:
        return ContractQuality("modification", 8, ceiling_only, "keyword")
    if "TASK ORDER" in text:
        return ContractQuality("task_order", 16, ceiling_only, "keyword")
    if "DELIVERY ORDER" in text:
        return ContractQuality("delivery_order", 15, ceiling_only, "keyword")
    if "PURCHASE ORDER" in text:
        return ContractQuality("purchase_order", 14, ceiling_only, "keyword")
    if "IDIQ" in text or "INDEFINITE" in text:
        return ContractQuality("idiq_or_ceiling", 3 if ceiling_only else 12, ceiling_only, "keyword")
    if "BPA" in text or "BLANKET PURCHASE" in text:
        return ContractQuality("bpa", 2 if ceiling_only else 10, ceiling_only, "keyword")

    # Funded definitive: obligation present and non-trivial.
    if obligation_amount is not None and obligation_amount > 0:
        return ContractQuality("new_funded_award", 22, ceiling_only, "obligation_present")

    return ContractQuality("unknown", 10, ceiling_only, "default")
