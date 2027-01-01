import unittest
from unittest.mock import patch
from src.document_facts import business_answer
from src.private_providers import ModelQuery,model_answer


class BusinessDeclarationTests(unittest.TestCase):
    def page(self,text,issuer='Example'):
        return {'title':issuer+' FY2025-26 annual report','issuer':issuer,'issuer_aliases':[issuer],
                'url':'https://issuer.test/report.pdf#page=12','text':text}

    def test_core_business_preserves_material_and_every_product(self):
        page=self.page('Since its foundation, the production of PET packaging in the form of preforms and bottles has been the core business of Example.')
        answer=business_answer('Example annual report: what packaging products form its core business?',[page])
        for word in ['PET','preforms','bottles',page['url']]:self.assertIn(word,answer)

    def test_generic_declared_activity_preserves_last_list_item_and_qualifier(self):
        page=self.page('The Company is primarily engaged in Manufacturing of Fishing Nets, Agri nets, Ropes and Twine.','Another Issuer')
        answer=business_answer('Another Issuer annual report: which products does it manufacture?',[page])
        for word in ['primarily','Fishing Nets','Agri nets','Ropes','Twine']:self.assertIn(word,answer)

    def test_other_issuer_ambiguous_fields_and_incomplete_clauses_defer(self):
        question='Example annual report: which products does it manufacture?'
        self.assertIsNone(business_answer(question,[self.page('The Company is engaged in manufacturing lamps.','Different')]))
        self.assertIsNone(business_answer(question,[self.page('The Company is engaged in manufacturing lamps')]))
        self.assertIsNone(business_answer(question,[self.page('The Company is engaged in manufacturing lamps. The Company is engaged in financing activities.')]))

    def test_subsidiary_and_customer_questions_are_not_parent_business_facts(self):
        page=self.page('Its subsidiary Company is engaged in manufacturing valves.')
        self.assertIsNone(business_answer('Example annual report: which products does it manufacture?',[page]))
        self.assertIsNone(business_answer('Example annual report: what percentage of product sales goes to Apple?',[self.page('The Company is engaged in manufacturing valves.')]))

    def test_negated_exclusion_in_activity_is_preserved(self):
        page=self.page('The Company is engaged in manufacturing pumps but not valves.')
        self.assertIn('but not valves',business_answer('Example annual report: what does it manufacture?',[page]))

    def test_complete_declaration_answer_does_not_depend_on_generator(self):
        page=self.page('The Company is engaged in manufacturing lenses, mirrors and lamps.')
        with patch('src.supplier_documents.search_pages',return_value=[page]),patch('src.private_providers.requests.Session',side_effect=AssertionError('Explicit fields should remain complete')):
            answer=model_answer('unused',ModelQuery(question='Example annual report: which products does it manufacture?',summary=''))
        self.assertIn('lenses, mirrors and lamps',answer)

    def test_proposed_expansion_is_not_answered_with_current_activity(self):
        page=self.page('The Company is engaged in manufacturing lenses.')
        for question in ['Example annual report: what business expansion is proposed?',
                         'Example annual report: which products does the solar resolution approve?']:
            self.assertIsNone(business_answer(question,[page]))

    def test_yes_no_business_contrast_is_not_an_affirmative_declaration(self):
        page=self.page('The Company is engaged in manufacturing optical lenses.')
        self.assertIsNone(business_answer("Example annual report: does it describe accounting consultancy as the company's business?",[page]))

    def test_business_contrast_retrieves_business_not_software_accounting(self):
        import json,tempfile
        from pathlib import Path
        from src import supplier_documents as docs
        declaration=self.page('The Company is engaged in manufacturing optical lenses.')
        accounting=self.page('Software consultancy business costs and software purchases are accounted for as intangible assets and amortized over useful life.')
        accounting['url']='https://issuer.test/report.pdf#page=20'
        with tempfile.TemporaryDirectory()as folder:
            index=Path(folder)/'index.json';index.write_text(json.dumps([declaration,accounting]))
            docs.load_index.cache_clear()
            try:
                with patch.object(docs,'INDEX',index),patch.object(docs,'_embedding_backend',return_value=None):
                    hits=docs.search_pages("Example annual report: does it describe software consultancy as the company's business?",limit=1)
                self.assertEqual(hits[0]['url'],declaration['url'])
            finally:docs.load_index.cache_clear()
