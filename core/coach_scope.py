"""Resolve model-selected intent into deterministic, journal-safe data scopes."""
from datetime import date, timedelta
from zoneinfo import ZoneInfo

PERIODS = ("today", "yesterday", "this_week", "last_week", "this_month", "last_month", "last_7_days", "last_30_days", "custom", "recent", "trade", "previous", "selected")
STATUSES = ("all", "closed", "WIN", "LOSS", "BE", "OPEN")


def resolve_scope(arguments, configuration, now, previous=None):
    period = arguments.get("period")
    if period not in PERIODS:
        raise ValueError("Choose a supported period.")
    zone = configuration.get("timezone", "UTC")
    today = now.astimezone(ZoneInfo(zone)).date()
    if period == "previous":
        if not previous:
            raise ValueError("No earlier analysis scope exists. Ask which period the trader means.")
        return resolve_scope({**previous, **{k: v for k, v in arguments.items() if k != "period"}}, configuration, now)
    if period == "selected":
        selected = {**configuration, "period": {"day": "today", "week": "last_7_days", "month": "last_30_days"}.get(configuration.get("period"), "custom")}
        if configuration.get("trade_id"):
            selected["period"] = "trade"
        return resolve_scope(selected, configuration, now)
    status = arguments.get("trade_status", "all")
    if status not in STATUSES:
        raise ValueError("Choose a valid trade status.")
    instrument = arguments.get("instrument", "")
    if not isinstance(instrument, str) or len(instrument) > 50:
        raise ValueError("Instrument must be a symbol of at most 50 characters.")
    scope = {"timezone": zone, "trade_status": status, "instrument": instrument}
    if period == "trade":
        trade_id = arguments.get("trade_id", configuration.get("trade_id"))
        if type(trade_id) is not int or trade_id < 1:
            raise ValueError("Choose a specific trade or ask which trade the trader means.")
        return {**scope, "period": "trade", "trade_id": trade_id, "label": f"Trade #{trade_id}"}
    if period == "recent":
        count = arguments.get("recent_count", 10)
        if type(count) is not int or not 1 <= count <= 30:
            raise ValueError("Choose between 1 and 30 recent trades.")
        return {**scope, "period": "recent", "recent_count": count, "label": f"Latest {count} trades"}
    start = end = today
    if period == "yesterday":
        start = end = today - timedelta(days=1)
    elif period in ("this_week", "last_week"):
        start = today - timedelta(days=today.weekday())
        if period == "last_week":
            end = start - timedelta(days=1)
            start -= timedelta(days=7)
    elif period in ("this_month", "last_month"):
        start = today.replace(day=1)
        if period == "last_month":
            end = start - timedelta(days=1)
            start = end.replace(day=1)
    elif period in ("last_7_days", "last_30_days"):
        start = today - timedelta(days=6 if period == "last_7_days" else 29)
    elif period == "custom":
        try:
            start = date.fromisoformat(str(arguments.get("start_date", "")))
            end = date.fromisoformat(str(arguments.get("end_date", "")))
        except ValueError:
            raise ValueError("Custom periods need valid ISO start_date and end_date.") from None
        if start > end or (end - start).days > 366:
            raise ValueError("Choose an ordered date range of one year or less.")
    return {**scope, "period": "custom", "start_date": start.isoformat(), "end_date": end.isoformat(), "label": f"{start.isoformat()} – {end.isoformat()}"}


def scope_label(scope):
    status = {"all": "All trades", "closed": "Closed trades", "WIN": "Winning trades only", "LOSS": "Losing trades only", "BE": "Break-even trades only", "OPEN": "Open trades only"}[scope["trade_status"]]
    return " · ".join(filter(None, [scope["label"], status, scope.get("instrument"), scope["timezone"]]))
