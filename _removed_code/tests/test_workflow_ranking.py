"""Native sibling suitability ranking; fixtures never count as inference."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('ranking_helper_test', ROOT / 'skills/ctt/decisions/decision_call.py')
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)

OPTIONS = {'research': 'Assess evidence and write a grounded report.',
           'build-app': 'Design, build, test and deliver an application.',
           'general': 'Compose a complete plan from available nodes.'}


class ScoreTransport:
    def __init__(self, levels=None, malformed=None):
        self.levels = levels or {'research': 1, 'build-app': 3, 'general': 0}
        self.malformed = malformed
        self.calls = []

    def __call__(self, body):
        self.calls.append(body)
        answers = {}
        for qid, question in body['questions'].items():
            candidate = next(k for k in OPTIONS if ('Candidate ' + k + ':') in question['instructions'])
            levels = question['criteria']
            n = self.levels[candidate]
            probabilities = {str(i): float(i == n) for i in range(len(levels))}
            answers[qid] = {'type': 'score', 'score': float(n), 'confidence': 1.0,
                            'probabilities': probabilities,
                            'legend': {str(i): v for i, v in enumerate(levels)}}
        if self.malformed:
            self.malformed(answers)
        return {'answers': answers, 'usage': {'total_output_tokens': 0}}


class RankingContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.env = patch.dict(os.environ, {'HERMES_HOME': self.tmp.name})
        self.env.start()
        self.addCleanup(self.env.stop)

    def require_ranker(self):
        self.assertTrue(callable(getattr(dec, 'rank_options', None)),
                        'Missing native score ranking, not a single-choice vote')
        return dec.rank_options

    def test_one_request_scores_every_sibling_without_selection(self):
        rank = self.require_ranker()
        fixture = ScoreTransport()
        out = rank(OPTIONS, {'domain': 'app-development', 'tier': 'standard'}, transport=fixture)
        self.assertTrue(out['ok'])
        self.assertEqual([x['id'] for x in out['ranking']], ['build-app', 'research', 'general'])
        self.assertFalse(out['selected'])
        self.assertEqual(len(fixture.calls), 1)
        self.assertEqual(len(fixture.calls[0]['questions']), len(OPTIONS))
        self.assertTrue(all(q['type'] == 'score' for q in fixture.calls[0]['questions'].values()))
        self.assertFalse(out['real_inference'])
        self.assertTrue(out['test_mode'])
        self.assertFalse(out['receipt']['inference_succeeded'])
        self.assertNotIn('decision', out)

    def test_ties_preserve_catalog_order_and_all_low_are_not_a_veto(self):
        rank = self.require_ranker()
        fixture = ScoreTransport({k: 0 for k in OPTIONS})
        out = rank(OPTIONS, {'domain': 'general'}, transport=fixture)
        self.assertTrue(out['ok'])
        self.assertEqual([x['id'] for x in out['ranking']], list(OPTIONS))
        self.assertEqual([x['score'] for x in out['ranking']], [0.0] * len(OPTIONS))
        self.assertFalse(out['selected'])
        self.assertTrue(out['can_continue'])

    def test_confidence_does_not_replace_suitability_score(self):
        rank = self.require_ranker()
        def soften(answers):
            for answer in answers.values():
                if answer['score'] == 3.0:
                    answer['probabilities'] = {'0': 0.0, '1': 0.0, '2': 0.5, '3': 0.0, '4': 0.5}
                    answer['confidence'] = 0.5
        out = rank(OPTIONS, {}, transport=ScoreTransport(malformed=soften))
        self.assertTrue(out['ok'])
        self.assertEqual(out['ranking'][0]['id'], 'build-app')
        self.assertEqual(out['ranking'][0]['score'], 3.0)
        self.assertEqual(out['ranking'][0]['confidence'], 0.5)
        self.assertTrue(out['can_continue'])

    def test_malformed_answers_return_unranked_continuation(self):
        rank = self.require_ranker()
        def first(answers): return next(iter(answers.values()))
        mutations = [lambda a: a.pop(next(iter(a))),
                     lambda a: a.update(extra=first(a)),
                     lambda a: first(a).update(score=True),
                     lambda a: first(a).update(score=float('nan')),
                     lambda a: first(a).update(score=99),
                     lambda a: first(a).update(confidence=False),
                     lambda a: first(a).update(type='choice'),
                     lambda a: first(a).update(legend={'0': 'invented'}),
                     lambda a: first(a).update(probabilities={'0': 0.1})]
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                out = rank(OPTIONS, {}, transport=ScoreTransport(malformed=mutate))
                self.assertFalse(out['ok'])
                self.assertTrue(out['can_continue'])
                self.assertFalse(out['selected'])
                self.assertEqual([x['id'] for x in out['ranking']], list(OPTIONS))
                self.assertTrue(all(x['score'] is None for x in out['ranking']))

    def test_private_goal_is_omitted_and_summary_secret_refused_before_transport(self):
        rank = self.require_ranker()
        fixture = ScoreTransport()
        out = rank(OPTIONS, {'goal': 'PRIVATE RAW REQUEST', 'domain': 'general'}, transport=fixture)
        self.assertNotIn('PRIVATE RAW REQUEST', json.dumps(fixture.calls))
        secret = 'sk-' + 'notarealkey' * 4
        bad = dict(OPTIONS, general=secret)
        fixture.calls.clear()
        out = rank(bad, {}, transport=fixture)
        self.assertFalse(out['ok'])
        self.assertTrue(out['can_continue'])
        self.assertEqual(fixture.calls, [])
        self.assertNotIn(secret, json.dumps(out))

    def test_private_material_variants_are_refused_case_insensitively(self):
        rank = self.require_ranker()
        fixture = ScoreTransport()
        for leak in ('[AUTH.JSON]', '[ID_RSA.pub]', '/etc/report-notes',
                     '/var/tmp/report', '\\\\server\\share\\key',
                     'xauth.json', 'my_id_rsa.pub', '.ENV'):
            out = rank(dict(OPTIONS, general=leak), {}, transport=fixture)
            self.assertFalse(out['ok'], leak)
            self.assertTrue(out['can_continue'], leak)
            self.assertEqual(fixture.calls, [], leak)
            self.assertNotIn(leak, json.dumps(out))
        for benign in ('Environment setup notes', 'dotenv is a library', '24/7 monitoring'):
            out = rank(dict(OPTIONS, general=benign), {}, transport=fixture)
            self.assertTrue(out['ok'], (benign, out.get('error')))
            fixture.calls.clear()

    def test_private_material_filenames_are_refused_before_transport(self):
        rank = self.require_ranker()
        fixture = ScoreTransport()
        for leak in ('Ref auth.json here', 'see .env_production', 'credentials.json',
                     'id_rsa', 'C:/Users/x', '~/secret'):
            bad = dict(OPTIONS, general=leak)
            out = rank(bad, {}, transport=fixture)
            self.assertFalse(out['ok'], leak)
            self.assertTrue(out['can_continue'], leak)
            self.assertEqual(fixture.calls, [], leak)
            self.assertNotIn(leak, json.dumps(out))
        out = rank(dict(OPTIONS, general='Environment setup notes for the report.'), {},
                   transport=fixture)
        self.assertTrue(out['ok'], out.get('error'))
        self.assertEqual(len(fixture.calls), 1)

    def test_singleton_is_only_advice_without_inference(self):
        rank = self.require_ranker()
        fixture = ScoreTransport()
        out = rank({'general': OPTIONS['general']}, {}, transport=fixture)
        self.assertTrue(out['ok'])
        self.assertFalse(out['selected'])
        self.assertFalse(out['real_inference'])
        self.assertIsNone(out['ranking'][0]['score'])
        self.assertEqual(fixture.calls, [])

    def test_missing_credential_retains_unranked_list(self):
        rank = self.require_ranker()
        with patch.object(dec, 'load_env', return_value={}):
            out = rank(OPTIONS, {})
        self.assertFalse(out['ok'])
        self.assertFalse(out['network_called'])
        self.assertTrue(out['can_continue'])
        self.assertEqual([x['id'] for x in out['ranking']], list(OPTIONS))


if __name__ == '__main__':
    unittest.main()
