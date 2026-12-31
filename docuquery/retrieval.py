"""Semantic FAISS retrieval, with an explicitly labelled CPU-only lexical fallback."""
from functools import lru_cache
import threading
import re
from collections import Counter
from math import log, sqrt

# Local, dependency-free English stop words. Native scikit-learn is not needed
# in lite mode (important for restrictive Windows Application Control policies).
ENGLISH_STOP_WORDS = frozenset("""
a an the and or but if then else of on in at to for from with without by as
is am are was were be being been do does did done have has had having can could
shall should will would may might must not no nor so than too very just this
that these those it its they them their we us our you your i me my he him his
she her hers who whom whose what which when where why how about above below
between into through over under during before after more most less many much
some any all each every other another such whether both either neither only
also here there again once up down out off until per please tell give show
""".split())
from .config import EMBED_MODEL, QA_MODEL

_MODEL_LOCK = threading.RLock()

@lru_cache(maxsize=1)
def embedding_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBED_MODEL, device="cpu", trust_remote_code=False)

@lru_cache(maxsize=1)
def qa_model():
    from transformers import pipeline
    return pipeline("question-answering", model=QA_MODEL, tokenizer=QA_MODEL, device=-1,
                    trust_remote_code=False)

def _tokens(text):
    words = [w for w in re.findall(r"\b\w{2,}\b", text.lower())
             if w not in ENGLISH_STOP_WORDS]
    # Single words and adjacent bigrams, as in the original TF-IDF design.
    return words + [" ".join(pair) for pair in zip(words, words[1:])]


def lexical_scores(question, texts):
    """Sparse TF-IDF cosine scores using only Python's standard library."""
    if not texts:
        return []
    documents = [Counter(_tokens(text)) for text in texts]
    frequency = Counter()
    for document in documents:
        frequency.update(document.keys())
    if not frequency:
        return [0.0] * len(texts)
    idf = {term: log((1 + len(documents)) / (1 + count)) + 1
           for term, count in frequency.items()}

    def weighted(document):
        return {term: (1 + log(count)) * idf[term]
                for term, count in document.items() if term in idf}

    query = weighted(Counter(_tokens(question)))
    qnorm = sqrt(sum(value * value for value in query.values()))
    if not qnorm:
        return [0.0] * len(texts)
    scores = []
    for document in documents:
        vector = weighted(document)
        dnorm = sqrt(sum(value * value for value in vector.values()))
        dot = sum(value * vector.get(term, 0.0) for term, value in query.items())
        scores.append(dot / (qnorm * dnorm) if dnorm else 0.0)
    return scores

def semantic_scores(question, texts):
    import numpy as np
    import faiss
    with _MODEL_LOCK:
        model = embedding_model()
        matrix = np.ascontiguousarray(model.encode(texts, batch_size=16, normalize_embeddings=True,
                                                   show_progress_bar=False), dtype=np.float32)
        query = np.ascontiguousarray(model.encode([question], normalize_embeddings=True,
                                                  show_progress_bar=False), dtype=np.float32)
    index = faiss.IndexFlatIP(matrix.shape[1])
    index.add(matrix)
    distances, indices = index.search(query, len(texts))
    scores = np.zeros(len(texts), dtype=float)
    for i, d in zip(indices[0], distances[0]):
        if i >= 0:
            scores[i] = float(d)
    return scores

def retrieve(question, chunks, mode, top_k=4):
    if not chunks:
        return [], "No documents", None
    texts = [row["text"] for row in chunks]
    lex = lexical_scores(question, texts)
    warning = None
    if mode == "semantic":
        try:
            sem = semantic_scores(question, texts)
            # Semantic cosine similarity with small lexical component for exact terms.
            scores = [0.85 * float(s) + 0.15 * l for s, l in zip(sem, lex)]
            mask = [float(s) >= 0.35 or l >= 0.12 for s, l in zip(sem, lex)]
            label = "MiniLM + FAISS (hybrid)"
        except Exception:
            scores = lex
            mask = [score >= 0.035 for score in lex]
            label = "TF-IDF (fallback)"
            warning = "Semantic model unavailable. Using local keyword retrieval."
    else:
        scores, mask = lex, [score >= 0.035 for score in lex]
        label = "TF-IDF cosine similarity"
    order = sorted(range(len(scores)), key=lambda index: -scores[index])
    hits = []
    for idx in order:
        if not mask[idx]:
            continue
        item = dict(chunks[idx])
        item["score"] = round(float(scores[idx]), 4)
        hits.append(item)
        if len(hits) >= top_k:
            break
    return hits, label, warning

def _terms(text):
    return set(re.findall(r"\b[\w-]+\b", text.lower())) - ENGLISH_STOP_WORDS

def evidence_answer(question, hits):
    """Return a verbatim passage excerpt; never fabricate prose in lite mode."""
    candidates = []
    query_terms = _terms(question)
    for rank, hit in enumerate(hits):
        sentences = re.split(r"(?<!\bDr\.)(?<!\bMr\.)(?<!\bMs\.)(?<!\bMrs\.)(?<!\bProf\.)(?<=[.!?])\s+", hit["text"])
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 12:
                continue
            overlap = len(_terms(sentence) & query_terms)
            score = overlap / max(1, len(query_terms)) + 0.10 * hit["score"] - rank * 0.005
            candidates.append((score, overlap, sentence, rank))
    if not candidates:
        return None
    _, overlap, answer, rank = max(candidates, key=lambda row: (row[0], -row[3]))
    if overlap == 0:
        return None
    return answer, rank

def answer_question(question, hits, mode):
    if not hits:
        return None, None, "No answer", None
    warning = None
    if mode == "hf":
        try:
            best = None
            with _MODEL_LOCK:
                pipeline = qa_model()
                for rank, hit in enumerate(hits[:4]):
                    result = pipeline(question=question, context=hit["text"],
                                      handle_impossible_answer=True, max_answer_len=60)
                    answer = result["answer"].strip()
                    if answer and answer in hit["text"] and result["score"] >= 0.10:
                        score = result["score"] * (0.8 + 0.2 * max(0, hit["score"]))
                        if best is None or score > best[0]:
                            best = score, answer, rank
            if best:
                return best[1], best[2], "Hugging Face extractive QA", None
            return None, None, "Hugging Face extractive QA", "The QA model did not identify a sufficiently supported answer."
        except Exception:
            warning = "Question-answering model unavailable. Showing the best verbatim evidence instead."
    found = evidence_answer(question, hits)
    if found:
        return found[0], found[1], "Evidence excerpt", warning
    return None, None, "No answer", warning
