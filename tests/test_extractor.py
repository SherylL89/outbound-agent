"""Tests for PricingExtract validation, tracker bridge, and rule-based parsing."""
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from extractor import (
    PricingExtract, validate_extract, extract_to_tracker_row,
    parse_amount, parse_all_amounts, detect_scope, rule_based_extract,
)


class TestPricingExtract(unittest.TestCase):

    def _valid(self, **overrides):
        defaults = dict(
            creator_id='C-001', scope='reel_tiktok_bundle', amount=5000.0,
            currency='USD', rate_basis='per_package',
            raw_evidence='My rate is $5,000 for a reel + tiktok bundle.',
            confidence=0.95,
        )
        defaults.update(overrides)
        return PricingExtract(**defaults)

    def test_valid_extract_passes(self):
        self.assertEqual(validate_extract(self._valid()), [])

    def test_invalid_scope(self):
        errors = validate_extract(self._valid(scope='random_scope'))
        self.assertTrue(any('scope' in e.lower() for e in errors))

    def test_invalid_currency(self):
        errors = validate_extract(self._valid(currency='XYZ'))
        self.assertTrue(any('currency' in e.lower() for e in errors))

    def test_invalid_amount_zero(self):
        errors = validate_extract(self._valid(amount=0))
        self.assertTrue(any('amount' in e.lower() for e in errors))

    def test_invalid_amount_negative(self):
        errors = validate_extract(self._valid(amount=-100))
        self.assertTrue(any('amount' in e.lower() for e in errors))

    def test_invalid_confidence(self):
        errors = validate_extract(self._valid(confidence=1.5))
        self.assertTrue(any('confidence' in e.lower() for e in errors))

    def test_missing_evidence(self):
        errors = validate_extract(self._valid(raw_evidence='   '))
        self.assertTrue(any('evidence' in e.lower() for e in errors))

    def test_negative_platform_quote(self):
        errors = validate_extract(self._valid(ig_reel_quote=-500))
        self.assertTrue(any('ig_reel' in e.lower() for e in errors))


class TestTrackerBridge(unittest.TestCase):

    def test_basic_conversion(self):
        ext = PricingExtract(
            creator_id='C-001', scope='reel_tiktok_bundle', amount=5000.0,
            currency='USD', rate_basis='per_package',
            raw_evidence='$5,000', confidence=0.95,
        )
        row = extract_to_tracker_row(ext, 'PKG-001')
        self.assertEqual(row['package_id'], 'PKG-001')
        self.assertEqual(row['creator_id'], 'C-001')
        self.assertEqual(row['scope'], 'reel tiktok bundle')
        self.assertEqual(row['internal_price'], 5000.0)
        self.assertEqual(row['internal_currency'], 'USD')
        self.assertEqual(row['rate_status'], 'quoted')

    def test_low_confidence_unconfirmed(self):
        ext = PricingExtract(
            creator_id='C-001', scope='reel_only', amount=3000.0,
            currency='EUR', rate_basis='per_post',
            raw_evidence='maybe 3000', confidence=0.60,
        )
        row = extract_to_tracker_row(ext, 'PKG-002')
        self.assertEqual(row['rate_status'], 'unconfirmed')

    def test_optional_fields_omitted(self):
        ext = PricingExtract(
            creator_id='C-001', scope='reel_only', amount=1000.0,
            currency='USD', rate_basis='per_post',
            raw_evidence='$1,000', confidence=0.90,
        )
        row = extract_to_tracker_row(ext, 'PKG-003')
        self.assertNotIn('ig_reel_quote', row)
        self.assertNotIn('tiktok_quote', row)

    def test_platform_quotes_included(self):
        ext = PricingExtract(
            creator_id='C-001', scope='reel_tiktok_bundle', amount=5000.0,
            currency='USD', rate_basis='per_platform',
            raw_evidence='rates', confidence=0.90,
            ig_reel_quote=3000.0, tiktok_quote=2000.0,
        )
        row = extract_to_tracker_row(ext, 'PKG-004')
        self.assertEqual(row['ig_reel_quote'], 3000.0)
        self.assertEqual(row['tiktok_quote'], 2000.0)


