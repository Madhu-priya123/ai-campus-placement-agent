
import pytest

from utils.ctc_calculator_service import (
    SUPPORTED_FINANCIAL_YEARS,
    calculate_single_offer,
    calculate_tax_for_income,
    compare_offers,
    load_calculator_assumptions,
)


def test_supported_financial_years():
    assert SUPPORTED_FINANCIAL_YEARS == [
        "FY 2024-25",
        "FY 2025-26",
    ]


def test_default_financial_year_is_fy_2025_26():
    assumptions = load_calculator_assumptions()

    assert assumptions["financial_year"] == "FY 2025-26"
    assert assumptions["standard_deduction"] == 75000


def test_fy_2024_25_assumptions():
    assumptions = load_calculator_assumptions("FY 2024-25")

    assert assumptions["financial_year"] == "FY 2024-25"
    assert assumptions["standard_deduction"] == 75000
    assert assumptions["tax_rebate_limit_87a"] == 700000

    assert [
        (slab["from"], slab["to"], slab["rate"])
        for slab in assumptions["tax_slabs"]
    ] == [
        (0, 300000, 0.0),
        (300000, 700000, 5.0),
        (700000, 1000000, 10.0),
        (1000000, 1200000, 15.0),
        (1200000, 1500000, 20.0),
        (1500000, None, 30.0),
    ]


def test_fy_2025_26_assumptions():
    assumptions = load_calculator_assumptions("FY 2025-26")

    assert assumptions["financial_year"] == "FY 2025-26"
    assert assumptions["standard_deduction"] == 75000
    assert assumptions["tax_rebate_limit_87a"] == 1200000

    assert [
        (slab["from"], slab["to"], slab["rate"])
        for slab in assumptions["tax_slabs"]
    ] == [
        (0, 400000, 0.0),
        (400000, 800000, 5.0),
        (800000, 1200000, 10.0),
        (1200000, 1600000, 15.0),
        (1600000, 2000000, 20.0),
        (2000000, 2400000, 25.0),
        (2400000, None, 30.0),
    ]


def test_fy_2024_25_tax_calculation():
    assumptions = load_calculator_assumptions("FY 2024-25")

    slab_tax, cess, total_tax, rebate_applied = (
        calculate_tax_for_income(925000, assumptions)
    )

    assert slab_tax == 42500
    assert cess == 1700
    assert total_tax == 44200
    assert rebate_applied is False


def test_fy_2025_26_rebate_threshold():
    assumptions = load_calculator_assumptions("FY 2025-26")

    slab_tax, cess, total_tax, rebate_applied = (
        calculate_tax_for_income(1000000, assumptions)
    )

    assert slab_tax == 0
    assert cess == 0
    assert total_tax == 0
    assert rebate_applied is True


def test_same_income_uses_different_year_assumptions():
    fy_2024_25 = load_calculator_assumptions("FY 2024-25")
    fy_2025_26 = load_calculator_assumptions("FY 2025-26")

    old_year_tax = calculate_tax_for_income(1000000, fy_2024_25)
    new_year_tax = calculate_tax_for_income(1000000, fy_2025_26)

    assert old_year_tax[2] > 0
    assert new_year_tax[2] == 0


def test_single_offer_uses_year_specific_standard_deduction():
    assumptions = load_calculator_assumptions("FY 2025-26")

    offer = calculate_single_offer(
        {
            "company_name": "Test Company",
            "fixed_pay": 1000000,
            "variable_pay": 0,
            "joining_bonus": 0,
            "employer_pf": 0,
        },
        assumptions=assumptions,
    )

    assert offer["std_deduction"] == 75000
    assert offer["taxable_income"] == 925000
    assert offer["company_name"] == "Test Company"


def test_compare_offers_uses_selected_financial_year():
    offer_input = [
        {
            "company_name": "Test Company",
            "fixed_pay": 1000000,
            "variable_pay": 0,
            "joining_bonus": 0,
            "employer_pf": 0,
        }
    ]

    fy_2024_25_result = compare_offers(
        offer_input,
        financial_year="FY 2024-25",
    )

    fy_2025_26_result = compare_offers(
        offer_input,
        financial_year="FY 2025-26",
    )

    old_offer = fy_2024_25_result["offers"][0]
    new_offer = fy_2025_26_result["offers"][0]

    assert fy_2024_25_result["success"] is True
    assert fy_2025_26_result["success"] is True

    assert fy_2024_25_result["assumptions"]["financial_year"] == "FY 2024-25"
    assert fy_2025_26_result["assumptions"]["financial_year"] == "FY 2025-26"

    assert old_offer["total_tax_annual"] == 44200
    assert new_offer["total_tax_annual"] == 0

    assert old_offer["monthly_in_hand"] < new_offer["monthly_in_hand"]


def test_unsupported_financial_year_raises_value_error():
    with pytest.raises(ValueError, match="Unsupported financial year"):
        load_calculator_assumptions("FY 2026-27")


def test_compare_offers_rejects_mismatched_assumptions():
    assumptions = load_calculator_assumptions("FY 2024-25")

    with pytest.raises(
        ValueError,
        match="does not match the supplied assumptions",
    ):
        compare_offers(
            [
                {
                    "company_name": "Test Company",
                    "fixed_pay": 1000000,
                }
            ],
            assumptions=assumptions,
            financial_year="FY 2025-26",
        )
