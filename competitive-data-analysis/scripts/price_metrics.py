#!/usr/bin/env python3
"""Normalize reviewed coupon prices and bundle discounts.

Input JSON shape:
{
  "comparison_unit": "片",
  "currency": "CNY",
  "products": [
    {
      "name": "示例品牌",
      "is_own": true,
      "base_coupon_price": 25.8,
      "base_units": 55,
      "base_container_count": 1,
      "bundles": [
        {"label": "2瓶装", "container_count": 2, "units": 110,
         "coupon_price": 42.8}
      ]
    }
  ]
}

Use '-' for stdin/stdout. The script assumes every product uses the same
comparison unit and only calculates from values already confirmed by a human.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any, TextIO


SIX_PLACES = Decimal("0.000001")


class InputError(ValueError):
    """Raised when the reviewed price input is incomplete or inconsistent."""


def decimal_value(value: Any, field: str) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise InputError(f"{field} must be numeric") from exc
    if not result.is_finite() or result <= 0:
        raise InputError(f"{field} must be greater than zero")
    return result


def integer_value(value: Any, field: str) -> int:
    if isinstance(value, bool):
        raise InputError(f"{field} must be a positive integer")
    try:
        result = int(value)
    except (TypeError, ValueError) as exc:
        raise InputError(f"{field} must be a positive integer") from exc
    if result <= 0 or Decimal(str(value)) != Decimal(result):
        raise InputError(f"{field} must be a positive integer")
    return result


def rounded(value: Decimal) -> float:
    return float(value.quantize(SIX_PLACES, rounding=ROUND_HALF_UP))


def open_input(path: str) -> TextIO:
    if path == "-":
        return sys.stdin
    return Path(path).open("r", encoding="utf-8")


def write_output(path: str, payload: dict[str, Any]) -> None:
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if path == "-":
        sys.stdout.write(text)
        return
    Path(path).write_text(text, encoding="utf-8")


def compute_product(product: dict[str, Any], index: int) -> dict[str, Any]:
    prefix = f"products[{index}]"
    name = str(product.get("name", "")).strip()
    if not name:
        raise InputError(f"{prefix}.name is required")

    base_price = decimal_value(product.get("base_coupon_price"), f"{prefix}.base_coupon_price")
    base_units = integer_value(product.get("base_units"), f"{prefix}.base_units")
    base_count = integer_value(product.get("base_container_count", 1), f"{prefix}.base_container_count")
    base_unit_price = base_price / Decimal(base_units)
    base_per_container = base_price / Decimal(base_count)

    bundles_out: list[dict[str, Any]] = []
    bundles = product.get("bundles", [])
    if not isinstance(bundles, list):
        raise InputError(f"{prefix}.bundles must be a list")

    for bundle_index, bundle in enumerate(bundles):
        if not isinstance(bundle, dict):
            raise InputError(f"{prefix}.bundles[{bundle_index}] must be an object")
        bprefix = f"{prefix}.bundles[{bundle_index}]"
        price = decimal_value(bundle.get("coupon_price"), f"{bprefix}.coupon_price")
        units = integer_value(bundle.get("units"), f"{bprefix}.units")
        count = integer_value(bundle.get("container_count"), f"{bprefix}.container_count")
        per_container = price / Decimal(count)
        discount = Decimal(1) - (per_container / base_per_container)
        bundles_out.append(
            {
                "label": str(bundle.get("label", f"{count}件装")),
                "container_count": count,
                "units": units,
                "coupon_price": rounded(price),
                "unit_price": rounded(price / Decimal(units)),
                "price_per_container": rounded(per_container),
                "discount_vs_base_container": rounded(discount),
            }
        )

    bundles_out.sort(key=lambda row: row["container_count"])
    return {
        "name": name,
        "is_own": bool(product.get("is_own", False)),
        "base_coupon_price": rounded(base_price),
        "base_units": base_units,
        "base_container_count": base_count,
        "base_unit_price": rounded(base_unit_price),
        "base_price_per_container": rounded(base_per_container),
        "bundles": bundles_out,
    }


def calculate(payload: dict[str, Any]) -> dict[str, Any]:
    comparison_unit = str(payload.get("comparison_unit", "")).strip()
    if not comparison_unit:
        raise InputError("comparison_unit is required")
    currency = str(payload.get("currency", "CNY")).strip() or "CNY"
    products = payload.get("products")
    if not isinstance(products, list) or not products:
        raise InputError("products must be a non-empty list")

    computed = []
    for index, product in enumerate(products):
        if not isinstance(product, dict):
            raise InputError(f"products[{index}] must be an object")
        computed.append(compute_product(product, index))

    competitor_prices = [
        Decimal(str(row["base_unit_price"])) for row in computed if not row["is_own"]
    ]
    competitor_median = (
        Decimal(str(statistics.median(competitor_prices))) if competitor_prices else None
    )

    own_comparisons = []
    for row in computed:
        if not row["is_own"]:
            continue
        own_price = Decimal(str(row["base_unit_price"]))
        savings = None
        if competitor_median is not None:
            savings = Decimal(1) - own_price / competitor_median
        own_comparisons.append(
            {
                "name": row["name"],
                "relative_savings_vs_competitor_median": (
                    rounded(savings) if savings is not None else None
                ),
            }
        )

    return {
        "comparison_unit": comparison_unit,
        "currency": currency,
        "competitor_base_unit_median": (
            rounded(competitor_median) if competitor_median is not None else None
        ),
        "own_comparisons": own_comparisons,
        "products": computed,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Calculate reviewed coupon unit prices and bundle discounts."
    )
    parser.add_argument("--input", required=True, help="UTF-8 JSON path or '-' for stdin")
    parser.add_argument("--output", default="-", help="UTF-8 JSON path or '-' for stdout")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        with open_input(args.input) as handle:
            payload = json.load(handle)
        if not isinstance(payload, dict):
            raise InputError("top-level JSON value must be an object")
        write_output(args.output, calculate(payload))
    except (InputError, json.JSONDecodeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
