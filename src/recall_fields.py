"""Read a Part 573 manufacturer field. Preserve page provenance and abstain if absent."""
import re

HEADING = re.compile(r"\bComponent Manufacturer\b", re.I)
END = re.compile(r"\b(?:Component Manufacturer|Involved Components|Chronology|Remedy Program|Recall Schedule)\b", re.I)
FIELD = re.compile(r"\bName\s*:\s*(.{1,150}?)\s+Address\s*:", re.I)
METADATA = re.compile(r"\s*(?:(?:Tier of Supplier|Supplier Type)\s*:\s*[^:]{0,100}\s*){0,2}", re.I)
def component_manufacturers(pages):
    found = []
    for n, page in enumerate(pages, 1):
        text = " ".join(page.split())
        for heading in HEADING.finditer(text):
            section = END.split(text[heading.end():], maxsplit=1)[0][:600]
            match = FIELD.search(section)
            # Newer forms insert labelled supplier tier/type before Name.
            # Reject unrelated prose rather than searching into other sections.
            if not match or not METADATA.fullmatch(section[:match.start()]):
                continue
            name = match[1].strip()
            if name.casefold().rstrip('.') in {"nr", "n/a", "unknown", "not reported", "none"}:
                continue
            if (n, name) not in found:
                found.append((n, name))
    return found
