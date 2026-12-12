"""Search over Aurora's reference material (backend/knowledge/*.md).

Each file is one source: a short header, then Markdown split into sections on
`##` headings. A small BM25 index ranks sections against the visitor's
question, so the model sees only the few passages that matter and can cite
them. The corpus is a handful of READMEs, so plain Python is plenty fast and
nothing leaves the server to build it.

File format:

    ---
    title: Jarvis
    url: https://github.com/Parsa-Meshkini/Jarvis
    ---
    # Jarvis
    ...
"""

import math
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from django.conf import settings

MAX_SECTION_CHARS = 1500
BM25_K1 = 1.5
BM25_B = 0.75

STOPWORDS = frozenset(
    """a an and are as at be but by can do does for from has have he her his how i
    in is it its me my of on or our she so that the their them they this to was
    we what when where which who why will with you your about tell any some
    hi hello hey thanks thank please also just like know use used using
    parsa meshkini""".split()
)

# Sections that say nothing about the work itself.
SKIPPED_HEADINGS = re.compile(
    r"licen[cs]e|contribut|acknowledg|code of conduct|project structure|"
    r"repository layout|folder structure|table of contents|environment variables",
    re.I,
)


@dataclass(frozen=True)
class Section:
    doc_id: str
    title: str
    url: str
    heading: str
    text: str


def tokenize(text):
    words = re.findall(r"[a-z0-9][a-z0-9+#]*", text.lower())
    return [
        w[:-1] if len(w) > 4 and w.endswith("s") else w
        for w in words
        if len(w) > 1 and w not in STOPWORDS
    ]


def parse_document(path):
    raw = path.read_text(encoding="utf-8")
    meta = {}
    match = re.match(r"---\n(.*?)\n---\n", raw, re.S)
    if match:
        for line in match.group(1).splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
        raw = raw[match.end() :]
    doc_id = path.stem
    title = meta.get("title", doc_id)
    url = meta.get("url", "")

    sections = []
    for part in re.split(r"\n(?=## )", raw):
        part = part.strip()
        if not part:
            continue
        first_line = part.splitlines()[0]
        heading = first_line.lstrip("#").strip() if first_line.startswith("#") else title
        if SKIPPED_HEADINGS.search(heading):
            continue
        for start in range(0, len(part), MAX_SECTION_CHARS):
            sections.append(
                Section(doc_id, title, url, heading, part[start : start + MAX_SECTION_CHARS])
            )
    return sections


class Index:
    def __init__(self, sections):
        self.sections = sections
        # Headings count twice: they say what a section is about.
        self.docs = [
            Counter(tokenize(f"{s.title} {s.heading} {s.heading} {s.text}")) for s in sections
        ]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.avg_length = sum(self.lengths) / len(self.lengths) if sections else 0
        df = Counter(term for d in self.docs for term in d)
        n = len(sections)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query, k=4, min_score=1.0):
        terms = set(tokenize(query))
        scored = []
        for i, doc in enumerate(self.docs):
            score = 0.0
            for term in terms:
                tf = doc.get(term)
                if not tf:
                    continue
                norm = 1 - BM25_B + BM25_B * self.lengths[i] / self.avg_length
                score += self.idf[term] * tf * (BM25_K1 + 1) / (tf + BM25_K1 * norm)
            if score >= min_score:
                scored.append((score, i))
        scored.sort(reverse=True)
        return [self.sections[i] for _, i in scored[:k]]


@lru_cache(maxsize=1)
def get_index():
    directory = Path(settings.KNOWLEDGE_DIR)
    sections = []
    for path in sorted(directory.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        sections.extend(parse_document(path))
    return Index(sections)


def search(query, k=4):
    return get_index().search(query, k=k)


def build_context(sections):
    """Number the sources and format the passages for the system instruction.

    Returns (context_text, sources) where sources is the list sent to the UI.
    """
    numbers, sources, blocks = {}, [], []
    for section in sections:
        if section.doc_id not in numbers:
            numbers[section.doc_id] = len(numbers) + 1
            sources.append(
                {"id": numbers[section.doc_id], "title": section.title, "url": section.url}
            )
        number = numbers[section.doc_id]
        blocks.append(f"[{number}] {section.title} > {section.heading}\n{section.text}")
    return "\n\n".join(blocks), sources
