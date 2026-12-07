#!/usr/bin/env python3

from dotenv import load_dotenv
from anthropic import Anthropic
from typing import Any, Sequence, Callable, Dict, List, Optional, Protocol, Tuple
from collections import Counter
import numpy as np

import math
import voyageai
import re
import pickle

# Load enf variables
load_dotenv()

# Create an API client
client = Anthropic()
model = "claude-haiku-4-5"

voyage_client = voyageai.Client()

# Helper functions
def add_user_message(messages, message_text):
    user_message = {
        "role": "user",
        "content": message_text
    }
    messages.append(user_message)

def add_assistant_message(messages, message_text):
    assistant_message = {
        "role": "assistant",
        "content": message_text
    }
    messages.append(assistant_message)

def chat(messages, system=None, stop_sequences=[], tools=None):
    params = {
        "model": model,
        "max_tokens": 1000,
        "messages": messages,
        "stop_sequences": stop_sequences,
    }
    if system:
        params["system"] = system
    if tools:
        params["tools"] = tools
    message = client.messages.create(**params)
    return message

def chunk_by_char(text, chunk_size=150, chunk_overlap=20):
    chunks = []
    start_idx = 0
    
    while start_idx < len(text):
        end_idx = min(start_idx + chunk_size, len(text))
        chunk_text = text[start_idx:end_idx]
        chunks.append(chunk_text)
        
        start_idx = (
            end_idx - chunk_overlap if end_idx < len(text) else len(text)
        )
    
    return chunks

def chunk_by_section(document_text):
    pattern = r"\n## "
    return re.split(pattern, document_text)

def chunk_by_sentence(text, max_sentences_per_chunk=5, overlap_sentences=1):
    sentences = re.split(r"(?<=[.!?])\s+", text)
    
    chunks = []
    start_idx = 0
    
    while start_idx < len(sentences):
        end_idx = min(start_idx + max_sentences_per_chunk, len(sentences))
        current_chunk = sentences[start_idx:end_idx]
        chunks.append(" ".join(current_chunk))
        
        start_idx += max_sentences_per_chunk - overlap_sentences
        
        if start_idx < 0:
            start_idx = 0
    
    return chunks

def generate_embedding(chunks, model="voyage-3-large", input_type="query"):
    is_list = isinstance(chunks, list)
    input = chunks if is_list else [chunks]

    result = voyage_client.embed(input, model=model, input_type=input_type)

    return result.embeddings if is_list else result.embeddings[0]

class SearchIndex(Protocol):
    def add_document(self, document: Dict[str, Any]) -> None: ...
    def add_documents(self, documents: List[Dict[str, Any]]) -> None: ...
    def search(self, query_text: str, k: int = 1) -> List[Tuple[Dict[str, Any], float]]: ...


class VectorIndex(SearchIndex):
    def __init__(self) -> None:
        self._vectors: list[np.ndarray] = []   # normalized vectors (length 1)
        self._docs: list[dict[str, Any]] = []  # metadata, e.g. {"content": "..."}
        self._dim: int | None = None
        self._matrix: np.ndarray | None = None  # cache macierzy (n, dim)

    def __len__(self) -> int:
        return len(self._docs)

    def add_vector(self, vector: Sequence[float], document: dict[str, Any]) -> None:
        """Adds a vector together with its document (original text + metadata)."""
        v = np.asarray(vector, dtype=np.float32)
        if v.ndim != 1:
            raise ValueError(f"Wektor musi być 1-wymiarowy, a ma kształt {v.shape}")
        if self._dim is None:
            self._dim = v.shape[0]
        elif v.shape[0] != self._dim:
            raise ValueError(f"Zły wymiar wektora: {v.shape[0]}, oczekiwano {self._dim}")

        norm = np.linalg.norm(v)
        if norm == 0:
            raise ValueError("Wektor zerowy nie ma kierunku, więc nie da się policzyć cosinusa")

        # Normalize on insert: cosine similarity then reduces to a dot product.
        self._vectors.append(v / norm)
        self._docs.append(document)
        self._matrix = None  # invalidate cache

    def add_document(self, document: Dict[str, Any]) -> None:
        """Embeds document["content"] and stores the vector together with the document."""
        if "content" not in document or not isinstance(document["content"], str):
            raise ValueError("Document must be a dict with a string 'content' key")
        embedding = generate_embedding(document["content"], input_type="document")
        self.add_vector(embedding, document)

    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        """Embeds all documents in a single API call and stores them."""
        if not documents:
            return
        for document in documents:
            if "content" not in document or not isinstance(document["content"], str):
                raise ValueError("Document must be a dict with a string 'content' key")
        embeddings = generate_embedding([d["content"] for d in documents], input_type="document")
        for embedding, document in zip(embeddings, documents):
            self.add_vector(embedding, document)

    def search(self, query_text: str, k: int = 1) -> List[Tuple[Dict[str, Any], float]]:
        """Embeds the query text and returns the k nearest documents (document, cosine_distance)."""
        if not self._docs or k <= 0:
            return []
        query_vector = generate_embedding(query_text, input_type="query")
        return self.search_vector(query_vector, k)

    def search_vector(
        self, query_vector: Sequence[float], k: int = 1
    ) -> list[tuple[dict[str, Any], float]]:
        """Returns the k nearest documents as a list of (document, cosine_distance)."""
        if not self._docs:
            return []
        q = np.asarray(query_vector, dtype=np.float32)
        if q.shape != (self._dim,):
            raise ValueError(f"Zły kształt zapytania: {q.shape}, oczekiwano ({self._dim},)")
        norm = np.linalg.norm(q)
        if norm == 0:
            raise ValueError("Wektor zapytania jest zerowy")
        q = q / norm

        if self._matrix is None:
            self._matrix = np.vstack(self._vectors)

        distances = 1.0 - self._matrix @ q          # cosine distance for all vectors
        k = min(k, len(self._docs))
        top = np.argpartition(distances, k - 1)[:k]  # k smallest without a full sort
        top = top[np.argsort(distances[top])]        # sort only those k
        return [(self._docs[i], float(distances[i])) for i in top]

    # --- optional: save/load, so embeddings don't have to be recomputed every time ---
    def save(self, path: str) -> None:
        with open(path, "wb") as f:
            pickle.dump({"vectors": self._vectors, "docs": self._docs, "dim": self._dim}, f)

    @classmethod
    def load(cls, path: str) -> "VectorIndex":
        # WARNING: only load pickle files from sources you trust.
        with open(path, "rb") as f:
            data = pickle.load(f)
        idx = cls()
        idx._vectors, idx._docs, idx._dim = data["vectors"], data["docs"], data["dim"]
        return idx

