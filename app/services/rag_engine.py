"""RAG Engine using Gemini for embeddings/LLM and Qdrant for vector search."""

import asyncio
import hashlib
import logging
from typing import List, Optional

from google import genai
from qdrant_client import QdrantClient
from qdrant_client.http import models as qdrant_models
from qdrant_client.http.models import Distance, VectorParams, PointStruct

from app.config import settings

logger = logging.getLogger(__name__)


class RAGEngine:
    """Retrieval-Augmented Generation engine."""

    _instance: Optional["RAGEngine"] = None
    _qdrant_client: Optional[QdrantClient] = None
    _genai_client = None
    _initialized: bool = False

    def __new__(cls):
        """Singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _ensure_initialized(self):
        """Lazy initialization of RAG engine."""
        if RAGEngine._initialized:
            return

        logger.info("Initializing RAG Engine")

        # Initialize Gemini client with API key
        RAGEngine._genai_client = genai.Client(api_key=settings.gemini_api_key)

        # Initialize Qdrant client
        RAGEngine._qdrant_client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
        )

        # Ensure collection exists
        self._ensure_collection()

        RAGEngine._initialized = True
        logger.info("RAG Engine initialized successfully")

    @property
    def genai(self):
        """Get Gemini client."""
        self._ensure_initialized()
        return RAGEngine._genai_client

    @property
    def qdrant(self) -> QdrantClient:
        """Get Qdrant client."""
        self._ensure_initialized()
        return RAGEngine._qdrant_client

    @property
    def collection_name(self) -> str:
        """Get collection name."""
        return settings.qdrant_collection_name

    def _ensure_collection(self):
        """Ensure Qdrant collection exists. Uses _qdrant_client directly to avoid property recursion."""
        try:
            # Access the raw client directly — NOT self.qdrant (that would recurse)
            client = RAGEngine._qdrant_client
            collection_name = settings.qdrant_collection_name

            collections = client.get_collections().collections
            collection_names = [c.name for c in collections]

            if collection_name not in collection_names:
                logger.info(f"Creating Qdrant collection: {collection_name}")
                client.create_collection(
                    collection_name=collection_name,
                    vectors_config=VectorParams(
                        size=settings.embedding_dimension,
                        distance=Distance.COSINE,
                    ),
                )
                logger.info("Collection created successfully")
            else:
                logger.info(f"Collection {collection_name} already exists")

        except Exception as e:
            logger.error(f"Collection setup error: {e}")
            raise

    async def create_embedding(self, text: str) -> List[float]:
        """
        Create embedding vector for text using Gemini.

        Args:
            text: Text to embed

        Returns:
            Embedding vector as list of floats
        """
        try:
            # Run in thread pool to avoid blocking
            def _embed():
                result = self.genai.models.embed_content(
                    model=settings.embedding_model,
                    contents=text,
                )
                return result.embeddings[0].values

            embedding = await asyncio.to_thread(_embed)
            return embedding

        except Exception as e:
            logger.error(f"Embedding error: {e}")
            raise RuntimeError(f"Failed to create embedding: {e}")

    async def create_query_embedding(self, query: str) -> List[float]:
        """
        Create embedding for a search query.

        Args:
            query: Search query text

        Returns:
            Embedding vector
        """
        try:
            # Run in thread pool to avoid blocking
            def _embed():
                result = self.genai.models.embed_content(
                    model=settings.embedding_model,
                    contents=query,
                )
                return result.embeddings[0].values

            embedding = await asyncio.to_thread(_embed)
            return embedding

        except Exception as e:
            logger.error(f"Query embedding error: {e}")
            raise RuntimeError(f"Failed to create query embedding: {e}")

    async def index_chunks(self, chunks: List[dict]) -> int:
        """
        Index document chunks in Qdrant.

        Args:
            chunks: List of chunk dicts with 'id', 'text', and 'metadata'

        Returns:
            Number of chunks indexed
        """
        try:
            points = []

            for chunk in chunks:
                # Create embedding for chunk text
                embedding = await self.create_embedding(chunk["text"])

                # Qdrant requires unsigned int or UUID — derive a stable uint from the string id
                chunk_id_int = int(hashlib.md5(chunk["id"].encode()).hexdigest(), 16) % (2**63)

                # Create Qdrant point
                point = PointStruct(
                    id=chunk_id_int,
                    vector=embedding,
                    payload={
                        "text": chunk["text"],
                        "chunk_str_id": chunk["id"],  # keep original id in payload
                        **chunk["metadata"],
                    },
                )
                points.append(point)

            # Upsert points to Qdrant (run in thread pool)
            await asyncio.to_thread(
                self.qdrant.upsert,
                collection_name=self.collection_name,
                points=points,
            )

            logger.info(f"Indexed {len(points)} chunks")
            return len(points)

        except Exception as e:
            logger.error(f"Indexing error: {e}")
            raise RuntimeError(f"Failed to index chunks: {e}")

    async def search(
        self,
        query: str,
        top_k: int = None,
        filter_doc_id: Optional[str] = None,
    ) -> List[dict]:
        """
        Search for relevant chunks.

        Args:
            query: Search query
            top_k: Number of results (default from settings)
            filter_doc_id: Optional document ID to filter by

        Returns:
            List of matching chunks with scores
        """
        try:
            k = top_k or settings.top_k_chunks

            # Create query embedding
            query_embedding = await self.create_query_embedding(query)

            # Build filter if document ID provided
            query_filter = None
            if filter_doc_id:
                query_filter = qdrant_models.Filter(
                    must=[
                        qdrant_models.FieldCondition(
                            key="document_id",
                            match=qdrant_models.MatchValue(value=filter_doc_id),
                        )
                    ]
                )

            # Search in Qdrant using query_points (qdrant-client >= 1.7)
            response = await asyncio.to_thread(
                self.qdrant.query_points,
                collection_name=self.collection_name,
                query=query_embedding,
                query_filter=query_filter,
                limit=k,
                with_payload=True,
            )

            # Format results — response.points is a list of ScoredPoint
            chunks = []
            for result in response.points:
                chunks.append({
                    "id": result.id,
                    "text": result.payload.get("text", ""),
                    "score": result.score,
                    "metadata": {
                        key: val
                        for key, val in result.payload.items()
                        if key != "text"
                    },
                })

            logger.info(f"Found {len(chunks)} relevant chunks")
            return chunks

        except Exception as e:
            logger.error(f"Search error: {e}")
            raise RuntimeError(f"Failed to search: {e}")

    async def generate_answer(
        self,
        query: str,
        context_chunks: List[dict],
    ) -> str:
        """
        Generate answer using Gemini LLM with retrieved context.

        Args:
            query: User's question
            context_chunks: Retrieved relevant chunks

        Returns:
            Generated answer text
        """
        try:
            # Build context from chunks
            context_parts = []
            for i, chunk in enumerate(context_chunks, 1):
                filename = chunk.get("metadata", {}).get("filename", "Unknown")
                text = chunk.get("text", "")
                context_parts.append(f"[Source {i} - {filename}]\n{text}")

            context = "\n\n---\n\n".join(context_parts)

            # Create prompt
            prompt = f"""You are a helpful assistant that answers questions based on the provided document context.

