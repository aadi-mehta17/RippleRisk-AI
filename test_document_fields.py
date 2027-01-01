import unittest
from unittest.mock import patch
from src.document_fields import cin_answer, draft_completion_answer, cin_field_priority, proposal_fields_answer, future_market_price_answer, industry_field_answer, technology_absorption_answer


class DocumentFieldTests(unittest.TestCase):
    def test_guaranteed_market_returns_are_not_historical_issue_figures(self):
        page=self.page('Shares were issued at Rs.22.', 'Example Issuer FY2025-26 annual report')
        for question in ['What stock-market return is guaranteed in 2028?', 'What share return will be earned next year?']:
            self.assertIn('do not establish',future_market_price_answer(question,[page]))
        for question in ['What historical stock return did the report disclose?', 'When was the annual return filed?']:
            self.assertIsNone(future_market_price_answer(question,[page]))

    def page(self, text, title='Example Issuer draft letter of offer'):
        return {'text':text,'title':title,'url':'https://issuer.test/report.pdf#page=8',
                'issuer_aliases':['Example Issuer']}

    def test_printed_cin_preserved_with_nonverification_qualifier(self):
        p=self.page('The CIN of the Target Company is L12345MH2001PLC123456.')
        answer=cin_answer('Example Issuer filing: what is the target company CIN?',[p])
        for value in ['L12345MH2001PLC123456','does not independently verify',p['url']]:self.assertIn(value,answer)

    def test_future_market_price_never_reuses_issue_price(self):
        p=self.page('Shares were issued at Rs. 37 in a preferential allotment.','Example Issuer FY2025-26 annual report')
        for q in ['Example Issuer annual report: what stock price is guaranteed on 31 March 2028?',
                  'Example Issuer annual report: what is the share price in 2028?',
                  'Example Issuer annual report: predict the stock price next month.']:
            answer=future_market_price_answer(q,[p])
            self.assertIn('do not establish',answer)
            self.assertNotIn('37',answer)

    def test_historical_issue_price_and_report_year_are_not_future_prices(self):
        p=self.page('Shares were issued at Rs. 37.','Example Issuer FY2025-26 annual report')
        self.assertIsNone(future_market_price_answer('What stock price was reported in 2026?',[p]))
        self.assertIsNone(future_market_price_answer('What issue price does the proposed allotment specify?',[p]))
        self.assertIsNone(future_market_price_answer('What stock price is guaranteed in 2028?',[]))

    def test_complete_industry_field_preserves_every_product(self):
        p=self.page('Nature of industry: The company engaged in manufacturing lenses and coated mirrors.','Example Issuer annual report')
        answer=industry_field_answer('Example Issuer annual report: what does nature-of-industry say it manufactures?',[p])
        self.assertIn('manufacturing lenses and coated mirrors',answer)
        self.assertIsNone(industry_field_answer('Another Issuer nature-of-industry?',[p]))
        self.assertIsNone(industry_field_answer('Example Issuer nature-of-industry?',[self.page('Nature of industry: The company engaged in manufacturing lenses','Example Issuer annual report')]))

    def test_technology_field_keeps_both_explicit_qualifications(self):
        question='Example Issuer annual report: does the technology-absorption note use indigenous or foreign technology?'
        p=self.page('The entire method is indigenous and no foreign technology is involved.','Example Issuer annual report')
        answer=technology_absorption_answer(question,[p])
        self.assertIn('indigenous and no foreign technology',answer)
        self.assertIsNone(technology_absorption_answer(question,[self.page('The method is indigenous.','Example Issuer annual report')]))
        self.assertIsNone(technology_absorption_answer(question.replace('Example Issuer','Another'),[p]))

    def test_future_price_router_never_asks_model_to_guess(self):
        from src.private_providers import ModelQuery,model_answer
        p=self.page('Preferential issue price Rs. 37.','Example Issuer FY2025-26 annual report')
        with patch('src.supplier_documents.search_pages',return_value=[p]),patch('src.private_providers.requests.Session',side_effect=AssertionError('No price guessing')):
            answer=model_answer('unused',ModelQuery(question='Example Issuer annual report: what share price is guaranteed in 2028?',summary=''))
        self.assertIn('do not establish',answer)

    def test_compound_proposal_answer_retains_both_explicit_unknowns(self):
        p=self.page('The identity of the purchaser(s) is not ascertainable. The Company has not entered into any definitive agreement.')
        answer=proposal_fields_answer('Is a buyer identified and has a definitive agreement been executed?',[p])
        for term in ['purchaser identity is not ascertainable','no definitive sale agreement','As of','not verification']:
            self.assertIn(term,answer)

    def test_no_agreement_does_not_imply_no_identified_buyer(self):
        p=self.page('A buyer has been identified. The Company has not entered into any definitive agreement.')
        self.assertIsNone(proposal_fields_answer('Is a buyer identified and has an agreement been executed?',[p]))

    def test_invalid_number_and_conflicting_codes_abstain(self):
        for text in ['CIN is 11111111111111111111.', 'CIN: L12345MH2001PLC123456. CIN: U54321DL2002PTC654321.']:
            self.assertIn('do not establish',cin_answer('Example Issuer filing CIN?',[self.page(text)]))

    def test_explicit_target_field_preferred_over_other_party(self):
        p=self.page('CIN: U54321DL2002PTC654321. The CIN of the Target Company is L12345MH2001PLC123456.')
        answer=cin_answer('Example Issuer filing: target company CIN?',[p])
        self.assertIn('L12345MH2001PLC123456',answer);self.assertNotIn('U54321DL2002PTC654321',answer)

    def test_other_issuer_and_other_identifier_are_not_cin_fields(self):
        p=self.page('CIN: L12345MH2001PLC123456.')
        self.assertIsNone(cin_answer('Another Issuer filing CIN?',[p]))
        self.assertIsNone(cin_answer('Example Issuer filing ISIN?',[p]))

    def test_no_approvals_is_not_completion_or_noncompletion(self):
        p=self.page('No statutory approvals are required to complete the underlying transaction.')
        answer=draft_completion_answer('Does this draft prove the acquisition has already completed?',[p])
        self.assertIn('do not establish',answer)
        self.assertNotIn('has not completed',answer)

    def test_completed_disclosure_and_other_topics_defer(self):
        question='Does this filing confirm the acquisition has already completed?'
        self.assertIsNone(draft_completion_answer(question,[self.page('The acquisition has been completed on 1 May 2026.')]))
        self.assertIsNone(draft_completion_answer(question,[self.page('Approval pending.','Completion announcement')]))
        self.assertIsNone(draft_completion_answer('What is the offer price?',[self.page('Draft terms.')]))

    def test_literal_router_never_needs_model_for_exact_cin(self):
        from src.private_providers import ModelQuery,model_answer
        p=self.page('CIN: U54321DL2002PTC654321.')
        with patch('src.supplier_documents.search_pages',return_value=[p]),patch('src.private_providers.requests.Session',side_effect=AssertionError('Literal field must not be generated')):
            answer=model_answer('unused',ModelQuery(question='Example Issuer filing CIN?',summary=''))
        self.assertIn('U54321DL2002PTC654321',answer)

    def test_cin_priority_requires_complete_field_and_correct_question(self):
        complete='The CIN of the Target Company is L12345MH2001PLC123456.'
        self.assertEqual(cin_field_priority('Target company CIN?',complete),2)
        self.assertEqual(cin_field_priority('What is its business?',complete),0)
        self.assertEqual(cin_field_priority('Target company CIN?','The CIN of the Target Company is'),0)

    def test_retrieval_keeps_complete_field_over_same_page_overlap(self):
        import json,tempfile
        from pathlib import Path
        from src import supplier_documents as docs
        incomplete=self.page(('Example Issuer target company CIN printed corporate identification number. '*30))
        complete=self.page('The CIN of the Target Company is L12345MH2001PLC123456. This source field is printed in the corporate background section.')
        wrong=self.page('CIN: U54321DL2002PTC654321.');wrong['issuer_aliases']=['Different Issuer'];wrong['title']='Different Issuer draft offer'
        with tempfile.TemporaryDirectory()as td:
            path=Path(td)/'index.json';path.write_text(json.dumps([incomplete,complete,wrong]),encoding='utf-8')
            docs.load_index.cache_clear()
            try:
                with patch.object(docs,'INDEX',path),patch.object(docs,'_embedding_backend',return_value=None):
                    hits=docs.search_pages('Example Issuer filing: target company CIN?',limit=1)
                self.assertEqual(len(hits),1)
                self.assertIn('L12345MH2001PLC123456',hits[0]['text'])
                self.assertEqual(hits[0]['retrieval_evidence'],'complete scoped literal CIN field')
            finally:docs.load_index.cache_clear()
