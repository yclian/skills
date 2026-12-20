#!/usr/bin/env python3
"""
Calendar TBD Venue Recommender
Generic core engine for scanning Google Calendar events with placeholder locations,
reconciling overlapping duplicate/shadow events and confirmed venue bookings
(deterministic guest/time matching + optional Decision API),
resolving travel/transit context, matching against a curated taste graph with
daytime/evening compatibility gating, and patching confirmed venues back to Google Calendar.
"""

import os
import sys
import json
import re
import argparse
import datetime
import urllib.request
from typing import List, Dict, Any, Optional, Tuple, Set

DEFAULT_DECISION_THRESHOLD = 0.70

IGNORE_PATTERNS = re.compile(
    r"(daily\s+book\s+reading|wine\s+review|podcast|article|tweet|sleep|housekeeping|laundry|"
    r"daycare|packwalk|boarding|shop\s+for|delivery|tab\s+clean-up|investor\s+time|cto\s+time|"
    r"machine\s+reboot|review\s+\d{4}\s+board|social\s+black-out|fuze|blaze|"
    r"pure\s+(?:fitness|yoga)|health\s+assessment|airport\s+transit|flight\s+to)",
    re.IGNORECASE,
)

TBD_PATTERN = re.compile(r"\b(TBD|TBC|\?\?\?|Location TBD|Venue TBD)\b", re.IGNORECASE)

VIRTUAL_LOCATION_PATTERN = re.compile(
    r"(zoom\.us|meet\.google\.com|teams\.microsoft\.com|webex\.com|whereby\.com|chime\.aws|"
    r"^https?://|^(?:online|virtual|zoom|google\s+meet|ms\s+teams|teams|phone|call)$)",
    re.IGNORECASE,
)

NON_PERSON_TOKENS: Set[str] = {
    "the", "and", "for", "with", "from", "this", "that", "into", "over", "last", "time", "next",
    "first", "new", "year", "one", "two", "all", "day", "our", "out", "off", "per",
    "coffee", "lunch", "dinner", "breakfast", "brunch", "tea", "drinks", "drink", "cocktail",
    "cocktails", "wine", "vino", "bistro", "bar", "cafe", "roaster", "restaurant", "dining",
    "catchup", "catch", "meeting", "meet", "sync", "call", "chat", "session", "follow", "followup",
    "mentorship", "mentor", "portal", "close", "closeout", "review", "update", "weekly", "monthly",
    "reservation", "booking", "booked", "table", "pax", "confirmed", "confirm", "tentative", "hold",
    "block", "personal", "social", "group", "team", "work", "office", "home", "trip", "travel",
    "tbd", "tbc", "location", "venue", "east", "west", "north", "south", "central", "town", "city",
    "singapore", "kuala", "lumpur", "penang", "melbourne", "sydney", "tokyo", "london", "amsterdam",
    "info", "hello", "noreply", "no-reply", "reservations", "admin", "support", "calendar", "events",
    "contact", "mail", "gmail", "yahoo", "outlook", "hotmail", "icloud", "isaca", "chronus", "chope",
}

EAST_SG_NEIGHBORHOODS = (
    "joo chiat", "katong", "kallang", "siglap", "east coast", "changi", "bedok", "tampines", "geylang",
)

# Optional YAML support with ruamel / JSON fallback
try:
    import yaml
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False

try:
    from ruamel.yaml import YAML as _RuamelYAML
    HAVE_RUAMEL = True
except ImportError:
    HAVE_RUAMEL = False


