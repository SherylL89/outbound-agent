"""Regression tests separate from the frozen email benchmark."""
import unittest
from pathlib import Path

from eval_runner import _default_classifier, _default_extractor, load_jsonl


class TestOutreachIntent(unittest.TestCase):
    def test_every_curated_opt_out_is_required(self):
        path = Path(__file__).resolve().parents[1] / 'evals/curated-v1/inbound_classification.jsonl'
        opt_outs = [case for case in load_jsonl(path) if 'opt-out' in case.tags]
        self.assertEqual(len(opt_outs), 4)
        for case in opt_outs:
            with self.subTest(case=case.id):
                self.assertEqual(_default_classifier(case.input), 'unsubscribe')

    def test_opt_out_wins_over_other_intents(self):
        for text in [
            'I was interested before. Don’t email me again.',
            'Please take us off the distribution list.',
            'My rate is USD 450. Unsubscribe me immediately.',
            'No further contact please.',
            'STOP EMAILING ME',
        ]:
            with self.subTest(text=text):
                self.assertEqual(_default_classifier(text), 'unsubscribe')

    def test_quoted_negated_and_footer_text(self):
        for text in [
            'Do not unsubscribe me. I am interested.',
            "I'm interested.\n> Remove me from your mailing list.",
            'Count me in.\nClick here to unsubscribe.',
            'Sounds great.\nOn Thursday, Alex wrote:\nPlease unsubscribe me.',
        ]:
            with self.subTest(text=text):
                self.assertEqual(_default_classifier(text), 'interested')

    def test_precedence(self):
        cases = [
            ('Can we schedule a call before discussing price?', 'meeting_request'),
            ('I am out of the office. Call my manager.', 'out_of_office'),
            ('Not interested in meeting this week.', 'declined'),
            ('Is your budget CAD 900 or CAD 1100?', 'uncertain'),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(_default_classifier(text), expected)

    def test_multiple_prices(self):
        for text, price in [
            ('Previous TikTok quote: USD 700. Updated TikTok fee: USD 550.', 550),
            ('For one TikTok, a USD 75 deposit goes toward the total USD 400.', 400),
            ('The total TikTok fee is USD 400. Deposit is USD 75.', 400),
            ('Your budget is USD 500, but I charge USD 620 for TikTok.', 620),
        ]:
            with self.subTest(text=text):
                self.assertEqual(_default_extractor(text),
                                 dict(amount=price, currency='USD', scope='tiktok_only'))

    def test_abstention(self):
        for text in ['Our budget is CAD 500.', 'Choose one: Reel USD 600 or TikTok USD 400.',
                     'The deposit is USD 90. Final rate to follow.']:
            with self.subTest(text=text):
                self.assertIsNone(_default_extractor(text))
