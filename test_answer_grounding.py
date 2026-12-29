import unittest
from unittest.mock import patch
from src.private_providers import model_answer, ModelQuery

class AnswerGroundingTests(unittest.TestCase):
    def test_partial_retrieval_does_not_assert_absence_from_complete_report(self):
        from src.private_providers import excerpt_scope
        self.assertEqual(excerpt_scope('The annual report does not provide this percentage.'),
                         'The retrieved passages do not provide this percentage.')
        self.assertEqual(excerpt_scope('The provided report does not contain a customer breakdown.'),
                         'The retrieved passages do not contain a customer breakdown.')
        self.assertEqual(excerpt_scope('The report identifies textile manufacturing.'),
                         'The report identifies textile manufacturing.')
        self.assertEqual(excerpt_scope('The annual report does not provide that share. It mentions unrelated promoter receipts.'),
                         'The retrieved passages do not provide that share.')

    def test_annual_report_routes_to_documents_and_missing_source_abstains(self):
        with patch('src.supplier_documents.search_pages',return_value=[]) as retrieve, patch('src.private_providers.requests.Session',side_effect=AssertionError('No unsupported generator fallback')):
            answer=model_answer('unused',ModelQuery(question='Unknown Issuer annual report: what does it manufacture?',summary=''))
        retrieve.assert_called_once()
        self.assertIn('No matching passage',answer)

    def test_component_negation_does_not_reach_generator(self):
        pages=[{'title':'Fiem transcript','url':'https://example.test/filing#page=17',
                'text':'Rajesh Sharma: tail lamp and winkers and mirrors. Not the headlamp. Old model also and new model also.'}]
        with patch('src.supplier_documents.search_pages',return_value=pages), patch('src.private_providers.requests.Session',side_effect=AssertionError('Generator must not override verified fields')):
            answer=model_answer('unused',ModelQuery(question='Summarize Fiem transcript Suzuki Access lamps',summary=''))
        self.assertIn('excludes the headlamp',answer)
        self.assertNotIn('wipers',answer)
        self.assertIn(pages[0]['url'],answer)

    def test_absent_figures_remain_absent(self):
        pages=[{'title':'Endurance transcript','url':'https://example.test/filing#page=15',
                'text':'We do not have the figures now. We are not supplying scooter brakes to HMSI.'}]
        with patch('src.supplier_documents.search_pages',return_value=pages), patch('src.private_providers.requests.Session',side_effect=AssertionError('No invented figures')):
            answer=model_answer('unused',ModelQuery(question='Endurance transcript exact Chetak amount?',summary=''))
        self.assertIn('exact figures were unavailable',answer)

    def test_missing_manufacturer_abstains_with_source_without_generator(self):
        pages=[{'title':'Recall filing','url':'https://example.test/recall#page=2',
                'text':'Component Manufacturer Tier of Supplier: Supplier Type: Other Name: NR Address: NR'}]
        with patch('src.supplier_documents.search_pages',return_value=pages), patch('src.private_providers.requests.Session',side_effect=AssertionError('Missing fields must not reach the generator')):
            answer=model_answer('unused',ModelQuery(question='What does the filing name in the component manufacturer field?',summary=''))
        self.assertIn('do not contain a complete',answer)
        self.assertIn(pages[0]['url'],answer)
