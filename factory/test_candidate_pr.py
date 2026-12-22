import json
import unittest
from unittest.mock import Mock
from candidate_pr import publish

class CandidatePRTests(unittest.TestCase):
    def test_existing(self):
        call = Mock(return_value=json.dumps([{"html_url":"existing"}]))
        self.assertEqual(publish("agent/123/engineer-1","a"*40,"owner/repo","123",call),"existing")
        self.assertEqual(call.call_count,1)

    def test_create(self):
        call = Mock(side_effect=["[]", '{"html_url":"new"}'])
        self.assertEqual(publish("agent/123/engineer-1","a"*40,"owner/repo","123",call),"new")
        args = call.call_args.args[0]
        self.assertIn("draft=true",args)
        self.assertIn("base=main",args)
        self.assertIn("POST",args)

    def test_invalid(self):
        call = Mock()
        for branch in ("main","agent/124/engineer-1","agent/123/unknown","agent/123/engineer-1-candidate-"+"b"*40):
            with self.assertRaises(ValueError):
                publish(branch,"a"*40,"owner/repo","123",call)
        call.assert_not_called()

    def test_fallback(self):
        call = Mock(return_value='[{"html_url":"fallback"}]')
        self.assertEqual(publish("agent/123/engineer-1-candidate-"+"a"*40,"a"*40,"owner/repo","123",call),"fallback")

    def test_exists_only_never_creates(self):
        for response, expected in [("[]",False), ('[{"html_url":"old"}]',True)]:
            call = Mock(return_value=response)
            self.assertEqual(publish("agent/123/engineer-1","a"*40,"owner/repo","123",call,exists_only=True),expected)
            self.assertEqual(call.call_count,1)

    def test_stable_task_across_runs(self):
        for run in ("123","456"):
            call=Mock(return_value='[{"html_url":"same"}]')
            self.assertEqual(publish("agent/tasks/pc-abc.2","a"*40,"owner/repo",run,call),"same")
            self.assertIn("head=owner:agent/tasks/pc-abc.2",call.call_args.args[0])
