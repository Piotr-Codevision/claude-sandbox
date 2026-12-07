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
    def search(self, query_text: str, k: int = 1) -> List[Tuple[Dict[str, Any], float]]: ...


class BM25Index:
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

# List of messages
messages = []

with open("./report.md") as f:
    text = f.read()

# BM25 step 1. Chunk test by sections (already done)
chunks = chunk_by_section(text)

# BM25 step 2. Create a BM25 store and add documents
store = BM25Index()
for chunk in chunks:
    store.add_document({"content": chunk})

# BM25 step 3. Search the store
results = store.search("What happened with INC-2023-Q4-011?", 3)

# Print results
print("BM25 search results:\n")
for doc, distance in results:
    print(distance, "\n", doc["content"][:200], "\n----\n")
