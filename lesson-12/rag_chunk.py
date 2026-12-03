#!/usr/bin/env python3

from dotenv import load_dotenv
from anthropic import Anthropic
import voyageai
import re

import pickle
from typing import Any, Sequence

import numpy as np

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

class VectorIndex:
    def __init__(self) -> None:
        self._vectors: list[np.ndarray] = []   # znormalizowane wektory (długość 1)
        self._docs: list[dict[str, Any]] = []  # metadane, np. {"content": "..."}
        self._dim: int | None = None
        self._matrix: np.ndarray | None = None  # cache macierzy (n, dim)

    def __len__(self) -> int:
        return len(self._docs)

    def add_vector(self, vector: Sequence[float], document: dict[str, Any]) -> None:
        """Dodaje wektor razem z dokumentem (oryginalnym tekstem + metadanymi)."""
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

        # Normalizacja przy dodawaniu: cosinus sprowadza się wtedy do iloczynu skalarnego.
        self._vectors.append(v / norm)
        self._docs.append(document)
        self._matrix = None  # unieważnij cache

    def search(
        self, query_vector: Sequence[float], k: int = 1
    ) -> list[tuple[dict[str, Any], float]]:
        """Zwraca k najbliższych dokumentów jako listę (dokument, odległość_cosinusowa)."""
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

        distances = 1.0 - self._matrix @ q          # odległość cosinusowa dla wszystkich
        k = min(k, len(self._docs))
        top = np.argpartition(distances, k - 1)[:k]  # k najmniejszych bez pełnego sortowania
        top = top[np.argsort(distances[top])]        # posortuj tylko te k
        return [(self._docs[i], float(distances[i])) for i in top]

    # --- opcjonalnie: zapis/odczyt, żeby nie liczyć embeddingów za każdym razem ---
    def save(self, path: str) -> None:
        with open(path, "wb") as f:
            pickle.dump({"vectors": self._vectors, "docs": self._docs, "dim": self._dim}, f)

    @classmethod
    def load(cls, path: str) -> "VectorIndex":
        # UWAGA: pickle ładuj tylko z plików, którym ufasz.
        with open(path, "rb") as f:
            data = pickle.load(f)
        idx = cls()
        idx._vectors, idx._docs, idx._dim = data["vectors"], data["docs"], data["dim"]
        return idx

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

# List of messages
messages = []

with open("./report.md") as f:
    text = f.read()

# # chunks = chunk_by_char(text)
# #chunks = chunk_by_sentence(text)
# chunks = chunk_by_section(text)
# [print(chunk + "\n----\n") for chunk in chunks]

# embeddings = []
# for chunk in chunks:
#     embedding = generate_embedding(chunk)
#     embeddings.append(embedding)

# print(embeddings)

# RAG step 1. Chunk the text by section
chunks = chunk_by_section(text)

# RAG step 2. Generate embeddings for each chunk
embeddings = generate_embedding(chunks)

# RAG step 3. Create a vector store and add each embedding to it
store = VectorIndex()

for embedding, chunk in zip(embeddings, chunks):
    store.add_vector(embedding, {"content": chunk})

# RAG step 4. User asks a question. Generate an embedding for it
user_embedding = generate_embedding("What sis the software engineering dept do last year?")

# RAG step 5. Search the store with the embedding, finr the 2 most relevant chunks
results = store.search(user_embedding, 2)

for doc, distance in results:
    print(distance, "\n", doc["content"][0:200], "\n")
