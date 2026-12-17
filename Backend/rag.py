import argparse
import asyncio
import hashlib
import logging
import math
from typing import Dict, List
from college_collector import slugify_college
from config import Settings, get_settings
from document_processor import DocumentChunk, DocumentProcessor
from language import build_cross_lingual_queries
from schemas import ResolvedLanguage, SourceCitation

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Generates embeddings via Gemini (primary), OpenAI, or a lightweight
    deterministic local n-gram vector fallback when no embedding API key is set yet.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def active_backend(self) -> str:
        preferred = self.settings.embedding_provider.strip().lower()
        if preferred == "gemini" and self.settings.gemini_api_key.strip():
            return "gemini"
        if preferred == "openai" and self.settings.openai_api_key.strip():
            return "openai"
        if self.settings.gemini_api_key.strip():
            return "gemini"
        if self.settings.openai_api_key.strip():
            return "openai"
        return "local_fallback"

    @staticmethod
    def _local_ngram_embed(text: str, dims: int = 256) -> List[float]:
        """Lightweight multilingual character n-gram hash embedding (fallback only)."""
        vec = [0.0] * dims
        normalized = " ".join(text.lower().split())
        if not normalized:
            return vec

        tokens = [normalized[i : i + 3] for i in range(max(1, len(normalized) - 2))]
        for token in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=4).digest()
            idx = int.from_bytes(digest, "little") % dims
            vec[idx] += 1.0

        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        backend = self.active_backend()
        if backend == "gemini":
            try:
                from google import genai

                client = genai.Client(api_key=self.settings.gemini_api_key.strip())
                try:
                    response = client.models.embed_content(
                        model=self.settings.gemini_embedding_model,
                        contents=texts,
                    )
                    embeddings = getattr(response, "embeddings", None) or []
                    vectors = [list(item.values) for item in embeddings if getattr(item, "values", None)]
                    if len(vectors) == len(texts):
                        return vectors
                finally:
                    client.close()
            except Exception as exc:
                logger.warning("Gemini embedding failed (%s); falling back.", exc)

        if backend == "openai" or (
            backend == "gemini" and self.settings.openai_api_key.strip()
        ):
            try:
                from openai import OpenAI

                client = OpenAI(api_key=self.settings.openai_api_key.strip())
                response = client.embeddings.create(
                    model=self.settings.openai_embedding_model,
                    input=texts,
                )
                return [item.embedding for item in response.data]
            except Exception as exc:
                logger.warning("OpenAI embedding failed (%s); falling back.", exc)

        return [self._local_ngram_embed(t) for t in texts]