class TestParseAmount(unittest.TestCase):

    def test_dollar_sign(self):
        self.assertEqual(parse_amount('My rate is $5,000'), (5000.0, 'USD'))

    def test_euro_sign(self):
        self.assertEqual(parse_amount('€3,500 for the package'), (3500.0, 'EUR'))

    def test_pound_sign(self):
        self.assertEqual(parse_amount('£7,800'), (7800.0, 'GBP'))

    def test_currency_code_before(self):
        self.assertEqual(parse_amount('USD 9,450'), (9450.0, 'USD'))

    def test_currency_code_after(self):
        self.assertEqual(parse_amount('20,000 USD'), (20000.0, 'USD'))

    def test_eur_code(self):
        self.assertEqual(parse_amount('EUR 1,000'), (1000.0, 'EUR'))

    def test_no_match(self):
        self.assertIsNone(parse_amount('I would love to collaborate'))

    def test_decimal(self):
        self.assertEqual(parse_amount('$2,500.50'), (2500.50, 'USD'))

    def test_no_comma(self):
        self.assertEqual(parse_amount('$3000'), (3000.0, 'USD'))


class TestParseAllAmounts(unittest.TestCase):

    def test_multiple_amounts(self):
        text = 'IG Reel: $6,000\nTikTok: $2,500\nYT: $12,000'
        result = parse_all_amounts(text)
        self.assertEqual(len(result), 3)
        amounts = [a for a, _ in result]
        self.assertIn(6000.0, amounts)
        self.assertIn(2500.0, amounts)
        self.assertIn(12000.0, amounts)

    def test_mixed_currencies(self):
        text = '$5,000 and EUR 3,000'
        result = parse_all_amounts(text)
        self.assertEqual(len(result), 2)


class TestDetectScope(unittest.TestCase):

    def test_reel_tiktok_bundle(self):
        self.assertEqual(detect_scope('one Reel + TikTok video'), 'reel_tiktok_bundle')

    def test_youtube_integration(self):
        self.assertEqual(detect_scope('a YouTube integration video'), 'youtube_integration')

    def test_youtube_dedicated(self):
        self.assertEqual(detect_scope('one dedicated YouTube video'), 'youtube_dedicated')

    def test_no_match(self):
        self.assertIsNone(detect_scope('I would love to work together'))


class TestRuleBasedExtract(unittest.TestCase):

    def test_simple_quote(self):
        text = 'My rate for a reel + tiktok bundle is $5,000. Includes 1 revision.'
        result = rule_based_extract(text, 'C-001')
        self.assertIsNotNone(result)
        self.assertEqual(result.amount, 5000.0)
        self.assertEqual(result.currency, 'USD')
        self.assertEqual(result.scope, 'reel_tiktok_bundle')
        self.assertEqual(result.revisions_included, 1)

    def test_no_amount(self):
        result = rule_based_extract('I am interested, please send the brief.', 'C-001')
        self.assertIsNone(result)

    def test_primary_quote_before_attachment(self):
        text = "My rate for a YT short is EUR 1,400.\n\nIG Reel: EUR 900\nTikTok: EUR 500"
        result = rule_based_extract(text, 'C-001')
        self.assertEqual((result.amount, result.currency, result.scope),
                         (1400, 'EUR', 'youtube_short'))
        self.assertEqual(detect_scope('Reel + TikTok + YT integration'), 'reel_tiktok_yt_bundle')

    def test_rate_card(self):
        text = 'IG Reel: USD 6,000\nTikTok: USD 2,500\nYT Integration: USD 12,000'
        result = rule_based_extract(text, 'C-001')
        self.assertIsNotNone(result)
        self.assertEqual(result.ig_reel_quote, 6000.0)
        self.assertEqual(result.tiktok_quote, 2500.0)
        self.assertEqual(result.youtube_quote, 12000.0)
        self.assertEqual(result.rate_basis, 'per_platform')


if __name__ == '__main__':
    unittest.main()
