"""Tests for eval_runner: scoring, thresholds, and CLI gating."""
import json
import tempfile
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval_runner import (
    load_jsonl, score_classification, score_extraction, run_eval, EvalExample,
)


class TestLoadJsonl(unittest.TestCase):

    def test_load_valid(self):
        with tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False) as f:
            f.write(json.dumps({'input': 'hello', 'expected': {'label': 'interested'}}) + '\n')
            f.write(json.dumps({'id': 'ex2', 'input': 'bye', 'expected': {'label': 'declined'}, 'tags': ['short']}) + '\n')
            path = Path(f.name)
        examples = load_jsonl(path)
        self.assertEqual(len(examples), 2)
        self.assertEqual(examples[1].id, 'ex2')
        self.assertEqual(examples[1].tags, ['short'])
        path.unlink()

    def test_empty_lines_skipped(self):
        with tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False) as f:
            f.write('\n')
            f.write(json.dumps({'input': 'x', 'expected': {'label': 'a'}}) + '\n')
            f.write('\n')
            path = Path(f.name)
        self.assertEqual(len(load_jsonl(path)), 1)
        path.unlink()


class TestScoreClassification(unittest.TestCase):

    def _examples(self):
        return [
            EvalExample('1', 'rate is $5000', {'label': 'rates'}, ['pricing']),
            EvalExample('2', 'interested', {'label': 'interested'}, ['positive']),
            EvalExample('3', 'no thanks', {'label': 'declined'}, ['negative']),
        ]

    def test_perfect_classifier(self):
        examples = self._examples()
        result = score_classification(
            examples,
            lambda text: {'rate is $5000': 'rates', 'interested': 'interested', 'no thanks': 'declined'}[text],
        )
        self.assertEqual(result.pass_rate, 1.0)
        self.assertEqual(result.correct, 3)
        self.assertEqual(result.failures, [])

    def test_bad_classifier(self):
        result = score_classification(self._examples(), lambda text: 'wrong')
        self.assertEqual(result.pass_rate, 0.0)
        self.assertEqual(len(result.failures), 3)

    def test_by_tag_breakdown(self):
        result = score_classification(
            self._examples(),
            lambda text: 'rates' if '$' in text else 'wrong',
        )
        self.assertEqual(result.by_tag['pricing']['correct'], 1)
        self.assertEqual(result.by_tag['positive']['correct'], 0)

    def test_empty_examples(self):
        result = score_classification([], lambda text: 'x')
        self.assertEqual(result.total, 0)
        self.assertEqual(result.pass_rate, 0)


class TestScoreExtraction(unittest.TestCase):

    def test_exact_match(self):
        examples = [
            EvalExample('1', '$5,000', {'amount': 5000.0, 'currency': 'USD'}, []),
        ]
        result = score_extraction(
            examples,
            lambda text: {'amount': 5000.0, 'currency': 'USD'},
        )
        self.assertEqual(result.pass_rate, 1.0)

    def test_within_tolerance(self):
        examples = [
            EvalExample('1', '$5,000', {'amount': 5000.0, 'currency': 'USD'}, []),
        ]
        result = score_extraction(
            examples,
            lambda text: {'amount': 5100.0, 'currency': 'USD'},  # 2% off
            amount_tolerance=0.05,
        )
        self.assertEqual(result.pass_rate, 1.0)

    def test_outside_tolerance(self):
        examples = [
            EvalExample('1', '$5,000', {'amount': 5000.0, 'currency': 'USD'}, []),
        ]
        result = score_extraction(
            examples,
            lambda text: {'amount': 6000.0, 'currency': 'USD'},  # 20% off
        )
        self.assertEqual(result.pass_rate, 0.0)

    def test_wrong_currency(self):
        examples = [
            EvalExample('1', '$5,000', {'amount': 5000.0, 'currency': 'USD'}, []),
        ]
        result = score_extraction(
            examples,
            lambda text: {'amount': 5000.0, 'currency': 'EUR'},
        )
        self.assertEqual(result.pass_rate, 0.0)

    def test_null_expected_null_predicted(self):
        examples = [
            EvalExample('1', 'no price here', {'amount': None}, []),
        ]
        result = score_extraction(examples, lambda text: None)
        self.assertEqual(result.pass_rate, 1.0)

    def test_null_mismatch(self):
        examples = [
            EvalExample('1', '$5,000', {'amount': 5000.0, 'currency': 'USD'}, []),
        ]
        result = score_extraction(examples, lambda text: None)
        self.assertEqual(result.pass_rate, 0.0)


class TestRunEval(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_classification_pass(self):
        (self.dir / 'classification.jsonl').write_text(
            json.dumps({'input': 'rate $5000', 'expected': {'label': 'rates'}}) + '\n'
        )
        report = run_eval(
            self.dir,
            classifier=lambda t: 'rates',
            thresholds={'classification': 0.80},
        )
        self.assertTrue(report.passed)

    def test_classification_fail(self):
        (self.dir / 'classification.jsonl').write_text(
            json.dumps({'input': 'rate $5000', 'expected': {'label': 'rates'}}) + '\n'
        )
        report = run_eval(
            self.dir,
            classifier=lambda t: 'wrong',
            thresholds={'classification': 0.80},
        )
        self.assertFalse(report.passed)

    def test_empty_dir(self):
        report = run_eval(self.dir)
        self.assertTrue(report.passed)

    def test_nonexistent_dir(self):
        report = run_eval(self.dir / 'nope')
        self.assertTrue(report.passed)

    def test_extraction_track(self):
        (self.dir / 'extraction.jsonl').write_text(
            json.dumps({'input': '$5,000', 'expected': {'amount': 5000.0, 'currency': 'USD'}}) + '\n'
        )
        report = run_eval(
            self.dir,
            extractor=lambda t: {'amount': 5000.0, 'currency': 'USD'},
            thresholds={'extraction': 0.70},
        )
        self.assertTrue(report.passed)

    def test_mixed_tracks(self):
        (self.dir / 'classification.jsonl').write_text(
            json.dumps({'input': 'interested', 'expected': {'label': 'interested'}}) + '\n'
        )
        (self.dir / 'extraction.jsonl').write_text(
            json.dumps({'input': '$5,000', 'expected': {'amount': 5000.0, 'currency': 'USD'}}) + '\n'
        )
        report = run_eval(
            self.dir,
            classifier=lambda t: 'interested',
            extractor=lambda t: {'amount': 5000.0, 'currency': 'USD'},
            thresholds={'classification': 0.80, 'extraction': 0.70},
        )
        self.assertTrue(report.passed)
        self.assertEqual(len(report.results), 2)


if __name__ == '__main__':
    unittest.main()
