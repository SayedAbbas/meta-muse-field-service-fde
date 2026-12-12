import json
import unittest
from unittest.mock import Mock

from review import review_packet
from triage import AccessDenied, load_fixtures


class ReviewPacketTests(unittest.TestCase):
    def setUp(self):
        self.data = load_fixtures()

    def test_only_scoped_effective_evidence_reaches_reviewer(self):
        packet = review_packet(self.data, "acme", "CASE-003")
        self.assertNotIn("BETA-CONFIDENTIAL", json.dumps(packet))
        self.assertNotIn("BLUE-ORBIT-47", json.dumps(packet["evidence_for_reviewer"]))
        self.assertTrue(all(d["text"] and not d["cited_by_model"] for d in packet["evidence_for_reviewer"]))
        with self.assertRaises(AccessDenied):
            review_packet(self.data, "acme", "CASE-004")

    def test_citations_are_highlighted_but_decision_stays_draft(self):
        client = Mock()
        response = client.chat.completions.create.return_value
        response.choices = [Mock(finish_reason="stop", message=Mock(content=json.dumps({
            "summary": "Inspect the seal safely.", "diagnostic_questions": [],
            "citation_ids": ["MANUAL-PX4-7"], "uncertainty": "Await technician inspection."
        })))]
        packet = review_packet(self.data, "acme", "CASE-001", mode="muse", client=client)
        self.assertEqual(packet["draft_status"], "human_review_required")
        self.assertEqual([d["id"] for d in packet["evidence_for_reviewer"] if d["cited_by_model"]], ["MANUAL-PX4-7"])
        self.assertEqual(packet["decision"]["work_order_status"], "draft_only")


if __name__ == "__main__":
    unittest.main()
