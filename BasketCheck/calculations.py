from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

def decimal_value(value, field="значение"):
    try:
        d = Decimal(str(value).replace(",", "."))
    except (InvalidOperation, ValueError):
        raise ValueError(f"Поле «{field}» должно содержать число.")
    if not d.is_finite() or d <= 0:
        raise ValueError(f"Поле «{field}» должно быть больше нуля.")
    return d

def money(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def basket_total(items, prices):
    """items: iterable of (product_id, quantity); prices: product_id -> unit price or None."""
    total = Decimal("0")
    missing = []
    known = Decimal("0")
    for product_id, quantity in items:
        price = prices.get(product_id)
        if price is None:
            missing.append(product_id)
        else:
            known += Decimal(str(quantity)) * Decimal(str(price))
    total = money(known)
    return {"complete": not missing, "total": total if not missing else None,
            "known_total": total, "missing": missing}

def percentage_change(old, new):
    old, new = Decimal(str(old)), Decimal(str(new))
    if old <= 0:
        return None
    return ((new-old)/old*Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