class BM25Index(SearchIndex):
    """Lexical BM25 index with an API compatible with VectorIndex from the course."""

    def __init__(self, k1: float = 1.5, b: float = 0.75,
                 tokenizer: Optional[Callable[[str], List[str]]] = None):
        self.k1 = k1
        self.b = b
        self._tokenizer = tokenizer or self._default_tokenizer
        self.documents: List[Dict[str, Any]] = []
        self._term_freqs: List[Counter] = []   # TF per dokument
        self._doc_lengths: List[int] = []
        self._doc_freqs: Counter = Counter()   # df per termin
        self._avgdl: float = 0.0

    @staticmethod
    def _default_tokenizer(text: str) -> List[str]:
        return [t for t in re.split(r"\W+", text.lower()) if t]

    def _idf(self, term: str) -> float:
        n_docs = len(self.documents)
        df = self._doc_freqs.get(term, 0)
        return math.log((n_docs - df + 0.5) / (df + 0.5) + 1)

    def add_document(self, document: Dict[str, Any]) -> None:
        if "content" not in document or not isinstance(document["content"], str):
            raise ValueError("Document must be a dict with a string 'content' key")
        tokens = self._tokenizer(document["content"])
        tf = Counter(tokens)
        self.documents.append(document)
        self._term_freqs.append(tf)
        self._doc_lengths.append(len(tokens))
        self._doc_freqs.update(tf.keys())
        self._avgdl = sum(self._doc_lengths) / len(self._doc_lengths)

    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        for doc in documents:
            self.add_document(doc)

    def _score(self, query_terms: List[str], i: int) -> float:
        tf, dl = self._term_freqs[i], self._doc_lengths[i]
        norm = 1 - self.b + self.b * (dl / self._avgdl if self._avgdl else 0)
        score = 0.0
        for term in query_terms:
            f = tf.get(term, 0)
            if f:
                score += self._idf(term) * f * (self.k1 + 1) / (f + self.k1 * norm)
        return score

    def search(self, query_text: str, k: int = 1) -> List[Tuple[Dict[str, Any], float]]:
        if not self.documents or k <= 0:
            return []
        query_terms = self._tokenizer(query_text)
        scored = [(i, self._score(query_terms, i)) for i in range(len(self.documents))]
        scored = [(i, s) for i, s in scored if s > 0]
        scored.sort(key=lambda x: x[1], reverse=True)
        # "distance" (smaller = better), to match the VectorIndex convention
        return [(self.documents[i], 1.0 / (1.0 + s)) for i, s in scored[:k]]

class Retriever:
    def __init__(self, *indexes: SearchIndex):
        if len(indexes) == 0:
            raise ValueError("At least one index must be provided")
        self._indexes = list(indexes)

    def add_document(self, document: Dict[str, Any]) -> None:
        for index in self._indexes:
            index.add_document(document)

    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        for index in self._indexes:
            index.add_documents(documents)

    def search(self, query_text: str, k: int = 1, k_rrf: int = 60):
        candidates = max(k * 5, 10)
        scores: Dict[int, float] = {}
        docs: Dict[int, Dict[str, Any]] = {}
        for index in self._indexes:
            for rank, (doc, _) in enumerate(index.search(query_text, candidates), start=1):
                key = id(doc)  # the same dict object is passed to every index
                docs[key] = doc
                scores[key] = scores.get(key, 0.0) + 1.0 / (k_rrf + rank)
        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
        return [(docs[key], score) for key, score in ranked[:k]]

# List of messages
messages = []

with open("./report.md") as f:
    text = f.read()

# Chunk the text by section
chunks = chunk_by_section(text)

# Create a vector store (embeds documents on add)
vector_index = VectorIndex()

# Create a BM25 store and add documents
bm25_index = BM25Index()

retriever = Retriever(vector_index, bm25_index)
retriever.add_documents([{"content": chunk} for chunk in chunks])

results = retriever.search("What happened with INC-2023-Q4-011?", 3)

for doc, score in results:
    print(score, "\n", doc["content"][0:200], "\n----\n")

context = "\n\n".join(doc["content"] for doc, _ in results)

add_user_message(
    messages,
    f"""
    What happened with INC-2023-Q4-011?

    Use below document sections to answer:
    {context}
    """)

response = chat(messages)
if response.content and response.content[0].type == "text":
    print(response.content[0].text)
else:
    print("Response is missing any text")