def load_taste_graph(config_path: str) -> Dict[str, Any]:
    """Loads taste graph from YAML or JSON."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Venues config not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        content = f.read()

    if config_path.endswith(".json"):
        return json.loads(content)
    if HAVE_YAML:
        return yaml.safe_load(content)
    if HAVE_RUAMEL:
        return _RuamelYAML(typ="safe").load(content)

    try:
        return json.loads(content)
    except Exception:
        raise RuntimeError("PyYAML is required to parse .yaml config files. Install with: pip install pyyaml")


def get_calendar_service(credentials_path: Optional[str] = None):
    """Authenticates and returns Google Calendar v3 service object."""
    from google.oauth2 import service_account
    from googleapiclient.discovery import build

    creds_path = credentials_path or os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if not creds_path or not os.path.exists(creds_path):
        raise FileNotFoundError("Valid Google credentials required. Specify --credentials or $GOOGLE_APPLICATION_CREDENTIALS.")

    scopes = ["https://www.googleapis.com/auth/calendar"]
    creds = service_account.Credentials.from_service_account_file(creds_path, scopes=scopes)
    return build("calendar", "v3", credentials=creds)


def _normalize_self_sets(
    calendar_id: str,
    self_emails: Optional[List[str]] = None,
    self_names: Optional[List[str]] = None,
) -> Tuple[Set[str], Set[str], Set[str]]:
    email_set = {calendar_id.strip().lower()} if calendar_id else set()
    for e in (self_emails or []):
        if e and e.strip():
            email_set.add(e.strip().lower())

    full_name_set: Set[str] = set()
    name_tokens: Set[str] = set()
    for n in (self_names or []):
        clean = (n or "").strip().lower()
        if clean:
            full_name_set.add(clean)
            for tok in re.findall(r"[a-z]{2,}", clean):
                name_tokens.add(tok)

    return email_set, full_name_set, name_tokens


def extract_non_self_attendees(
    ev: Dict[str, Any],
    calendar_id: str,
    self_emails: Optional[List[str]] = None,
    self_names: Optional[List[str]] = None,
    include_email_detail: bool = False,
) -> List[str]:
    email_set, full_name_set, _ = _normalize_self_sets(calendar_id, self_emails, self_names)
    out: List[str] = []
    seen: Set[str] = set()

    for att in ev.get("attendees") or []:
        if att.get("self"):
            continue
        email = (att.get("email") or "").strip()
        display = (att.get("displayName") or "").strip()
        if email and email.lower() in email_set:
            continue
        if display and display.lower() in full_name_set:
            continue
        if not display and not email:
            continue

        if include_email_detail:
            base = f"{display} <{email}>" if (display and email) else (display or email)
            if att.get("optional"):
                base += " (optional)"
            key = (email or display).lower()
        else:
            base = display or email
            key = base.lower()

        if key not in seen:
            seen.add(key)
            out.append(base)
    return out


def parse_event_interval(ev: Dict[str, Any]) -> Optional[Tuple[datetime.datetime, datetime.datetime]]:
    start_raw = (ev.get("start") or {}).get("dateTime")
    end_raw = (ev.get("end") or {}).get("dateTime")
    if not start_raw or not end_raw:
        return None
    try:
        s = datetime.datetime.fromisoformat(start_raw.replace("Z", "+00:00"))
        e = datetime.datetime.fromisoformat(end_raw.replace("Z", "+00:00"))
        if (s.tzinfo is None) != (e.tzinfo is None):
            s = s.replace(tzinfo=None)
            e = e.replace(tzinfo=None)
        if e <= s:
            return None
        return s, e
    except Exception:
        return None


def events_overlap(
    iv_a: Optional[Tuple[datetime.datetime, datetime.datetime]],
    iv_b: Optional[Tuple[datetime.datetime, datetime.datetime]],
    min_overlap_minutes: int = 15,
) -> bool:
    if not iv_a or not iv_b:
        return False
    sa, ea = iv_a
    sb, eb = iv_b
    if (sa.tzinfo is None) != (sb.tzinfo is None):
        sa, ea = sa.replace(tzinfo=None), ea.replace(tzinfo=None)
        sb, eb = sb.replace(tzinfo=None), eb.replace(tzinfo=None)

    overlap_sec = (min(ea, eb) - max(sa, sb)).total_seconds()
    if overlap_sec <= 0:
        return False

    shorter_sec = min((ea - sa).total_seconds(), (eb - sb).total_seconds())
    return overlap_sec >= (min_overlap_minutes * 60) or (shorter_sec > 0 and overlap_sec / shorter_sec >= 0.5)


def is_ignored_routine(ev: Dict[str, Any]) -> bool:
    summary = (ev.get("summary") or "").strip()
    return bool(IGNORE_PATTERNS.search(summary))


def is_virtual_location(loc: str) -> bool:
    clean = (loc or "").strip()
    if not clean:
        return False
    return bool(VIRTUAL_LOCATION_PATTERN.search(clean))


def has_confirmed_physical_location(ev: Dict[str, Any]) -> bool:
    if ev.get("status") == "cancelled" or is_ignored_routine(ev):
        return False
    loc = (ev.get("location") or "").strip()
    if not loc:
        return False
    if TBD_PATTERN.search(loc) or re.match(r"^\[[\w\s,-]+\]$", loc):
        return False
    if is_virtual_location(loc):
        return False
    return True


def _extract_person_tokens(
    ev: Dict[str, Any],
    calendar_id: str,
    self_emails: Optional[List[str]] = None,
    self_names: Optional[List[str]] = None,
) -> Tuple[Set[str], Set[str]]:
    email_set, full_name_set, self_name_tokens = _normalize_self_sets(calendar_id, self_emails, self_names)
    excluded = NON_PERSON_TOKENS | self_name_tokens

    attendee_tokens: Set[str] = set()
    for att in ev.get("attendees") or []:
        if att.get("self"):
            continue
        email = (att.get("email") or "").strip().lower()
        display = (att.get("displayName") or "").strip().lower()
        if email in email_set or display in full_name_set:
            continue
        for tok in re.findall(r"[a-z]{3,}", display):
            if tok not in excluded:
                attendee_tokens.add(tok)
        if "@" in email:
            local_part = email.split("@", 1)[0]
            for tok in re.findall(r"[a-z]{3,}", local_part):
                if tok not in excluded:
                    attendee_tokens.add(tok)

    summary = (ev.get("summary") or "").lower()
    summary_tokens: Set[str] = {
        tok for tok in re.findall(r"[a-z]{3,}", summary) if tok not in excluded
    }
    return attendee_tokens, summary_tokens


def deterministic_same_event(
    ev_a: Dict[str, Any],
    ev_b: Dict[str, Any],
    calendar_id: str,
    self_emails: Optional[List[str]] = None,
    self_names: Optional[List[str]] = None,
) -> Tuple[bool, Optional[str]]:
    uid_a = (ev_a.get("iCalUID") or "").strip()
    uid_b = (ev_b.get("iCalUID") or "").strip()
    if uid_a and uid_b and uid_a == uid_b:
        return True, "same_ical_uid"

    iv_a = parse_event_interval(ev_a)
    iv_b = parse_event_interval(ev_b)
    if not events_overlap(iv_a, iv_b):
        return False, None

    att_a, sum_a = _extract_person_tokens(ev_a, calendar_id, self_emails, self_names)
    att_b, sum_b = _extract_person_tokens(ev_b, calendar_id, self_emails, self_names)

    shared_att = att_a & att_b
    if shared_att:
        return True, f"shared_attendee:{sorted(shared_att)[0]}"

    shared_cross = (att_a & sum_b) | (att_b & sum_a)
    if shared_cross:
        return True, f"shared_guest_summary:{sorted(shared_cross)[0]}"

    return False, None


class DecisionApiClient:
    """
    Stdlib HTTP client for semantic same-event resolution via either:
    - A Laya /decide gateway (e.g. http://127.0.0.1:8500/decide), OR
    - Google Gemini Decisions API directly (https://generativelanguage.googleapis.com/v1beta/decisions
      with GEMINI_API_KEY).
    """

    SAME_EVENT_INSTRUCTIONS = (
        "Do Event A and Event B on this person's calendar refer to the SAME real-world meeting, meal, or outing? "
        "Answer YES if they are duplicate/shadow entries for the same gathering (e.g., an external invite plus a "
        "personal calendar hold with overlapping guest/topic, even if one has an extra optional guest), "
        "OR if one is a restaurant/venue reservation whose window overlaps a longer meal/drinks block with no "
        "conflicting guest name. "
        "Answer NO if they are two distinct clashing commitments (e.g., different named guests, or a work/virtual "
        "call overlapping an in-person meal)."
    )

    def __init__(
        self,
        url: str,
        api_key: Optional[str] = None,
        domain: str = "personal",
        stakes: str = "high",
        threshold: float = DEFAULT_DECISION_THRESHOLD,
        timeout: float = 12.0,
    ):
        self.url = url
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "").strip()
        self.domain = domain
        self.stakes = stakes
        self.threshold = threshold
        self.timeout = timeout
        self._warned_offline = False

    @staticmethod
    def _format_event_block(
        label: str,
        ev: Dict[str, Any],
        calendar_id: str,
        self_emails: Optional[List[str]],
        self_names: Optional[List[str]],
    ) -> str:
        start_raw = (ev.get("start") or {}).get("dateTime") or (ev.get("start") or {}).get("date") or ""
        end_raw = (ev.get("end") or {}).get("dateTime") or (ev.get("end") or {}).get("date") or ""
        time_display = f"{start_raw[:16].replace('T', ' ')} - {end_raw[11:16]}" if "T" in start_raw else start_raw
        loc = (ev.get("location") or "").strip() or "(empty)"
        desc = (ev.get("description") or "").strip().replace("\n", " ")[:300] or "(empty)"
        uid = (ev.get("iCalUID") or "").strip()
        source = uid.split("@", 1)[1] if "@" in uid else "google.com"
        attendees = extract_non_self_attendees(
            ev, calendar_id, self_emails, self_names, include_email_detail=True
        )
        att_str = ", ".join(attendees) if attendees else "(none)"
        return (
            f"{label}:\n"
            f"  Summary: {(ev.get('summary') or '').strip()}\n"
            f"  Time: {time_display}\n"
            f"  Location: {loc}\n"
            f"  Attendees: {att_str}\n"
            f"  Source: {source}\n"
            f"  Description: {desc}"
        )

    def is_same_event(
        self,
        ev_a: Dict[str, Any],
        ev_b: Dict[str, Any],
        owner_name: str = "Calendar Owner",
        calendar_id: str = "",
        self_emails: Optional[List[str]] = None,
        self_names: Optional[List[str]] = None,
    ) -> Tuple[bool, str]:
        text = "\n".join([
            f"Calendar Owner: {owner_name}",
            self._format_event_block("Event A", ev_a, calendar_id, self_emails, self_names),
            self._format_event_block("Event B", ev_b, calendar_id, self_emails, self_names),
        ])
        questions = {
            "same_event": {
                "type": "noul",
                "instructions": self.SAME_EVENT_INSTRUCTIONS,
            }
        }
        headers = {"Content-Type": "application/json"}
        if "googleapis.com" in self.url:
            if not self.api_key:
                return False, "decision_api_key_missing"
            headers["x-goog-api-key"] = self.api_key
            body = {
                "model": "models/gemini-decision-1",
                "input": text,
                "questions": questions,
            }
        else:
            body = {
                "text": text,
                "domain": self.domain,
                "stakes": self.stakes,
                "query": questions,
            }

        req = urllib.request.Request(
            self.url,
            data=json.dumps(body).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            if not self._warned_offline:
                print(f"[WARN] Decision API unavailable ({self.url}): {exc}", file=sys.stderr)
                self._warned_offline = True
            return False, "decision_api_unavailable"

        routing = data.get("routing") or {}
        if routing.get("backend") == "local_laya":
            ans = (data.get("answers") or {}).get("same_event") or {}
            prob = float(ans.get("noul") or 0.0)
            return False, f"decision_api_local_fallback:{prob:.2f}"

        ans = (data.get("answers") or {}).get("same_event") or {}
        prob = float(ans.get("noul") or 0.0)
        return prob >= self.threshold, f"decision_api:{prob:.2f}"


def reconcile_tbd_events(
    raw_events: List[Dict[str, Any]],
    calendar_id: str,
    self_emails: Optional[List[str]] = None,
    self_names: Optional[List[str]] = None,
    owner_name: str = "Calendar Owner",
    decision_client: Optional[Any] = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    1. Clusters overlapping duplicate/shadow TBD events into merged records.
    2. Suppresses TBD clusters already covered by an overlapping confirmed physical venue booking.
    """
    active_events = [ev for ev in raw_events if ev.get("status") != "cancelled"]
    tbd_events = [ev for ev in active_events if is_placeholder_location(ev)]
    confirmed_physical = [
        ev for ev in active_events
        if not is_placeholder_location(ev) and has_confirmed_physical_location(ev)
    ]

    pair_cache: Dict[Tuple[str, str], Tuple[bool, Optional[str]]] = {}

    def check_same(ev_a: Dict[str, Any], ev_b: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        key = tuple(sorted([str(ev_a.get("id") or id(ev_a)), str(ev_b.get("id") or id(ev_b))]))
        if key in pair_cache:
            return pair_cache[key]

        matched, reason = deterministic_same_event(ev_a, ev_b, calendar_id, self_emails, self_names)
        if matched:
            pair_cache[key] = (True, reason)
            return True, reason

        iv_a = parse_event_interval(ev_a)
        iv_b = parse_event_interval(ev_b)
        if decision_client is not None and events_overlap(iv_a, iv_b):
            matched_api, reason_api = decision_client.is_same_event(
                ev_a,
                ev_b,
                owner_name=owner_name,
                calendar_id=calendar_id,
                self_emails=self_emails,
                self_names=self_names,
            )
            pair_cache[key] = (matched_api, reason_api)
            return matched_api, reason_api

        pair_cache[key] = (False, None)
        return False, None

    n = len(tbd_events)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x: int, y: int) -> None:
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[ry] = rx

    for i in range(n):
        for j in range(i + 1, n):
            same, _ = check_same(tbd_events[i], tbd_events[j])
            if same:
                union(i, j)

    groups: Dict[int, List[Dict[str, Any]]] = {}
    for idx, ev in enumerate(tbd_events):
        groups.setdefault(find(idx), []).append(ev)

    merged_clusters: List[Dict[str, Any]] = []
    covered_by_booking: List[Dict[str, Any]] = []

    for cluster_evs in groups.values():
        def primary_rank(ev: Dict[str, Any]) -> Tuple[int, int, str]:
            has_guests = 0 if extract_non_self_attendees(ev, calendar_id, self_emails, self_names) else 1
            uid = (ev.get("iCalUID") or "").lower()
            is_external = 0 if (uid and not uid.endswith("@google.com")) else 1
            start_key = (ev.get("start") or {}).get("dateTime") or (ev.get("start") or {}).get("date") or ""
            return (has_guests, is_external, start_key)

        ordered = sorted(cluster_evs, key=primary_rank)
        primary = ordered[0]

        covering_hit = None
        for tbd_ev in ordered:
            for conf_ev in confirmed_physical:
                same, reason = check_same(tbd_ev, conf_ev)
                if same:
                    covering_hit = (conf_ev, reason)
                    break
            if covering_hit:
                break

        if covering_hit:
            conf_ev, reason = covering_hit
            covered_by_booking.append({
                "tbd_event_ids": [e.get("id") for e in ordered if e.get("id")],
                "tbd_summary": primary.get("summary", ""),
                "confirmed_event_id": conf_ev.get("id"),
                "confirmed_summary": conf_ev.get("summary", ""),
                "confirmed_location": (conf_ev.get("location") or "").strip(),
                "reason": reason,
            })
            continue

        all_attendees: List[str] = []
        seen_att: Set[str] = set()
        raw_attendees: List[Dict[str, Any]] = []
        descriptions: List[str] = []
        seen_desc: Set[str] = set()
        linked_summaries: List[str] = []
        primary_summary = (primary.get("summary") or "").strip()

        for ev in ordered:
            for name in extract_non_self_attendees(ev, calendar_id, self_emails, self_names):
                if name.lower() not in seen_att:
                    seen_att.add(name.lower())
                    all_attendees.append(name)
            for att in ev.get("attendees") or []:
                raw_attendees.append(att)

            desc = (ev.get("description") or "").strip()
            if desc and desc.lower() not in seen_desc:
                seen_desc.add(desc.lower())
                descriptions.append(desc)

            s = (ev.get("summary") or "").strip()
            if s and s != primary_summary and s not in linked_summaries:
                linked_summaries.append(s)

        merged_description = " | ".join(descriptions)
        merged_summary_for_ctx = " | ".join([primary_summary] + linked_summaries)

        merged_ev = dict(primary)
        merged_ev["summary"] = merged_summary_for_ctx
        merged_ev["description"] = merged_description
        merged_ev["attendees"] = raw_attendees

        merged_clusters.append({
            "id": primary.get("id"),
            "event_ids": [e.get("id") for e in ordered if e.get("id")],
            "primary_event": primary,
            "merged_event": merged_ev,
            "summary": primary_summary,
            "linked_summaries": linked_summaries,
            "attendees": all_attendees,
            "merged_description": merged_description,
        })

    return merged_clusters, covered_by_booking


class TravelContextResolver:
    """Detects flight and transit blocks to establish daily city presence."""

    CITY_PATTERNS = [
        (r"\b(KUL|Kuala Lumpur|KL)\b", "Kuala Lumpur"),
        (r"\b(SIN|Singapore)\b", "Singapore"),
        (r"\b(PEN|Penang)\b", "Penang"),
        (r"\b(MEL|Melbourne)\b", "Melbourne"),
        (r"\b(SYD|Sydney)\b", "Sydney"),
        (r"\b(NRT|HND|Tokyo)\b", "Tokyo"),
        (r"\b(LHR|London)\b", "London"),
        (r"\b(SFO|San Francisco)\b", "San Francisco"),
        (r"\b(AMS|Amsterdam)\b", "Amsterdam"),
    ]

    def __init__(self, default_city: str = "Singapore"):
        self.default_city = default_city
        self.city_ranges: List[Tuple[datetime.date, datetime.date, str]] = []

    def ingest_events(self, events: List[Dict[str, Any]]):
        """Scans flight and travel events to establish date ranges in foreign cities."""
        flight_regex = re.compile(r"(Flight to|Airport transit|taking off|\b[A-Z0-9]{2,3}\s*\d{2,4}\b|→|->)", re.IGNORECASE)
        flight_points: List[Tuple[datetime.date, str]] = []

        for ev in events:
            summary = ev.get("summary", "")
            loc = ev.get("location", "")
            full_text = f"{summary} {loc}"

            if flight_regex.search(full_text):
                dest_city = None
                arrow_match = re.search(r"[A-Z]{3}\s*(?:\u2192|->)\s*([A-Z]{3})", full_text, re.IGNORECASE)
                if arrow_match:
                    arr_code = arrow_match.group(1).upper()
                    for pat, city in self.CITY_PATTERNS:
                        if re.search(pat, arr_code, re.IGNORECASE):
                            dest_city = city
                            break

                if not dest_city:
                    to_match = re.search(r"Flight to\s+([A-Za-z\s]+)", full_text, re.IGNORECASE)
                    if to_match:
                        target = to_match.group(1).strip()
                        for pat, city in self.CITY_PATTERNS:
                            if re.search(pat, target, re.IGNORECASE):
                                dest_city = city
                                break

                if dest_city:
                    ev_date = self._extract_date(ev)
                    if ev_date:
                        flight_points.append((ev_date, dest_city))

            travel_match = re.search(r"\b(?:Trip to|Traveling to|Travelling to)\s+([A-Za-z\s]+)", summary, re.IGNORECASE)
            if travel_match:
                target = travel_match.group(1).strip()
                for pat, city in self.CITY_PATTERNS:
                    if re.search(pat, target, re.IGNORECASE):
                        ev_date = self._extract_date(ev)
                        if ev_date:
                            self.city_ranges.append((ev_date, ev_date + datetime.timedelta(days=3), city))
                        break

        flight_points.sort(key=lambda x: x[0])
        clean_points = []
        seen = set()
        for d, c in flight_points:
            if (d, c) not in seen:
                seen.add((d, c))
                clean_points.append((d, c))

        for i, (f_date, f_city) in enumerate(clean_points):
            if i + 1 < len(clean_points):
                next_date = clean_points[i + 1][0]
                if next_date > f_date:
                    self.city_ranges.append((f_date, next_date, f_city))
            else:
                self.city_ranges.append((f_date, f_date + datetime.timedelta(days=7), f_city))

    def resolve_city_for_date(self, target_date: datetime.date) -> str:
        for start, end, city in sorted(self.city_ranges, key=lambda x: x[0]):
            if start <= target_date <= end:
                return city
        return self.default_city

    @staticmethod
    def _extract_date(ev: Dict[str, Any]) -> Optional[datetime.date]:
        start_raw = ev.get("start", {}).get("dateTime") or ev.get("start", {}).get("date")
        if not start_raw:
            return None
        try:
            return datetime.date.fromisoformat(start_raw[:10])
        except Exception:
            return None


class ContextClassifier:
    """Analyzes event format, time-of-day, and emoji intent cues."""

    @staticmethod
    def classify(ev: Dict[str, Any]) -> Dict[str, Any]:
        summary = ev.get("summary", "")
        desc = ev.get("description", "")
        attendees = ev.get("attendees") or []

        is_1v1 = False
        attendee_count = len(attendees)
        if attendee_count <= 2:
            is_1v1 = True
        if re.search(r"(1:1|1v1|\u00d7|<>|\bx\b)", summary, re.IGNORECASE):
            is_1v1 = True

        start_raw = ev.get("start", {}).get("dateTime")
        hour = 12
        if start_raw and "T" in start_raw:
            try:
                time_str = start_raw.split("T")[1][:5]
                hour = int(time_str.split(":")[0])
            except Exception:
                pass

        if hour < 12:
            time_slot = "morning_coffee"
        elif 12 <= hour < 15:
            time_slot = "lunch"
        elif 15 <= hour < 17:
            time_slot = "afternoon_tea"
        elif 17 <= hour < 21:
            time_slot = "evening_drinks_dinner"
        else:
            time_slot = "late_night"

        intents = []
        combined_text = f"{summary} {desc}"
        if "🍷" in combined_text or re.search(r"\b(wine|bistro|vino)\b", combined_text, re.IGNORECASE):
            intents.append("wine")
        if "🍸" in combined_text or re.search(r"\b(cocktail|bar|speakeasy|drinks)\b", combined_text, re.IGNORECASE):
            intents.append("cocktails")
        if "☕" in combined_text or re.search(r"\b(coffee|cafe|breakfast|brunch|roaster)\b", combined_text, re.IGNORECASE):
            intents.append("coffee")
        if re.search(r"\b(lunch|brunch)\b", combined_text, re.IGNORECASE):
            intents.append("lunch")
        if "🍽️" in combined_text or re.search(r"\b(dinner|dining|restaurant)\b", combined_text, re.IGNORECASE):
            intents.append("dinner")

        return {
            "summary": summary,
            "is_1v1": is_1v1,
            "attendee_count": attendee_count,
            "time_slot": time_slot,
            "hour": hour,
            "intents": intents,
            "special_note": desc.strip() if desc else None,
        }


def is_placeholder_location(ev: Dict[str, Any]) -> bool:
    """Returns True if summary or location indicates an unresolved venue."""
    summary = (ev.get("summary") or "").strip()
    loc = (ev.get("location") or "").strip()
    desc = (ev.get("description") or "").strip()

    if is_ignored_routine(ev):
        return False

    loc_is_placeholder = not loc or bool(TBD_PATTERN.search(loc)) or bool(re.match(r"^\[[\w\s,-]+\]$", loc))
    if not loc_is_placeholder:
        return False

    if TBD_PATTERN.search(summary) or TBD_PATTERN.search(loc) or TBD_PATTERN.search(desc):
        return True

    bracket_match = re.search(r"\[([A-Za-z0-9\s,-]+)\]", summary)
    if bracket_match:
        social_cue = re.compile(r"\b(coffee|lunch|dinner|drinks|cocktails|wine|catch[\s-]*up|breakfast|brunch|bistro)\b", re.IGNORECASE)
        if social_cue.search(summary):
            return True

    return False


def _is_evening_only_venue(venue: Dict[str, Any]) -> bool:
    tags = {t.lower() for t in venue.get("tags", [])}
    cat = venue.get("category", "").lower()
    if cat == "coffee" or bool(tags & {"morning", "brunch", "lunch", "coffee", "all_day", "daytime"}):
        return False
    return (
        "evening" in tags
        or "late_night" in tags
        or cat in ("cocktails", "wine", "wine_and_cocktails", "dinner_and_wine", "dinner_and_drinks")
    )


def match_venues(
    city: str,
    context: Dict[str, Any],
    venues_data: Dict[str, Any],
    limit: int = 3,
) -> List[Dict[str, Any]]:
    """Scores and returns top recommended venues for the given context and city."""
    city_data = venues_data.get("cities", {}).get(city, {})
    all_venues = city_data.get("venues", [])
    if not all_venues:
        return []

    scored_venues = []
    intents = set(context.get("intents", []))
    time_slot = context.get("time_slot", "")
    is_1v1 = context.get("is_1v1", False)
    is_daytime = time_slot in ("morning_coffee", "lunch", "afternoon_tea")
    wants_evening_drinks = bool(intents & {"cocktails", "wine", "dinner"})

    context_text = f"{context.get('summary', '')} {context.get('special_note', '')}".lower()

    for v in all_venues:
        if is_daytime and not wants_evening_drinks and _is_evening_only_venue(v):
            continue

        score = 0
        tags = {t.lower() for t in v.get("tags", [])}
        cat = v.get("category", "").lower()
        nhood = v.get("neighborhood", "").lower()

        for intent in intents:
            if intent in tags or intent in cat:
                score += 15
            elif intent == "wine" and "dinner_and_wine" in cat:
                score += 12
            elif intent == "lunch" and bool(tags & {"lunch", "brunch", "all_day", "coffee"}):
                score += 10

        if time_slot in ("morning_coffee", "afternoon_tea") and ("coffee" in tags or cat == "coffee"):
            score += 10
        elif time_slot == "lunch" and bool(tags & {"lunch", "brunch", "all_day", "coffee"}):
            score += 10
        elif time_slot in ("evening_drinks_dinner", "late_night") and ("cocktails" in tags or "wine" in tags or "dinner" in tags):
            score += 10

        if is_1v1 and ("1v1" in tags or "quiet" in tags):
            score += 8

        for part in nhood.split("/"):
            clean_part = part.strip()
            if len(clean_part) >= 4 and clean_part in context_text:
                score += 15
                break
            if "steppe" in context_text and "steppes" in clean_part:
                score += 15
                break
        if re.search(r"\beast\b", context_text) and any(area in nhood for area in EAST_SG_NEIGHBORHOODS):
            score += 12

        scored_venues.append((score, v))

    scored_venues.sort(key=lambda x: x[0], reverse=True)
    return [v for _, v in scored_venues[:limit]]


def patch_calendar_event(service, calendar_id: str, event_id: str, location: str, note: Optional[str] = None):
    """Updates an existing Google Calendar event location and description."""
    event = service.events().get(calendarId=calendar_id, eventId=event_id).execute()
    event["location"] = location

    cleaned_summary = re.sub(r"[\s:—–-]*\b(TBD|TBC|\?\?\?)\b[\s:—–-]*", " ", event.get("summary", ""), flags=re.IGNORECASE).strip()
    event["summary"] = cleaned_summary

    if note:
        existing_desc = event.get("description", "").strip()
        new_desc = f"{existing_desc}\n\n[Venue Confirmed]: {note}".strip() if existing_desc else f"[Venue Confirmed]: {note}"
        event["description"] = new_desc

    updated = service.events().patch(calendarId=calendar_id, eventId=event_id, body=event).execute()
    print(f"[SUCCESS] Event updated: '{updated.get('summary')}'")
    print(f"Event ID:    {event_id}")
    print(f"Location:    {updated.get('location')}")
    print(f"Calendar ID: {calendar_id}")
    return updated


def patch_calendar_events(
    service,
    calendar_id: str,
    event_id_args: List[str],
    location: str,
    note: Optional[str] = None,
) -> List[Dict[str, Any]]:
    ids: List[str] = []
    seen: Set[str] = set()
    for raw in event_id_args:
        for part in (raw or "").split(","):
            eid = part.strip()
            if eid and eid not in seen:
                seen.add(eid)
                ids.append(eid)

    return [patch_calendar_event(service, calendar_id, eid, location, note) for eid in ids]


def main():
    parser = argparse.ArgumentParser(description="Scan Google Calendar for TBD venues and recommend spots.")
    parser.add_argument("--credentials", help="Path to Google service account JSON or OAuth client secret.")
    parser.add_argument("--calendar-id", default="primary", help="Target Google Calendar ID (default: primary).")
    parser.add_argument("--venues-config", default="venues.yaml", help="Path to venues configuration (YAML/JSON).")
    parser.add_argument("--days-ahead", type=int, default=21, help="Number of days ahead to scan (default: 21).")
    parser.add_argument("--self-emails", help="Comma-separated additional self email aliases to exclude from guests.")
    parser.add_argument(
        "--decision-api-url",
        default=os.environ.get("DECISION_API_URL"),
        help="Optional Laya /decide or Gemini Decisions API URL for overlapping event reconciliation.",
    )
    parser.add_argument("--format", choices=["text", "markdown", "json"], default="text", help="Output format.")
    parser.add_argument("--patch-event", action="append", help="Google Calendar Event ID(s) to update (comma-separated or repeated).")
    parser.add_argument("--location", help="New venue location to patch into the event.")
    parser.add_argument("--note", help="Optional confirmation note or booking details.")
    args = parser.parse_args()

    service = get_calendar_service(args.credentials)

    if args.patch_event:
        if not args.location:
            print("Error: --location is required when --patch-event is specified.", file=sys.stderr)
            sys.exit(1)
        patch_calendar_events(service, args.calendar_id, args.patch_event, args.location, args.note)
        return

    venues_data = load_taste_graph(args.venues_config)
    default_city = venues_data.get("default_city", "Singapore")
    owner_name = venues_data.get("owner_name", "Calendar Owner")
    self_emails = list(venues_data.get("self_emails", []))
    if args.self_emails:
        self_emails.extend([e.strip() for e in args.self_emails.split(",") if e.strip()])
    self_names = list(venues_data.get("self_names", []))

    now = datetime.datetime.now(datetime.timezone.utc)
    time_min = now.isoformat()
    time_max = (now + datetime.timedelta(days=args.days_ahead)).isoformat()

    events_result = service.events().list(
        calendarId=args.calendar_id,
        timeMin=time_min,
        timeMax=time_max,
        singleEvents=True,
        orderBy="startTime",
    ).execute()

    raw_events = events_result.get("items", [])

    travel_resolver = TravelContextResolver(default_city=default_city)
    travel_resolver.ingest_events(raw_events)

    decision_client = DecisionApiClient(url=args.decision_api_url) if args.decision_api_url else None
    merged_clusters, covered_events = reconcile_tbd_events(
        raw_events,
        calendar_id=args.calendar_id,
        self_emails=self_emails,
        self_names=self_names,
        owner_name=owner_name,
        decision_client=decision_client,
    )

    findings = []
    for cluster in merged_clusters:
        primary = cluster["primary_event"]
        merged_ev = cluster["merged_event"]
        start_raw = primary.get("start", {}).get("dateTime") or primary.get("start", {}).get("date")
        ev_date = datetime.date.fromisoformat(start_raw[:10]) if start_raw else datetime.date.today()

        active_city = travel_resolver.resolve_city_for_date(ev_date)
        context = ContextClassifier.classify(merged_ev)
        recs = match_venues(active_city, context, venues_data)

        findings.append({
            "id": cluster["id"],
            "event_ids": cluster["event_ids"],
            "summary": cluster["summary"],
            "linked_summaries": cluster["linked_summaries"],
            "start": start_raw,
            "city": active_city,
            "attendees": cluster["attendees"],
            "context": context,
            "recommendations": recs,
        })

    if args.format == "json":
        print(json.dumps({"findings": findings, "covered_events": covered_events}, indent=2))
        return

    if not findings:
        print(f"No upcoming TBD events found in the next {args.days_ahead} days.")
        if covered_events:
            print("\nAuto-resolved via overlapping confirmed booking:")
            for c in covered_events:
                print(f"  - {c['tbd_summary']} -> {c['confirmed_summary']} ({c['confirmed_location']})")
        return

    print(f"\n🔍 Found {len(findings)} upcoming event(s) requiring venue confirmation:\n")
    for i, item in enumerate(findings, 1):
        print(f"{i}. [{item['city']}] {item['summary']}")
        print(f"   Time:      {item['start']}")
        if item["linked_summaries"]:
            print(f"   Linked:    {'; '.join(item['linked_summaries'])}")
        if item["attendees"]:
            print(f"   Guests:    {', '.join(item['attendees'])}")
        print(f"   Event IDs: {', '.join(item['event_ids'])}")
        print("   Curated Recommendations:")
        if item["recommendations"]:
            for r in item["recommendations"]:
                print(f"    • {r['name']} ({r.get('neighborhood', '')}) — {r.get('vibe', '')}")
                if r.get("url"):
                    print(f"      Link: {r['url']}")
        else:
            print(f"    • No curated daytime/matching spots in {item['city']} taste graph yet.")
        print()

    if covered_events:
        print("ℹ️ Auto-resolved via overlapping confirmed booking:")
        for c in covered_events:
            print(f"  - {c['tbd_summary']} -> {c['confirmed_summary']} ({c['confirmed_location']})")


if __name__ == "__main__":
    main()
