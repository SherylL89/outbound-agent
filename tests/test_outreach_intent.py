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


class TestCampaignReplies(unittest.TestCase):
    """Fictional variations on the formats found during mailbox review."""

    def test_polite_intent(self):
        cases = [
            ('Great idea, but we have decided not to pursue the launch.', 'declined'),
            ("Unfortunately this isn't quite the right fit for us.", 'declined'),
            ('I will pass. Thanks for the invitation.', 'declined'),
            ('我们暂不考虑这个项目。', 'declined'),
            ('请勿再联系。', 'unsubscribe'),
            ('We would be happy to discuss a partnership.', 'interested'),
            ('I am interested. You can reach me on a call if needed.', 'interested'),
            ('Could we schedule a video call next week?', 'meeting_request'),
            ('15k for a Reel and 1k for cross-posting.', 'rates_received'),
            ('Please see our rates here. Link attached.', 'rates_received'),
        ]
        for body, intent in cases:
            with self.subTest(body=body):
                self.assertEqual(_default_classifier(body), intent)

    def test_rate_card_is_not_a_single_offer(self):
        for body in [
            'Rates below:\nReel $7K\nTikTok $8K\nYouTube Short $9K',
            'We could do either of those placements at USD 920.',
            'YouTube Short is 12k and 2k per additional post.',
        ]:
            with self.subTest(body=body):
                self.assertEqual(_default_classifier(body), 'rates_received')
                self.assertIsNone(_default_extractor(body))

    def test_current_quote(self):
        cases = [
            ('USD 4K is below our minimum. Our rate for a Reel is €6.500,50.',
             6500.50, 'EUR', 'reel_only'),
            ('USD 800 is a bit below my rate. I could do USD 990 for TikTok.',
             990, 'USD', 'tiktok_only'),
            ('For YouTube Shorts, my rate is $6K USD. With usage of the final video '
             'for an additional $2K USD, that is $8K USD total.',
             8000, 'USD', 'youtube_short'),
            ('We are looking at 7k for a YouTube\nShort and 1k for each additional post (CAD).',
             7000, 'CAD', 'youtube_short'),
            ('I charge $1.5K for a workshop.\nVon: agency\nDatum: yesterday\nTikTok: EUR 200',
             1500, 'USD', None),
        ]
        for body, amount, code, scope in cases:
            with self.subTest(body=body):
                self.assertEqual(_default_extractor(body), dict(amount=amount, currency=code, scope=scope))

    def test_amount_formats(self):
        from extractor import parse_all_amounts
        self.assertEqual(parse_all_amounts('$25K, €2,5k, 14.000€, £1,200.50, $130 CAD'),
                         [(25000, 'USD'), (2500, 'EUR'), (14000, 'EUR'),
                          (1200.50, 'GBP'), (130, 'CAD')])
