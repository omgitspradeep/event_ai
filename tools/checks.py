import math
from datetime import timedelta, datetime, timezone
from tools.feed import instant


def price_number(value):
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (ValueError, TypeError):
        return None
    return number if math.isfinite(number) and number >= 0 else None


def feasible(request, events):
    result = []
    travel = timedelta(minutes=request.travel_minutes or 0)
    now = datetime.now(timezone.utc)
    for event in events:
        price = price_number(event["price_from"])
        if price is None and not request.include_unknown_prices:
            continue
        if price is not None and price > request.budget.max:
            continue
        start = instant(event["start"])
        end = instant(event["end"])
        estimated = end is None or end <= start
        if estimated:
            end = start + timedelta(minutes=request.duration_minutes)
        if start - travel <= now:
            continue
        if request.availability and not any(
            w.start <= start - travel and end + travel <= w.end
            for w in request.availability
        ):
            continue
        result.append(dict(
            event, price_from=price, end=end.isoformat(),
            end_estimated=estimated,
            budget_status=("price_unknown" if price is None
                           else "starts_within_budget"),
            availability_checked=bool(request.availability),
            travel_minutes_each_way=request.travel_minutes))
    return result
