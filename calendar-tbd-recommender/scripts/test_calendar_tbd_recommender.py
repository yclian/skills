#!/usr/bin/env python3
"""Unit tests for generic calendar_tbd_recommender.py."""

import io
import json
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import calendar_tbd_recommender as rec


SAMPLE_GRAPH = {
    "default_city": "Singapore",
    "owner_name": "Alex Chen",
    "self_emails": ["alex@gmail.com", "mentor@alex.dev"],
    "self_names": ["Alex", "Alex Chen"],
    "cities": {
        "Singapore": {
            "timezone": "Asia/Singapore",
            "venues": [
                {
                    "id": "sg-live-twice",
                    "name": "Live Twice",
                    "category": "cocktails",
                    "neighborhood": "Bukit Pasoh / Tanjong Pagar",
                    "tags": ["cocktails", "1v1", "evening", "quiet"],
                },
            ],
        },
        "Kuala Lumpur": {
            "timezone": "Asia/Kuala_Lumpur",
            "venues": [
                {
                    "id": "kl-penrose",
                    "name": "Penrose",
                    "category": "cocktails",
                    "neighborhood": "Chinatown",
                    "tags": ["cocktails", "1v1", "evening"],
                },
                {
                    "id": "kl-transparent",
                    "name": "Transparent Coffee",
                    "category": "coffee",
                    "neighborhood": "Bangsar",
                    "tags": ["coffee", "morning", "brunch", "1v1"],
                },
            ],
        },
    },
}


class TestGenericCalendarTbdRecommender(unittest.TestCase):
    def test_duplicate_tbd_merge_and_self_alias_strip(self):
        ev1 = {
            "id": "id_invite",
            "iCalUID": "m1@chronus.com",
            "summary": "Coffee/Lunch catchup TBD",
            "location": "",
            "start": {"dateTime": "2026-12-11T11:30:00+08:00"},
            "end": {"dateTime": "2026-12-11T13:30:00+08:00"},
            "attendees": [
                {"email": "mentor@alex.dev", "displayName": "Alex Chen"},
                {"email": "sam@example.com", "displayName": "Sam Rivera"},
            ],
        }
        ev2 = {
            "id": "id_shadow",
            "iCalUID": "s1@google.com",
            "summary": "Sam x Alex @ East TBD",
            "location": "",
            "description": "Mentorship follow-up.",
            "start": {"dateTime": "2026-12-11T11:30:00+08:00"},
            "end": {"dateTime": "2026-12-11T13:30:00+08:00"},
        }
        clusters, covered = rec.reconcile_tbd_events(
            [ev1, ev2],
            calendar_id="alex@gmail.com",
            self_emails=SAMPLE_GRAPH["self_emails"],
            self_names=SAMPLE_GRAPH["self_names"],
            owner_name=SAMPLE_GRAPH["owner_name"],
        )
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(covered), 0)
        self.assertEqual(clusters[0]["event_ids"], ["id_invite", "id_shadow"])
        self.assertEqual(clusters[0]["attendees"], ["Sam Rivera"])

    def test_confirmed_booking_suppressed_via_direct_gemini_decisions_api(self):
        client = rec.DecisionApiClient(
            url="https://generativelanguage.googleapis.com/v1beta/decisions",
            api_key="test-key",
        )
        ev_booking = {
            "id": "bk1",
            "summary": "Reservation at Odette",
            "location": "1 St Andrew's Rd, Singapore",
            "start": {"dateTime": "2026-12-12T19:00:00+08:00"},
            "end": {"dateTime": "2026-12-12T21:00:00+08:00"},
        }
        ev_tbd = {
            "id": "tbd1",
            "summary": "Dinner with Jamie TBD",
            "location": "TBD",
            "start": {"dateTime": "2026-12-12T18:30:00+08:00"},
            "end": {"dateTime": "2026-12-12T22:00:00+08:00"},
        }

        cm = MagicMock()
        cm.__enter__.return_value = io.BytesIO(
            json.dumps({"answers": {"same_event": {"noul": 0.94}}}).encode("utf-8")
        )
        with patch("urllib.request.urlopen", return_value=cm) as mock_open:
            clusters, covered = rec.reconcile_tbd_events(
                [ev_booking, ev_tbd],
                calendar_id="alex@gmail.com",
                self_emails=SAMPLE_GRAPH["self_emails"],
                self_names=SAMPLE_GRAPH["self_names"],
                owner_name=SAMPLE_GRAPH["owner_name"],
                decision_client=client,
            )
            sent_req = mock_open.call_args[0][0]
            self.assertEqual(sent_req.get_header("X-goog-api-key"), "test-key")
            body = json.loads(sent_req.data.decode("utf-8"))
            self.assertEqual(body["model"], "models/gemini-decision-1")

        self.assertEqual(len(clusters), 0)
        self.assertEqual(len(covered), 1)
        self.assertEqual(covered[0]["confirmed_summary"], "Reservation at Odette")

    def test_daytime_venue_gate_and_multi_patch(self):
        ctx = rec.ContextClassifier.classify({
            "summary": "Coffee/Lunch with Sam",
            "start": {"dateTime": "2026-12-11T11:30:00+08:00"},
        })
        self.assertEqual(rec.match_venues("Singapore", ctx, SAMPLE_GRAPH), [])
        self.assertEqual([v["id"] for v in rec.match_venues("Kuala Lumpur", ctx, SAMPLE_GRAPH)], ["kl-transparent"])

        mock_svc = MagicMock()
        mock_svc.events.return_value.get.return_value.execute.side_effect = [
            {"id": "a", "summary": "A TBD"},
            {"id": "b", "summary": "B TBD"},
        ]
        mock_svc.events.return_value.patch.return_value.execute.side_effect = [
            {"id": "a", "summary": "A", "location": "Spot"},
            {"id": "b", "summary": "B", "location": "Spot"},
        ]
        updated = rec.patch_calendar_events(mock_svc, "primary", ["a,b"], "Spot")
        self.assertEqual(len(updated), 2)


if __name__ == "__main__":
    unittest.main()
