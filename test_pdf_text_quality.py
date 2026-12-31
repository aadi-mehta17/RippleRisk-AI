import io, unittest, importlib.util
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from PIL import Image
from src.filing_ingestion import extract_pdf, searchable_pages


@unittest.skipUnless(importlib.util.find_spec('pypdf'), 'Optional PDF extraction dependency unavailable')
class NativeImageReviewTests(unittest.TestCase):
    def payload(self, image_box=(0,0,500,600), long_text=False):
        data=io.BytesIO();canvas=Canvas(data,pagesize=(500,650))
        canvas.drawImage(ImageReader(Image.new('RGB',(200,250),'white')), *image_box)
        text='This report has a native header only. The body is a scanned page with a table and amounts in an image.'
        if long_text:text += ' Complete native disclosure with substantial selectable evidence.'*5
        canvas.drawString(10,625,text);canvas.showPage();canvas.save()
        return data.getvalue()

    def test_full_scan_with_selectable_header_is_reviewed_and_not_searchable(self):
        result=extract_pdf(self.payload())
        self.assertEqual(result['status'],'partial_text')
        self.assertTrue(result['review_required'])
        self.assertEqual(result['image_review_pages'],[1])
        self.assertEqual(searchable_pages(result),[])

    def test_small_placed_logo_does_not_hide_otherwise_native_text(self):
        result=extract_pdf(self.payload((10,10,50,40)))
        self.assertEqual(result['status'],'text_extracted')
        self.assertFalse(result['review_required'])
        self.assertTrue(searchable_pages(result))

    def test_substantial_native_text_is_not_classified_from_image_size_alone(self):
        result=extract_pdf(self.payload(long_text=True))
        self.assertEqual(result['image_review_pages'],[])
        self.assertEqual(result['status'],'text_extracted')
