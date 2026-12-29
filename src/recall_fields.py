"""Read a Part 573 manufacturer field. Preserve page provenance and abstain if absent."""
import re

FIELD = re.compile(r"\bComponent Manufacturer\s+Name\s*:\s*(.{1,150}?)\s+Address\s*:",re.I)
def component_manufacturers(pages):
    found = []
    for n, page in enumerate(pages, 1):
        for match in FIELD.finditer(" ".join(page.split())):
            name = match[1].strip()
            if name.casefold().rstrip('.') in {"nr", "n/a", "unknown", "not reported", "none"}:
                continue
            if (n, name) not in found:
                found.append((n, name))
    return found
