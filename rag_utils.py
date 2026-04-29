import json
import math
import re
import logging
from collections import Counter
from pathlib import Path

logger = logging.getLogger(__name__)


def _tokenize(text: str) -> list:
    return re.findall(r"[a-z0-9]+", text.lower())


class KnowledgeBase:
    """
    Loads strategy tips from knowledge_base.jsonl and retrieves the most
    relevant ones for a given query using TF-IDF cosine similarity.
    """

    def __init__(self, path: str = "knowledge_base.jsonl"):
        self.docs = []
        kb_path = Path(path)
        if not kb_path.exists():
            logger.warning("Knowledge base not found at %s", path)
            return

        with open(kb_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    self.docs.append(json.loads(line))

        self._idf = self._build_idf()
        logger.info("Loaded %d documents from knowledge base", len(self.docs))

    def _build_idf(self) -> dict:
        N = len(self.docs)
        if N == 0:
            return {}
        df = {}
        for doc in self.docs:
            tokens = set(_tokenize(doc["content"] + " " + doc.get("title", "")))
            for t in tokens:
                df[t] = df.get(t, 0) + 1
        return {t: math.log(N / (1 + count)) for t, count in df.items()}

    def _tfidf_vector(self, text: str) -> dict:
        tokens = _tokenize(text)
        tf = Counter(tokens)
        total = len(tokens) or 1
        return {t: (freq / total) * self._idf.get(t, 0) for t, freq in tf.items()}

    def _cosine_similarity(self, a: dict, b: dict) -> float:
        dot = sum(a.get(t, 0) * b.get(t, 0) for t in b)
        norm_a = math.sqrt(sum(v ** 2 for v in a.values())) or 1
        norm_b = math.sqrt(sum(v ** 2 for v in b.values())) or 1
        return dot / (norm_a * norm_b)

    def retrieve(self, query: str, k: int = 3) -> list:
        if not self.docs:
            return []

        q_vec = self._tfidf_vector(query)

        if not q_vec:
            return self.docs[:k]

        scored = []
        for doc in self.docs:
            doc_text = (
                doc["content"]
                + " " + doc.get("title", "")
                + " " + " ".join(doc.get("tags", []))
            )
            d_vec = self._tfidf_vector(doc_text)
            scored.append((self._cosine_similarity(q_vec, d_vec), doc))

        scored.sort(key=lambda x: x[0], reverse=True)
        top = [doc for _, doc in scored[:k]]
        logger.debug("RAG query=%r retrieved=%s", query, [d["id"] for d in top])
        return top
