"""Offline monitoring of current page audits. No network or edits."""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
import re
from urllib.parse import urljoin, urldefrag, urlsplit


def day(value):
    if len(value) == 10:
        return date.fromisoformat(value)
    return datetime.fromisoformat(value.replace("Z", "+00:00")).date()


def link_state(url, checks, today, max_age):
    seen = set()
    while url not in seen:
        seen.add(url)
        check = checks.get(url)
        if not check or not check.get("checked_at"):
            return "unchecked", url
        age = (today - day(check["checked_at"])).days
        if age < 0 or age > max_age:
            return "recheck", url
        status = check["status"]
        if status in (404, 410):
            return "missing", url
        if status in (401, 403):
            return "restricted", url
        if status in (301, 302, 303, 307, 308) and check.get("location"):
            url = urldefrag(urljoin(url, check["location"]))[0]
            continue
        if 200 <= status < 300:
            return ("redirected" if len(seen) > 1 else "ok"), url
        return "unconfirmed", url
    return "loop", url


def monitor(pages, as_of, checks=None, single=(), deadlines=(), horizon=14,
            max_age=30, clock=()):
    """Compare only active claims in explicitly single-valued relations."""
    today = day(as_of)
    if horizon < 0 or max_age < 0:
        raise ValueError("invalid review interval")
    seen, groups, schedule, alerts = set(), defaultdict(list), [], []
    links = Counter()
    for page in pages:
        report = page["report"]
        src = report["source"]
        key = (src["scope"], src["id"])
        if key in seen:
            raise ValueError("supply only one current audit per source")
        seen.add(key)
        ref = dict(scope=key[0], document=key[1], url=src["url"], sha256=report["sha256"])
        last = day(page.get("verified_at", src["captured_at"]))
        interval = page.get("interval_days", 30)
        if interval < 1 or not day(src["captured_at"]) <= last <= today:
            raise ValueError("invalid capture or verification date")
        due = last + timedelta(days=interval)
        if page.get("updated_at") and day(page["updated_at"]) > last:
            alerts.append(dict(ref, reason="source_updated"))
            due = min(due, today)
        if due <= today:
            alerts.append(dict(ref, reason="recrawl_due", due=due.isoformat()))
        targets = {urldefrag(urljoin(src["url"], x))[0] for x in page.get("links", []) if x}
        for target in sorted(targets):
            if urlsplit(target).scheme not in ("http", "https"):
                continue
            state, final = link_state(target, checks or {}, today, max_age)
            links[state] += 1
            if state != "ok":
                alerts.append(dict(ref, reason="link_" + state, target=target, final=final))
        if not page.get("archive"):
            for item in report["items"]:
                if item["kind"] != "claim":
                    continue
                context = page.get("validity", {}).get(item["id"], {})
                start = day(context["from"]) if context.get("from") else date.min
                end = day(context["through"]) if context.get("through") else date.max
                if end < start:
                    raise ValueError("invalid validity period")
                if not start <= today <= end:
                    continue
                rel, value = item["relation"], item["object"].strip()
                evidence = dict(ref, claim=item["id"], value=value)
                if rel in deadlines:
                    try:
                        limit = date.fromisoformat(value)
                        if limit.isoformat() != value:
                            raise ValueError
                    except ValueError:
                        alerts.append(dict(evidence, reason="deadline_unclear"))
                    else:
                        remaining = (limit - today).days
                        if remaining <= horizon:
                            reason = "deadline_passed" if remaining < 0 else "deadline_near"
                            alerts.append(dict(evidence, reason=reason, days=remaining))
                        if remaining >= 0:
                            due = min(due, max(today, limit - timedelta(days=horizon)))
                if rel in single:
                    group = (key[0], report["schema"], item["subject"], rel, item["conditions"])
                    normal = value
                    if rel in clock:
                        match = re.fullmatch(r"([01]?\d|2[0-3])(?:\s*h\s*([0-5]\d)?|:([0-5]\d))", value)
                        if match:
                            h, m, minute = match.groups()
                            normal = f"{int(h):02}:{m or minute or '00'}"
                    groups[group].append((normal, evidence))
        schedule.append(dict(ref, verified_at=last.isoformat(), next_check=due.isoformat()))
    for (scope, schema, subject, relation, conditions), rows in groups.items():
        if len({v for v, _ in rows}) > 1:
            alerts.append(dict(scope=scope, schema=schema, subject=subject, relation=relation,
                               conditions=conditions, reason="possible_conflict",
                               sources=[r for _, r in rows]))
    affected = defaultdict(list)
    for alert in alerts:
        if alert["reason"].startswith("link_"):
            affected[alert["scope"], alert["reason"], alert["final"]].append(alert)
    targets = [dict(scope=scope, reason=reason, target=target,
                    references=len(rows), documents=sorted({row["document"] for row in rows}))
               for (scope, reason, target), rows in affected.items()]
    targets.sort(key=lambda t: (-len(t["documents"]), t["target"]))
    return dict(as_of=as_of, alerts=alerts, schedule=schedule, links=dict(links), targets=targets,
                counts=dict(Counter(a["reason"] for a in alerts)), publishable=False)
