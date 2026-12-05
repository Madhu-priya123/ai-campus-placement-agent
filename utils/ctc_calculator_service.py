
"""
CTC to In-Hand Salary and Offer Comparison Calculator Service (#428).

Supports year-specific New Tax Regime assumptions for FY 2024-25 and
FY 2025-26, loaded from data/salary_calculator_assumptions.json.
"""

import os
import json
import logging
from copy import deepcopy
from typing import Dict, List, Any, Optional, Tuple, Union

import config

logger = logging.getLogger(__name__)

ASSUMPTIONS_FILE_PATH = os.path.join(
    config.BASE_DIR,
    "data",
    "salary_calculator_assumptions.json"
)

DEFAULT_FINANCIAL_YEAR = "FY 2025-26"

SHARED_DEFAULTS: Dict[str, Any] = {
    "tax_regime": "New Tax Regime (Section 115BAC)",
    "basic_pay_percentage_of_fixed": 50.0,
    "employee_pf_rate": 12.0,
    "employer_pf_rate": 12.0,
    "professional_tax_annual": 2400,
    "professional_tax_monthly": 200,
    "health_and_education_cess_rate": 4.0,
    "disclaimer": (
        "These calculations are estimates provided for placement comparison "
        "purposes only and do not constitute certified tax, legal, or financial "
        "advice. Actual payroll deductions may vary based on employer salary "
        "structures, state professional tax rules, applicable tax provisions, "
        "and individual tax declarations."
    )
}

FINANCIAL_YEAR_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "FY 2024-25": {
        "financial_year": "FY 2024-25",
        "standard_deduction": 75000,
        "tax_rebate_limit_87a": 700000,
        "tax_slabs": [
            {"from": 0, "to": 300000, "rate": 0.0, "label": "Up to ₹3,00,000"},
            {"from": 300000, "to": 700000, "rate": 5.0, "label": "₹3,00,001 - ₹7,00,000"},
            {"from": 700000, "to": 1000000, "rate": 10.0, "label": "₹7,00,001 - ₹10,00,000"},
            {"from": 1000000, "to": 1200000, "rate": 15.0, "label": "₹10,00,001 - ₹12,00,000"},
            {"from": 1200000, "to": 1500000, "rate": 20.0, "label": "₹12,00,001 - ₹15,00,000"},
            {"from": 1500000, "to": None, "rate": 30.0, "label": "Above ₹15,00,000"}
        ],
        "explanatory_notes": [
            "Financial year: FY 2024-25 (assessment year 2025-26).",
            "The New Tax Regime under Section 115BAC is used for this estimate.",
            "Standard deduction of ₹75,000 is applied to salaried income.",
            "The Section 87A rebate threshold is ₹7,00,000 of taxable income under the new regime.",
            "Health and Education Cess of 4% is applied to calculated income tax.",
            "Basic salary is assumed at 50% of annual fixed pay.",
            "Employee PF is estimated at 12% of basic salary.",
            "Professional tax is assumed at ₹200 per month; actual state rules may differ."
        ]
    },
    "FY 2025-26": {
        "financial_year": "FY 2025-26",
        "standard_deduction": 75000,
        "tax_rebate_limit_87a": 1200000,
        "tax_slabs": [
            {"from": 0, "to": 400000, "rate": 0.0, "label": "Up to ₹4,00,000"},
            {"from": 400000, "to": 800000, "rate": 5.0, "label": "₹4,00,001 - ₹8,00,000"},
            {"from": 800000, "to": 1200000, "rate": 10.0, "label": "₹8,00,001 - ₹12,00,000"},
            {"from": 1200000, "to": 1600000, "rate": 15.0, "label": "₹12,00,001 - ₹16,00,000"},
            {"from": 1600000, "to": 2000000, "rate": 20.0, "label": "₹16,00,001 - ₹20,00,000"},
            {"from": 2000000, "to": 2400000, "rate": 25.0, "label": "₹20,00,001 - ₹24,00,000"},
            {"from": 2400000, "to": None, "rate": 30.0, "label": "Above ₹24,00,000"}
        ],
        "explanatory_notes": [
            "Financial year: FY 2025-26 (assessment year 2026-27).",
            "The New Tax Regime under Section 115BAC is used for this estimate.",
            "Standard deduction of ₹75,000 is applied to salaried income.",
            "The Section 87A rebate threshold is ₹12,00,000 of taxable income under the new regime, subject to applicable rebate provisions.",
            "Health and Education Cess of 4% is applied to calculated income tax.",
            "Basic salary is assumed at 50% of annual fixed pay.",
            "Employee PF is estimated at 12% of basic salary.",
            "Professional tax is assumed at ₹200 per month; actual state rules may differ.",
            "Marginal relief is not separately modelled in this calculator estimate."
        ]
    }
}

