from typing import List

import psycopg
from langchain_classic.retrievers import EnsembleRetriever
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings
from langchain_postgres import PGVector

COLLECTION_NAME = "contract_chunks"


def get_embeddings(embed_host: str, embed_model: str) -> OllamaEmbeddings:
    return OllamaEmbeddings(model=embed_model, base_url=embed_host)


def get_vector_store(conn_string: str, embeddings: OllamaEmbeddings) -> PGVector:
    return PGVector(
        connection=conn_string,
        embeddings=embeddings,
        collection_name=COLLECTION_NAME,
        use_jsonb=True,
    )


def _load_corpus(db_url: str) -> List[Document]:
    with psycopg.connect(db_url) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT document, cmetadata FROM langchain_pg_embedding")
            rows = cur.fetchall()
    return [Document(page_content=text, metadata=meta) for text, meta in rows]


def build_hybrid_retriever(
    conn_string: str,
    db_url: str,
    embeddings: OllamaEmbeddings,
    top_k: int = 5,
) -> EnsembleRetriever:
    dense = get_vector_store(conn_string, embeddings).as_retriever(
        search_kwargs={"k": top_k}
    )

    corpus = _load_corpus(db_url)
    sparse = BM25Retriever.from_documents(corpus if corpus else [Document(page_content="пусто")])
    sparse.k = top_k

    return EnsembleRetriever(retrievers=[dense, sparse], weights=[0.5, 0.5])


def add_chunks_to_store(vector_store: PGVector, chunks) -> int:
    docs = [
        Document(
            page_content=c.text,
            metadata={
                "chunk_id": c.chunk_id,
                "contract_number": c.contract_number,
                "inn": c.inn,
                "page": c.page,
                "source": c.source,
            },
        )
        for c in chunks
    ]
    vector_store.add_documents(docs)
    return len(docs)


def group_by_contract_docs(docs: List[Document]) -> List[Document]:
    best = {}
    for doc in docs:
        number = doc.metadata["contract_number"]
        score = doc.metadata.get("score", 0.0)
        if number not in best or score > best[number].metadata.get("score", 0.0):
            best[number] = doc
    return sorted(best.values(), key=lambda d: d.metadata.get("score", 0.0), reverse=True)