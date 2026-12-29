import unittest
from src.recall_fields import component_manufacturers


class RecallFieldTests(unittest.TestCase):
    def test_multiline_and_missing_fields(self):
        self.assertEqual(component_manufacturers(["Component Manufacturer\nName : Example Components\nAddress : Example Road"]), [(1, "Example Components")])
        for name in ("NR", "N/A", "unknown", "Not reported"):
            self.assertEqual(component_manufacturers([f"Component Manufacturer Name: {name} Address: Somewhere"]), [])
        self.assertEqual(component_manufacturers(["The report mentions Example Components in its chronology."]), [])

    def test_distinct_manufacturers_keep_page_provenance(self):
        pages = ['Component Manufacturer Name: Alpha Components Address: Road A',
                 'Component Manufacturer Name: Beta Components Address: Road B']
        self.assertEqual(component_manufacturers(pages), [(1, 'Alpha Components'), (2, 'Beta Components')])

    def test_supplier_metadata_in_newer_template(self):
        for metadata in ('Tier of Supplier: Supplier Type:',
                         'Tier of Supplier: 1 Supplier Type: Other',
                         'Supplier Type: Component supplier Tier of Supplier: 2'):
            self.assertEqual(component_manufacturers([f'Component Manufacturer {metadata} Name: Example Components Address: Example Road']),[(1,'Example Components')])

    def test_missing_fields_do_not_capture_chronology_or_vehicle_manufacturer(self):
        pages=['Manufacturer Name: Vehicle Maker Address: Road Component Manufacturer Tier of Supplier: Supplier Type: Other Chronology Name: Mentioned Vendor Address: Road',
               'Component Manufacturer unrelated narrative Name: Mentioned Vendor Address: Road',
               'Component Manufacturer Tier of Supplier: 1 Supplier Type: Other Name: NR Address: NR']
        self.assertEqual(component_manufacturers(pages),[])