SUPPORTED_FINANCIAL_YEARS = list(FINANCIAL_YEAR_DEFAULTS.keys())


def _build_default_assumptions(financial_year: str) -> Dict[str, Any]:
    """Builds a flat assumptions dictionary for the requested year."""
    if financial_year not in FINANCIAL_YEAR_DEFAULTS:
        raise ValueError(
            f"Unsupported financial year '{financial_year}'. "
            f"Supported years: {', '.join(SUPPORTED_FINANCIAL_YEARS)}."
        )

    assumptions = deepcopy(SHARED_DEFAULTS)
    assumptions.update(deepcopy(FINANCIAL_YEAR_DEFAULTS[financial_year]))
    assumptions["supported_financial_years"] = SUPPORTED_FINANCIAL_YEARS.copy()
    return assumptions


DEFAULT_ASSUMPTIONS = _build_default_assumptions(DEFAULT_FINANCIAL_YEAR)


def load_calculator_assumptions(
    financial_year: Optional[str] = None
) -> Dict[str, Any]:
    """
    Loads assumptions for a specific financial year.

    Defaults to FY 2025-26. Returns a flat dictionary to preserve
    compatibility with existing calculator functions.
    """
    try:
        with open(ASSUMPTIONS_FILE_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError("Assumptions configuration must be a JSON object.")

        default_year = data.get(
            "default_financial_year",
            DEFAULT_FINANCIAL_YEAR
        )

        selected_year = financial_year or default_year

        if selected_year not in SUPPORTED_FINANCIAL_YEARS:
            raise ValueError(
                f"Unsupported financial year '{selected_year}'. "
                f"Supported years: {', '.join(SUPPORTED_FINANCIAL_YEARS)}."
            )

        financial_years = data.get("financial_years")
        if not isinstance(financial_years, dict):
            raise ValueError("Financial-year assumptions are missing.")

        year_assumptions = financial_years.get(selected_year)
        if not isinstance(year_assumptions, dict):
            raise ValueError(
                f"Assumptions for {selected_year} are missing."
            )

        shared_assumptions = data.get("shared_assumptions", {})
        if not isinstance(shared_assumptions, dict):
            raise ValueError("Shared assumptions must be a JSON object.")

        assumptions = deepcopy(SHARED_DEFAULTS)
        assumptions.update(shared_assumptions)
        assumptions.update(deepcopy(year_assumptions))
        assumptions["financial_year"] = selected_year
        assumptions["supported_financial_years"] = SUPPORTED_FINANCIAL_YEARS.copy()

        if not isinstance(assumptions.get("tax_slabs"), list):
            raise ValueError("Tax slab configuration is invalid.")

        return assumptions

    except ValueError:
        raise
    except FileNotFoundError:
        logger.warning(
            "Assumptions file not found at %s. Using built-in defaults.",
            ASSUMPTIONS_FILE_PATH
        )
    except Exception as exc:
        logger.warning(
            "Failed to read assumptions file from %s: %s",
            ASSUMPTIONS_FILE_PATH,
            exc
        )

    selected_year = financial_year or DEFAULT_FINANCIAL_YEAR
    return _build_default_assumptions(selected_year)


def format_inr_currency(amount: Union[int, float]) -> str:
    """Formats a numeric amount using Indian currency grouping."""
    try:
        val = round(float(amount))
    except (ValueError, TypeError):
        return "₹0"

    is_negative = val < 0
    val_str = str(abs(val))

    if len(val_str) <= 3:
        formatted = val_str
    else:
        last_three = val_str[-3:]
        remaining = val_str[:-3]
        groups = []

        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]

        if remaining:
            groups.insert(0, remaining)

        formatted = ",".join(groups) + "," + last_three

    return f"-₹{formatted}" if is_negative else f"₹{formatted}"