class RAGService:
    """Manages ChromaDB college document indexing and semantic retrieval."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.processor = DocumentProcessor(chunk_size=800, chunk_overlap=150)
        self.embedder = EmbeddingService(settings)

    def _get_collection(self):
        import chromadb

        self.settings.resolved_chroma_dir.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=str(self.settings.resolved_chroma_dir))
        backend_tag = self.embedder.active_backend()
        # Separate collection per embedding backend prevents vector-dimension collisions
        collection_name = f"college_knowledge_{backend_tag}"
        return client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def document_count(self) -> int:
        try:
            return self._get_collection().count()
        except Exception:
            return 0

    def ingest_documents(self, force: bool = False) -> Dict[str, int]:
        """Index PDF/DOCX files from Backend/documents/ into ChromaDB."""
        docs_dir = self.settings.resolved_documents_dir
        docs_dir.mkdir(parents=True, exist_ok=True)
        files = self.processor.list_supported_files(docs_dir)

        collection = self._get_collection()
        if force:
            existing = collection.get()
            if existing.get("ids"):
                collection.delete(ids=existing["ids"])

        existing_meta = collection.get(include=["metadatas"])
        indexed_hashes: Dict[str, str] = {}
        for meta in existing_meta.get("metadatas") or []:
            if meta and "source_name" in meta and "file_hash" in meta:
                indexed_hashes[str(meta["source_name"])] = str(meta["file_hash"])

        current_names = {f.name for f in files}
        for stale_name in set(indexed_hashes.keys()) - current_names:
            collection.delete(where={"source_name": stale_name})

        files_indexed = 0
        chunks_added = 0

        for file_path in files:
            file_hash = self.processor.compute_file_hash(file_path)
            if not force and indexed_hashes.get(file_path.name) == file_hash:
                continue

            # Replace previous version of modified file if present
            if file_path.name in indexed_hashes:
                collection.delete(where={"source_name": file_path.name})

            chunks: List[DocumentChunk] = self.processor.process_file(file_path)
            if not chunks:
                continue

            texts = [c.text for c in chunks]
            embeddings = self.embedder.embed_texts(texts)

            collection.upsert(
                ids=[c.chunk_id for c in chunks],
                embeddings=embeddings,
                documents=texts,
                metadatas=[
                    {
                        "source_name": c.source_name,
                        "file_hash": c.file_hash,
                        "page_number": c.page_number or 0,
                        "chunk_index": c.chunk_index,
                        "college": self.settings.college_name.strip(),
                        "college_id": slugify_college(self.settings.college_name) if self.settings.college_name.strip() else "general",
                    }
                    for c in chunks
                ],
            )
            files_indexed += 1
            chunks_added += len(chunks)

        return {
            "files_scanned": len(files),
            "files_indexed": files_indexed,
            "chunks_added": chunks_added,
            "total_chunks": collection.count(),
        }

    def ingest_collected_documents(self, documents: List[dict]) -> Dict[str, int]:
        """Index verified college website text with college and source metadata."""
        if not documents:
            return {"pages_indexed": 0, "chunks_added": 0, "total_chunks": self.document_count()}

        collection = self._get_collection()
        ids: List[str] = []
        texts: List[str] = []
        metadatas: List[dict] = []

        for document in documents:
            pieces = self.processor.split_text(str(document["text"]))
            college_id = str(document.get("college_id") or "general")
            for chunk_index, piece in enumerate(pieces):
                content_hash = str(document.get("content_hash") or "")
                chunk_id = f"web::{college_id}::{content_hash[:10]}::{chunk_index}"
                ids.append(chunk_id)
                texts.append(piece)
                metadatas.append(
                    {
                        "source_name": str(document.get("title") or document["college"]),
                        "source_url": str(document["source_url"]),
                        "college": str(document["college"]),
                        "college_id": college_id,
                        "collected_at": str(document.get("collected_at") or ""),
                        "file_hash": content_hash,
                        "page_number": 0,
                        "chunk_index": chunk_index,
                        "source_type": "official_web",
                    }
                )

        embeddings = self.embedder.embed_texts(texts)
        if not embeddings:
            return {"pages_indexed": 0, "chunks_added": 0, "total_chunks": collection.count()}

        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        return {
            "pages_indexed": len(documents),
            "chunks_added": len(texts),
            "total_chunks": collection.count(),
        }

    def _retrieve_sync(
        self,
        queries: List[str],
        top_k: int,
        college_id: str | None = None,
    ) -> List[SourceCitation]:
        collection = self._get_collection()
        total = collection.count()
        if total == 0:
            return []

        query_vecs = self.embedder.embed_texts(queries)
        if not query_vecs:
            return []

        results = collection.query(
            query_embeddings=query_vecs,
            n_results=min(top_k, total),
            include=["documents", "metadatas", "distances"],
        )

        doc_lists = results.get("documents") or []
        meta_lists = results.get("metadatas") or []
        dist_lists = results.get("distances") or []

        candidates: List[tuple[float, str, dict]] = []
        for q_idx in range(len(doc_lists)):
            docs = doc_lists[q_idx] or []
            metas = meta_lists[q_idx] if q_idx < len(meta_lists) else []
            dists = dist_lists[q_idx] if q_idx < len(dist_lists) else []
            for d_idx, doc_text in enumerate(docs):
                meta = metas[d_idx] if d_idx < len(metas) and metas[d_idx] else {}
                dist = float(dists[d_idx]) if d_idx < len(dists) else 1.0
                candidates.append((dist, str(doc_text), dict(meta)))

        # Sort by closest semantic distance and deduplicate chunk text
        candidates.sort(key=lambda item: item[0])
        seen_keys = set()
        citations: List[SourceCitation] = []

        for dist, doc_text, meta in candidates:
            candidate_college_id = str(meta.get("college_id") or "general")
            if (
                college_id
                and candidate_college_id not in ("general", college_id)
            ):
                continue
            dedup_key = f"{meta.get('source_name')}::{meta.get('chunk_index')}"
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)

            source_name = str(meta.get("source_name") or "College Document")
            page_num = meta.get("page_number")
            page_suffix = f" (Page {page_num})" if page_num and int(page_num) > 0 else ""
            source_url = str(meta.get("source_url") or "") or None
            snippet = " ".join(doc_text.split())
            if len(snippet) > 320:
                snippet = snippet[:317].rstrip() + "..."

            citations.append(
                SourceCitation(
                    id=f"rag-{len(citations) + 1}",
                    title=f"{source_name}{page_suffix}",
                    url=source_url,
                    snippet=snippet,
                    category="official_web" if meta.get("source_type") == "official_web" else "college_doc",
                    verified=meta.get("source_type") != "web",
                )
            )
            if len(citations) >= top_k:
                break

        return citations

    async def retrieve(
        self,
        query: str,
        detected_lang: ResolvedLanguage = "en",
        top_k: int = 4,
        college_id: str | None = None,
    ) -> List[SourceCitation]:
        try:
            queries = await build_cross_lingual_queries(
                question=query,
                detected_lang=detected_lang,
                settings=self.settings,
                include_college_prefix=False,
            )
            return await asyncio.to_thread(self._retrieve_sync, queries, top_k, college_id)
        except Exception as exc:
            logger.warning("RAG retrieval failed: %s", exc)
            return []


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Manage ChromaDB college knowledge base.")
    parser.add_argument("--ingest", action="store_true", help="Index PDF/DOCX files in Backend/documents/")
    parser.add_argument("--force", action="store_true", help="Rebuild the entire collection from scratch")
    args = parser.parse_args()

    if args.ingest:
        stats = RAGService(get_settings()).ingest_documents(force=args.force)
        print(f"RAG ingestion complete: {stats}")
