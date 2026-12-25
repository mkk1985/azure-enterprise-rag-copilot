from __future__ import annotations
import json
import re
from dataclasses import dataclass, asdict
from importlib.resources import files
from typing import Protocol
from .guardrails import block_question, block_answer

ALLOWED_GROUPS = frozenset({"public", "operations", "service"})
STOP = {"a", "an", "and", "are", "for", "how", "in", "is", "of", "on", "or", "the", "to", "what", "when", "where", "who", "must", "should", "i", "be"}

@dataclass(frozen=True)
class Document:
    id: str
    title: str
    content: str
    groups: tuple[str, ...]

@dataclass(frozen=True)
class Answer:
    answer: str
    citations: tuple[str, ...]
    status: str

    def to_dict(self) -> dict:
        return asdict(self)

def normalize_groups(groups) -> frozenset[str]:
    groups = frozenset(groups)
    if not groups or not groups <= ALLOWED_GROUPS:
        raise ValueError("Unsupported or empty group set")
    # All callers can access public documents, but privileged groups are explicit.
    return groups | {"public"}

def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower())) - STOP

def bundled_docs() -> list[Document]:
    raw = json.loads(files("rag_copilot").joinpath("data/documents.json").read_text())
    return [Document(d["id"], d["title"], d["content"], tuple(d["groups"])) for d in raw]

class Retriever(Protocol):
    def retrieve(self, query: str, groups: frozenset[str], limit: int) -> list[Document]: ...

class Answerer(Protocol):
    def generate(self, query: str, context: list[Document]) -> Answer: ...

class LocalRetriever:
    def __init__(self, docs: list[Document] | None = None):
        self.docs = bundled_docs() if docs is None else docs

    def retrieve(self, query: str, groups: frozenset[str], limit: int) -> list[Document]:
        tokens = words(query)
        matches = []
        for doc in self.docs:
            if not groups.intersection(doc.groups):
                continue
            hits = len(tokens.intersection(words(doc.title + " " + doc.content)))
            if hits:
                matches.append((hits, doc))
        matches.sort(key=lambda pair: (-pair[0], pair[1].id))
        return [doc for _, doc in matches[:limit]]

class GraphRetriever(LocalRetriever):
    """One-hop traversal over a curated synthetic relationship graph.
    Only authorized nodes can seed or be traversed; relationships alone never grant access.
    """
    def __init__(self, docs=None, edges=None):
        super().__init__(docs)
        if edges is None:
            edges = json.loads(files("rag_copilot").joinpath("data/relationships.json").read_text())
        self.edges = edges

    def retrieve(self, query, groups, limit):
        seeds = super().retrieve(query, groups, min(limit, 2))
        allowed = {doc.id: doc for doc in self.docs if groups.intersection(doc.groups)}
        selected = {d.id: d for d in seeds}
        for seed in seeds:
            for related_id in self.edges.get(seed.id, []):
                if related_id in allowed and len(selected) < limit:
                    selected.setdefault(related_id, allowed[related_id])
        return list(selected.values())[:limit]


class GraphExtractiveAnswerer:
    def generate(self, query: str, context: list[Document]) -> Answer:
        # Preserve source-to-excerpt association; no language-model synthesis in local mode.
        answer = "\n\n".join(f"[{doc.id}] {doc.content}" for doc in context)
        return Answer(answer, tuple(doc.id for doc in context), "answered")


class ExtractiveAnswerer:
    def generate(self, query: str, context: list[Document]) -> Answer:
        return Answer(context[0].content, (context[0].id,), "answered")

BLOCKED = Answer("Request or response blocked by the demonstration safety policy.", (), "blocked")
ABSTAIN = Answer("No sufficiently relevant authorized evidence was retrieved.", (), "abstained")

class Copilot:
    def __init__(self, retriever: Retriever, answerer: Answerer):
        self.retriever, self.answerer = retriever, answerer

    def ask(self, query: str, groups=("public",), limit: int = 3) -> Answer:
        query = query.strip()
        if not query or len(query) > 500 or not 1 <= limit <= 5:
            raise ValueError("Question must contain 1–500 characters; limit 1–5")
        authorized = normalize_groups(groups)
        if block_question(query):
            return BLOCKED
        docs = self.retriever.retrieve(query, authorized, limit)
        # Defense in depth; never send a document with missing or conflicting ACLs.
        docs = [d for d in docs if d.groups and authorized.intersection(d.groups)][:limit]
        if not docs:
            return ABSTAIN
        response = self.answerer.generate(query, docs)
        if block_answer(response.answer):
            return BLOCKED
        if response.status == "abstained":
            return ABSTAIN
        ids = {d.id for d in docs}
        if (
            response.status != "answered" or not response.answer.strip() or
            not response.citations or not set(response.citations) <= ids
        ):
            return ABSTAIN
        return response