def parse_and_validate_component(
    val: Any,
    field_name: str,
    default: float = 0.0,
    required: bool = False
) -> float:
    """Parses and validates a salary component."""
    if val is None or val == "":
        if required:
            raise ValueError(f"{field_name} is required and cannot be empty.")
        return default

    if isinstance(val, str):
        cleaned = (
            val.replace("₹", "")
            .replace(",", "")
            .replace("$", "")
            .replace(" ", "")
            .strip()
        )

        if not cleaned:
            if required:
                raise ValueError(f"{field_name} is required and cannot be empty.")
            return default

        try:
            num = float(cleaned)
        except ValueError:
            raise ValueError(
                f"Invalid numeric input for '{field_name}': '{val}'. "
                "Please enter a valid number."
            )

    elif isinstance(val, (int, float)):
        num = float(val)
    else:
        raise ValueError(
            f"Invalid type for '{field_name}'. Expected number or string."
        )

    if num != num or num in (float("inf"), float("-inf")):
        raise ValueError(f"Invalid numeric input for '{field_name}'.")

    if num < 0:
        raise ValueError(
            f"'{field_name}' cannot be negative (received {val}). "
            "Please enter a non-negative amount."
        )

    if num > 1_000_000_000:
        raise ValueError(
            f"'{field_name}' exceeds the maximum supported ceiling of ₹100 Crore."
        )

    return num


def calculate_tax_for_income(
    taxable_income: float,
    assumptions: Optional[Dict[str, Any]] = None
) -> Tuple[float, float, float, bool]:
    """
    Calculates income tax using the supplied financial-year assumptions.

    Returns:
        (slab_tax, cess, total_tax, rebate_applied)
    """
    if taxable_income <= 0:
        return 0.0, 0.0, 0.0, True

    asm = assumptions or load_calculator_assumptions()
    rebate_limit = float(asm.get("tax_rebate_limit_87a", 700000))
    cess_rate = float(asm.get("health_and_education_cess_rate", 4.0))
    slabs = asm.get("tax_slabs", DEFAULT_ASSUMPTIONS["tax_slabs"])

    if taxable_income <= rebate_limit:
        return 0.0, 0.0, 0.0, True

    slab_tax = 0.0

    for slab in slabs:
        slab_from = float(slab.get("from", 0))
        slab_to = slab.get("to")
        slab_rate = float(slab.get("rate", 0))

        if taxable_income > slab_from:
            if slab_to is not None:
                taxable_in_slab = min(
                    taxable_income,
                    float(slab_to)
                ) - slab_from
            else:
                taxable_in_slab = taxable_income - slab_from

            if taxable_in_slab > 0 and slab_rate > 0:
                slab_tax += taxable_in_slab * (slab_rate / 100.0)

    cess = slab_tax * (cess_rate / 100.0)
    total_tax = slab_tax + cess

    return (
        round(slab_tax, 2),
        round(cess, 2),
        round(total_tax, 2),
        False
    )


