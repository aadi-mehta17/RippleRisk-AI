"""Read a Part 573 manufacturer field. Preserve page provenance and abstain if absent."""
import re

FIELD = re.compile(r"\bComponent Manufacturer\s+Name\s*:\s*(.{1,150}?)\s+Address\s*:",re.I)
def component_manufacturers(pages):
    return [(n,m[1].strip()) for n,p in enumerate(pages,1) for m in FIELD.finditer(p)]
