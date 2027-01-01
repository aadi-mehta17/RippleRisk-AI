import unittest
from scripts.evaluate_issuer_rag import evaluation_base, source_key


class IssuerEvaluationScopeTests(unittest.TestCase):
    def test_rebuilt_source_removes_www_variant_and_stale_review_metadata(self):
        old = {'url':'https://issuer.test/report.pdf#page=1', 'disclosure_review':{'old':True}}
        kept = {'url':'https://other.test/approved.pdf#page=2'}
        private = {'url':'https://unregistered.test/private.pdf#page=3'}
        result = evaluation_base([old, kept, private],
            [{'url':'https://www.issuer.test/report.pdf'}],
            ['https://issuer.test/report.pdf', 'https://other.test/approved.pdf'])
        self.assertEqual(result, [kept])

    def test_distinct_periods_queries_and_protocols_are_not_collapsed(self):
        a = 'https://www.issuer.test/report-2025.pdf?version=1#page=2'
        self.assertEqual(source_key(a), 'https://issuer.test/report-2025.pdf?version=1')
        for other in ['https://issuer.test/report-2026.pdf?version=1',
                      'https://issuer.test/report-2025.pdf?version=2',
                      'http://issuer.test/report-2025.pdf?version=1']:
            self.assertNotEqual(source_key(a), source_key(other))