def calculate_single_offer(
    offer_input: Dict[str, Any],
    assumptions: Optional[Dict[str, Any]] = None,
    offer_index: int = 1
) -> Dict[str, Any]:
    """Calculates salary deductions and in-hand pay for one offer."""
    if not isinstance(offer_input, dict):
        raise ValueError("Offer input must be a dictionary.")

    asm = assumptions or load_calculator_assumptions()

    company_name = str(
        offer_input.get("company_name") or f"Offer {offer_index}"
    ).strip()

    if not company_name:
        company_name = f"Offer {offer_index}"

    fixed_pay = parse_and_validate_component(
        offer_input.get("fixed_pay"),
        "Fixed Pay",
        required=True
    )
    variable_pay = parse_and_validate_component(
        offer_input.get("variable_pay"),
        "Variable Pay"
    )
    joining_bonus = parse_and_validate_component(
        offer_input.get("joining_bonus"),
        "Joining Bonus"
    )
    employer_pf = parse_and_validate_component(
        offer_input.get("employer_pf"),
        "Employer PF"
    )

    basic_pct = float(asm.get("basic_pay_percentage_of_fixed", 50.0))
    employee_pf_rate = float(asm.get("employee_pf_rate", 12.0))
    prof_tax_annual = float(asm.get("professional_tax_annual", 2400.0))
    prof_tax_monthly = round(prof_tax_annual / 12.0, 2)
    std_deduction = float(asm.get("standard_deduction", 75000.0))

    basic_pay_annual = round(fixed_pay * (basic_pct / 100.0), 2)
    basic_pay_monthly = round(basic_pay_annual / 12.0, 2)

    employee_pf_annual = round(
        basic_pay_annual * (employee_pf_rate / 100.0),
        2
    )
    employee_pf_monthly = round(employee_pf_annual / 12.0, 2)

    taxable_income = max(
        0.0,
        round(fixed_pay - std_deduction, 2)
    )

    slab_tax, cess, total_tax_annual, rebate_applied = (
        calculate_tax_for_income(taxable_income, asm)
    )
    tax_monthly = round(total_tax_annual / 12.0, 2)

    monthly_fixed_gross = round(fixed_pay / 12.0, 2)
    total_monthly_deductions = round(
        employee_pf_monthly + prof_tax_monthly + tax_monthly,
        2
    )
    monthly_in_hand = max(
        0.0,
        round(monthly_fixed_gross - total_monthly_deductions, 2)
    )
    annual_in_hand = round(monthly_in_hand * 12.0, 2)

    total_ctc = round(
        fixed_pay + variable_pay + joining_bonus + employer_pf,
        2
    )
    first_year_gross_cash = round(
        fixed_pay + variable_pay + joining_bonus,
        2
    )

    return {
        "offer_id": offer_input.get("offer_id") or f"offer_{offer_index}",
        "offer_index": offer_index,
        "company_name": company_name,
        "fixed_pay": fixed_pay,
        "variable_pay": variable_pay,
        "joining_bonus": joining_bonus,
        "employer_pf": employer_pf,
        "total_ctc": total_ctc,
        "first_year_gross_cash": first_year_gross_cash,
        "guaranteed_annual_pay": fixed_pay,
        "guaranteed_monthly_pay": monthly_in_hand,
        "monthly_fixed_gross": monthly_fixed_gross,
        "basic_pay_monthly": basic_pay_monthly,
        "employee_pf_monthly": employee_pf_monthly,
        "prof_tax_monthly": prof_tax_monthly,
        "tax_monthly": tax_monthly,
        "total_monthly_deductions": total_monthly_deductions,
        "monthly_in_hand": monthly_in_hand,
        "annual_in_hand": annual_in_hand,
        "basic_pay_annual": basic_pay_annual,
        "employee_pf_annual": employee_pf_annual,
        "prof_tax_annual": prof_tax_annual,
        "std_deduction": std_deduction,
        "taxable_income": taxable_income,
        "slab_tax": slab_tax,
        "cess": cess,
        "total_tax_annual": total_tax_annual,
        "rebate_applied": rebate_applied,
        "formatted": {
            "fixed_pay": format_inr_currency(fixed_pay),
            "variable_pay": format_inr_currency(variable_pay),
            "joining_bonus": format_inr_currency(joining_bonus),
            "employer_pf": format_inr_currency(employer_pf),
            "total_ctc": format_inr_currency(total_ctc),
            "monthly_fixed_gross": format_inr_currency(monthly_fixed_gross),
            "basic_pay_monthly": format_inr_currency(basic_pay_monthly),
            "employee_pf_monthly": format_inr_currency(employee_pf_monthly),
            "prof_tax_monthly": format_inr_currency(prof_tax_monthly),
            "tax_monthly": format_inr_currency(tax_monthly),
            "total_monthly_deductions": format_inr_currency(total_monthly_deductions),
            "monthly_in_hand": format_inr_currency(monthly_in_hand),
            "annual_in_hand": format_inr_currency(annual_in_hand),
            "taxable_income": format_inr_currency(taxable_income),
            "total_tax_annual": format_inr_currency(total_tax_annual)
        }
    }