CONTEXT FROM DOCUMENTS:
{context}

---

USER QUESTION: {query}

INSTRUCTIONS:
1. Answer the question based ONLY on the provided context
2. If the context doesn't contain enough information, say so clearly
3. Be concise but thorough
4. If relevant, mention which source(s) the information comes from

ANSWER:"""

            # Generate with Gemini (run in thread pool)
            def _generate():
                response = self.genai.models.generate_content(
                    model=settings.llm_model,
                    contents=prompt,
                )
                return response.text

            answer_text = await asyncio.to_thread(_generate)

            answer = answer_text.strip()
            logger.info(f"Generated answer: {answer[:100]}...")

            return answer

        except Exception as e:
            logger.error(f"Generation error: {e}")
            raise RuntimeError(f"Failed to generate answer: {e}")

    async def query(
        self,
        question: str,
        top_k: int = None,
        filter_doc_id: Optional[str] = None,
    ) -> dict:
        """
        Full RAG pipeline: search and generate answer.

        Args:
            question: User's question
            top_k: Number of chunks to retrieve
            filter_doc_id: Optional document filter

        Returns:
            Dict with answer and sources
        """
        try:
            # Search for relevant chunks
            chunks = await self.search(question, top_k, filter_doc_id)

            if not chunks:
                return {
                    "answer": "I couldn't find any relevant information in the documents to answer your question.",
                    "sources": [],
                }

            # Generate answer
            answer = await self.generate_answer(question, chunks)

            # Format sources
            sources = [
                {
                    "filename": chunk.get("metadata", {}).get("filename", "Unknown"),
                    "chunk_index": chunk.get("metadata", {}).get("chunk_index", 0),
                    "score": round(chunk.get("score", 0), 4),
                    "preview": chunk.get("text", "")[:200] + "...",
                }
                for chunk in chunks
            ]

            return {
                "answer": answer,
                "sources": sources,
            }

        except Exception as e:
            logger.error(f"Query error: {e}")
            raise

    async def delete_document(self, document_id: str) -> int:
        """
        Delete all chunks for a document.

        Args:
            document_id: Document ID to delete

        Returns:
            Number of deleted points
        """
        try:
            # Delete points with matching document_id (run in thread pool)
            await asyncio.to_thread(
                self.qdrant.delete,
                collection_name=self.collection_name,
                points_selector=qdrant_models.FilterSelector(
                    filter=qdrant_models.Filter(
                        must=[
                            qdrant_models.FieldCondition(
                                key="document_id",
                                match=qdrant_models.MatchValue(value=document_id),
                            )
                        ]
                    )
                ),
            )

            logger.info(f"Deleted chunks for document: {document_id}")
            return 1  # Qdrant doesn't return count

        except Exception as e:
            logger.error(f"Delete error: {e}")
            raise RuntimeError(f"Failed to delete document: {e}")

    async def get_collection_info(self) -> dict:
        """Get collection statistics."""
        try:
            info = await asyncio.to_thread(
                self.qdrant.get_collection,
                self.collection_name,
            )
            return {
                "name": self.collection_name,
                "vectors_count": info.indexed_vectors_count or 0,
                "points_count": info.points_count or 0,
                "status": info.status.name,
            }
        except Exception as e:
            logger.error(f"Collection info error: {e}")
            return {"error": str(e)}


# Singleton instance
rag_engine = RAGEngine()