def compare_offers(
    offers_input: List[Dict[str, Any]],
    assumptions: Optional[Dict[str, Any]] = None,
    financial_year: Optional[str] = None
) -> Dict[str, Any]:
    """
    Compares up to three job offers using the selected financial year's
    assumptions. Existing callers remain compatible.
    """
    if not isinstance(offers_input, list):
        raise ValueError(
            "Offers input must be a list of offer dictionaries."
        )

    if not offers_input:
        raise ValueError(
            "At least one offer must be provided for calculation."
        )

    valid_inputs = [
        offer for offer in offers_input[:3]
        if isinstance(offer, dict)
    ]

    if not valid_inputs:
        raise ValueError(
            "Please provide at least one valid offer with fixed pay."
        )

    if assumptions is not None and financial_year is not None:
        asm = deepcopy(assumptions)
        if asm.get("financial_year") != financial_year:
            raise ValueError(
                "The selected financial year does not match the supplied assumptions."
            )
    elif assumptions is not None:
        asm = assumptions
    else:
        asm = load_calculator_assumptions(financial_year)

    calculated_offers = []

    for idx, offer in enumerate(valid_inputs, start=1):
        result = calculate_single_offer(
            offer,
            assumptions=asm,
            offer_index=idx
        )
        calculated_offers.append(result)

    if not calculated_offers:
        raise ValueError("No valid offers could be calculated.")

    highest_in_hand = max(
        calculated_offers,
        key=lambda offer: offer["monthly_in_hand"]
    )
    highest_guaranteed = max(
        calculated_offers,
        key=lambda offer: offer["fixed_pay"]
    )
    highest_ctc = max(
        calculated_offers,
        key=lambda offer: offer["total_ctc"]
    )

    for offer in calculated_offers:
        offer["is_highest_in_hand"] = (
            offer["monthly_in_hand"] == highest_in_hand["monthly_in_hand"]
            and offer["monthly_in_hand"] > 0
        )
        offer["is_highest_guaranteed"] = (
            offer["fixed_pay"] == highest_guaranteed["fixed_pay"]
            and offer["fixed_pay"] > 0
        )
        offer["is_highest_ctc"] = (
            offer["total_ctc"] == highest_ctc["total_ctc"]
            and offer["total_ctc"] > 0
        )

    highlights = {
        "highest_in_hand_company": highest_in_hand["company_name"],
        "highest_in_hand_monthly": highest_in_hand["monthly_in_hand"],
        "highest_in_hand_formatted": format_inr_currency(
            highest_in_hand["monthly_in_hand"]
        ),
        "highest_guaranteed_company": highest_guaranteed["company_name"],
        "highest_guaranteed_fixed": highest_guaranteed["fixed_pay"],
        "highest_guaranteed_formatted": format_inr_currency(
            highest_guaranteed["fixed_pay"]
        ),
        "highest_ctc_company": highest_ctc["company_name"],
        "highest_ctc_amount": highest_ctc["total_ctc"],
        "highest_ctc_formatted": format_inr_currency(
            highest_ctc["total_ctc"]
        )
    }

    return {
        "success": True,
        "offers_count": len(calculated_offers),
        "offers": calculated_offers,
        "highlights": highlights,
        "assumptions": asm,
        "disclaimer": asm.get(
            "disclaimer",
            DEFAULT_ASSUMPTIONS["disclaimer"]
        )
    }
