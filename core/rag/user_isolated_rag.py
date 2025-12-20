from __future__ import annotations

import logging
import time
from datetime import datetime
from pathlib import Path
from typing import TypedDict

import chromadb
from docx import Document
from llama_index.core import Document as LlamaDocument
from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.vector_stores.chroma import ChromaVectorStore
from pypdf import PdfReader

from core.common.config import Settings as AppSettings
from core.rag.llm_factory import apply_to_llamaindex

logger = logging.getLogger(__name__)


class DocumentMetadata(TypedDict, total=False):
    """Metadata associated with a document or chunk.

    Attributes:
        user_id: The owner's user identifier.
        chat_id: The chat room identifier.
        source: Original file path of the document.
        doc_id: Unique document identifier (typically filename).
        chunk_id: The chunk index within the document.
        original_name: The original filename.
    """

    user_id: str
    chat_id: str
    source: str
    doc_id: str
    chunk_id: int
    original_name: str


class SearchResult(TypedDict, total=False):
    """A single search result from document retrieval.

    Attributes:
        text: The text content of the retrieved chunk.
        source: The source document name.
        source_ref: Reference identifier (e.g., 'chunk0').
        score: Relevance score from the retrieval system.
        metadata: Additional metadata for the result.
    """

    text: str
    source: str
    source_ref: str
    score: float
    metadata: DocumentMetadata


class SourceReference(TypedDict):
    """Reference to a source document in answer generation.

    Attributes:
        source: The source document name.
        source_ref: Reference identifier (e.g., 'chunk0').
        score: Relevance score from the retrieval system.
    """

    source: str
    source_ref: str
    score: float


class AnswerResponse(TypedDict, total=False):
    """Response structure for question answering.

    Attributes:
        answer: Generated answer text (empty if not generated).
        results: List of retrieved search results.
        sources: List of source references used.
        user_id: The user identifier for the query.
        context_length: Total length of context used (in characters).
    """

    answer: str
    results: list[SearchResult]
    sources: list[SourceReference]
    user_id: str
    context_length: int


class DocumentRecord(TypedDict, total=False):
    """Record of a registered document in the system.

    Attributes:
        doc_id: Unique document identifier.
        file_path: Original file path as string.
        original_name: The original filename.
        chunk_count: Number of chunks the document was split into.
        added_at: ISO format timestamp of when document was added.
        metadata: Additional custom metadata.
    """

    doc_id: str
    filename: str
    file_path: str
    original_name: str
    chunk_count: int
    added_at: str
    metadata: dict[str, str | int | float | bool]


class UserStatus(TypedDict, total=False):
    """Status information for a specific user.

    Attributes:
        user_id: The user identifier.
        document_count: Number of documents indexed for this user.
        has_index: Whether an index exists for this user.
        documents: List of document IDs belonging to this user.
    """

    user_id: str
    document_count: int
    has_index: bool
    documents: list[str]


class GlobalStatus(TypedDict):
    """Global system status across all users.

    Attributes:
        total_users: Total number of users with indices.
        total_documents: Total number of documents across all users.
        users: List of all user IDs in the system.
    """

    total_users: int
    total_documents: int
    users: list[str]


class UserIsolatedRAG:
    """User-isolated RAG (Retrieval-Augmented Generation) system.

    This class implements a multi-tenant RAG system where each user has
    isolated document indices. Key features include:

    - Isolated indices per user (no cross-user data access)
    - No access to global docs/ directory
    - Mandatory user_id validation for all operations
    - Support for temporary session-based indices
    - MMR (Maximal Marginal Relevance) for diversity in results

    Attributes:
        _settings: Application settings instance.
        _user_indexes: Mapping of user IDs to their vector store indices.
        _user_documents: Registry of documents per user.
        _splitter: Text splitter for chunking documents.
    """

    def __init__(
        self,
    ) -> None:
        """Initialise the User-Isolated RAG system.

        Note:
            Ollama settings are sourced from environment variables via
            ``core.common.config.Settings`` (see `.env`).
        """
        # Load application settings and configure embedding model
        self._settings = AppSettings()
        apply_to_llamaindex(
            self._settings,
            # Do not apply LLM within MCP, only set embedding model
            apply_llm=False,
        )

        # Initialize persistent Chroma client
        chroma_db_path = Path(__file__).parent.parent.parent / 'chroma_db'
        chroma_db_path.mkdir(exist_ok=True)
        self._chroma_client = chromadb.PersistentClient(
            path=str(chroma_db_path),
        )

        # User-specific index storage: {user_id: VectorStoreIndex}
        self._user_indexes: dict[str, VectorStoreIndex] = {}

        # Document registry: {user_id: {doc_id: metadata}}
        self._user_documents: dict[str, dict[str, DocumentRecord]] = {}

        # Text splitter configured with chunk size and overlap settings
        self._splitter = SentenceSplitter(
            chunk_size=self._settings.chunk_size,
            chunk_overlap=self._settings.chunk_overlap,
            # Paragraph-aware splitting for better semantic coherence
            paragraph_separator='\n\n',
        )

        logger.info(
            f'UserIsolatedRAG initialised with persistent storage: {chroma_db_path}',
        )

    def _get_user_index(self, user_id: str, chat_id: str) -> VectorStoreIndex | None:
        """Retrieve a user's vector index for specific chat if it exists.

        Args:
            user_id: The user identifier.
            chat_id: The chat room identifier.

        Returns:
            The user's VectorStoreIndex for this chat, or None if not found.
        """
        index_key = f"{user_id}_{chat_id}"
        return self._user_indexes.get(index_key)

    def _ensure_user_index(self, user_id: str, chat_id: str) -> VectorStoreIndex:
        """Ensure a user has an index for specific chat, creating one if necessary.

        Args:
            user_id: The user identifier.
            chat_id: The chat room identifier.

        Returns:
            The user's VectorStoreIndex for this chat (existing or newly created).
        """
        index_key = f"{user_id}_{chat_id}"

        if index_key not in self._user_indexes:
            # Get or create persistent collection for user+chat
            collection_name = f"user_{user_id}_chat_{chat_id}"
            chroma_collection = self._chroma_client.get_or_create_collection(
                collection_name,
            )
            vector_store = ChromaVectorStore(
                chroma_collection=chroma_collection,
            )
            storage_context = StorageContext.from_defaults(
                vector_store=vector_store,
            )

            # Create index from existing collection or empty
            if chroma_collection.count() > 0:
                self._user_indexes[index_key] = VectorStoreIndex.from_vector_store(
                    vector_store,
                    storage_context=storage_context,
                )
                logger.info(
                    f"Loaded existing index for user {user_id} chat {chat_id}: "
                    f"{chroma_collection.count()} chunks",
                )

                # Rebuild document registry from ChromaDB metadata
                self._rebuild_document_registry(index_key, chroma_collection)
            else:
                self._user_indexes[index_key] = VectorStoreIndex.from_documents(
                    [],
                    storage_context=storage_context,
                )
                logger.info(
                    f"Created new persistent index for user {user_id} chat {chat_id}",
                )
                self._user_documents[index_key] = {}

        return self._user_indexes[index_key]

    def _rebuild_document_registry(self, index_key: str, chroma_collection) -> None:
        """Rebuild document registry from ChromaDB metadata.

        Args:
            index_key: The index key (user_id_chat_id).
            chroma_collection: The ChromaDB collection.
        """
        if index_key not in self._user_documents:
            self._user_documents[index_key] = {}

        # Get all metadata from collection
        results = chroma_collection.get(include=['metadatas'])

        # Extract unique doc_ids
        doc_ids = set()
        for meta in results['metadatas']:
            if meta and 'doc_id' in meta:
                doc_ids.add(meta['doc_id'])

        # Register documents
        for doc_id in doc_ids:
            if doc_id not in self._user_documents[index_key]:
                self._user_documents[index_key][doc_id] = {
                    'doc_id': doc_id,
                    'filename': doc_id,  # Use doc_id as filename
                    'chunk_count': 0,  # Will be updated if needed
                }

        logger.info(
            f"Rebuilt document registry for {index_key}: " f"{len(doc_ids)} documents",
        )

    def add_user_document(
        self,
        user_id: str,
        chat_id: str,
        file_path: Path,
        metadata: dict[str, str | int | float | bool] | None = None,
    ) -> str:
        """Add a document to a user's index for specific chat.

        Args:
            user_id: The user identifier (required).
            chat_id: The chat room identifier (required).
            file_path: Path to the document file.
            metadata: Optional additional metadata to attach to the document.

        Returns:
            The document ID (typically the filename).

        Raises:
            FileNotFoundError: If the file does not exist.
            ValueError: If no content could be extracted from the file.

        Note:
            Supported file formats: .docx, .pdf, and plain text files.
            The document is split into chunks based on configured settings.
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Use the filename (UUID) as doc_id for easy filtering
        # by file_uuid
        doc_id = file_path.name
        logger.info(
            f'[Add Document] Adding document: {doc_id} for user {user_id} chat {chat_id}',
        )

        # Read file content based on format
        suffix = file_path.suffix.lower()
        content_parts: list[str] = []
        if suffix == '.docx':
            # Read DOCX files using python-docx library
            doc = Document(str(file_path))
            para_count = 0
            table_cell_count = 0

            # Extract paragraph text
            for para in doc.paragraphs:
                if para.text and para.text.strip():
                    content_parts.append(para.text)
                    para_count += 1

            # Extract table text (common in CVs/résumés)
            for table in getattr(doc, 'tables', []):
                for row in table.rows:
                    for cell in row.cells:
                        # cell.text automatically joins paragraphs
                        if cell.text and cell.text.strip():
                            content_parts.append(cell.text)
                            table_cell_count += 1

            logger.info(
                f'[Add Document] DOCX parsed: paragraphs={para_count}, '
                f'table_cells={table_cell_count}',
            )
        elif suffix == '.pdf':
            # Read PDF files using pypdf library
            reader = PdfReader(str(file_path))
            for page in reader.pages:
                text = page.extract_text()
                if text and text.strip():
                    content_parts.append(text)
        else:
            # Plain text files: strict UTF-8 decoding (no fallbacks)
            with open(file_path, encoding='utf-8') as f:
                content = f.read()

        if suffix in {'.docx', '.pdf'}:
            content = '\n'.join(content_parts)

        if not content or not content.strip():
            raise ValueError(f"No content extracted from {file_path}")

        logger.info(
            f"[Add Document] Extracted content length: {len(content)} chars",
        )

        # Split content into chunks
        logger.info('[Add Document] Splitting content into chunks...')
        chunks = self._splitter.split_text(content)
        logger.info(f"[Add Document] Split into {len(chunks)} chunks")

        # Create LlamaIndex Documents with metadata
        docs = []
        for i, chunk in enumerate(chunks):
            doc_metadata: DocumentMetadata = DocumentMetadata(
                user_id=str(user_id),
                chat_id=str(chat_id),
                source=str(file_path),
                doc_id=str(doc_id),
                chunk_id=int(i),
                original_name=str(file_path.name),
            )

            # Add extra metadata if provided
            if metadata:
                for k, v in metadata.items():
                    doc_metadata[k] = v  # type: ignore[literal-required]

            # Use LlamaDocument to avoid clash with docx.Document
            doc = LlamaDocument(text=str(chunk), metadata=doc_metadata)
            docs.append(doc)
            logger.info(
                f"[Add Document] Successfully created document " f"for chunk {i}",
            )

        # Ensure user+chat has an index
        index = self._ensure_user_index(user_id, chat_id)

        # Insert documents into the index
        for doc in docs:
            index.insert(doc)

        # Register the document in the user+chat document registry
        index_key = f"{user_id}_{chat_id}"
        if index_key not in self._user_documents:
            self._user_documents[index_key] = {}

        self._user_documents[index_key][doc_id] = DocumentRecord(
            doc_id=doc_id,
            file_path=str(file_path),
            original_name=file_path.name,
            chunk_count=len(chunks),
            added_at=datetime.now().isoformat(),
            metadata=metadata or {},
        )

        logger.info(
            f"Added document for user {user_id} chat {chat_id}: {file_path.name} "
            f"({len(chunks)} chunks)",
        )

        return doc_id

    def _apply_mmr(
        self,
        results: list[SearchResult],
        target_k: int,
        lambda_param: float = 0.4,
    ) -> list[SearchResult]:
        """Apply MMR (Maximal Marginal Relevance) to reduce redundancy.

        MMR balances relevance and diversity by selecting results that are
        both relevant to the query and diverse from already selected results.

        Args:
            results: Initial retrieval results.
            target_k: Target number of results to return.
            lambda_param: Balance parameter between relevance and diversity.
                0.4 is the recommended value. Range: [0, 1]
                - 0 = only diversity (maximum variety)
                - 1 = only relevance (maximum similarity to query)

        Returns:
            A list of diverse results reduced to target_k items.

        Note:
            Uses a simple text-based similarity measure. Could be enhanced
            with vector-based similarity for better accuracy.
        """
        if len(results) <= target_k:
            return results

        logger.info(
            f"[MMR] Applying MMR to reduce {len(results)} results to " f"{target_k}",
        )

        # Extract texts and scores for similarity computation
        texts = [r['text'] for r in results]
        scores = [r['score'] for r in results]

        def text_similarity(t1: str, t2: str) -> float:
            """Compute simple text similarity based on word overlap.

            Args:
                t1: First text string.
                t2: Second text string.

            Returns:
                Jaccard similarity coefficient (intersection/union).
            """
            words1 = set(t1.lower().split())
            words2 = set(t2.lower().split())
            if not words1 or not words2:
                return 0.0
            intersection = len(words1 & words2)
            union = len(words1 | words2)
            return intersection / union if union > 0 else 0.0

        # MMR selection algorithm
        selected: list[SearchResult] = []
        selected_indices: list[int] = []
        remaining = list(range(len(results)))

        # First, select the highest-scoring result
        if remaining:
            best_idx = max(remaining, key=lambda i: scores[i])
            selected.append(results[best_idx])
            selected_indices.append(best_idx)
            remaining.remove(best_idx)

        # Iteratively select remaining results
        while len(selected) < target_k and remaining:
            best_score = -float('inf')
            best_candidate_idx: int | None = None

            for idx in remaining:
                # Calculate relevance using retrieval score
                relevance = scores[idx]

                # Calculate maximum similarity to already selected documents
                if selected_indices:
                    similarities = [
                        text_similarity(texts[idx], texts[sel_idx])
                        for sel_idx in selected_indices
                    ]
                    max_sim = max(similarities) if similarities else 0.0
                else:
                    max_sim = 0.0

                # MMR score = λ * relevance - (1-λ) * redundancy
                mmr_score = lambda_param * relevance - (1 - lambda_param) * max_sim

                if mmr_score > best_score:
                    best_score = mmr_score
                    best_candidate_idx = idx

            if best_candidate_idx is not None:
                selected.append(results[best_candidate_idx])
                selected_indices.append(best_candidate_idx)
                remaining.remove(best_candidate_idx)
            else:
                break

        logger.info(f"[MMR] Reduced to {len(selected)} diverse results")
        return selected

    def search_user_documents(
        self,
        user_id: str,
        chat_id: str,
        query: str,
        top_k: int = 10,
        doc_ids: list[str] | None = None,
    ) -> list[SearchResult]:
        """Search a user's documents for relevant content in specific chat.

        Args:
            user_id: The user identifier (required for security).
            chat_id: The chat room identifier (required for isolation).
            query: The search query text.
            top_k: Maximum number of results to return (default: 10).
            doc_ids: Optional list of document IDs to filter results.

        Returns:
            A list of search results, each containing text, source info,
            and relevance score.

        Raises:
            ValueError: If user_id or chat_id is not provided.

        Note:
            - All results are validated to belong to the specified user+chat.
            - MMR is applied if results exceed top_k to ensure diversity.
            - Documents not belonging to user_id+chat_id are filtered out for security.
        """
        search_start = time.time()
        logger.info(
            f"[UserRAG-Search-1] search_user_documents - user_id={user_id}, "
            f"chat_id={chat_id}, query={query[:50]}..., top_k={top_k}",
        )

        # Critical: user_id and chat_id are mandatory for security
        if not user_id:
            raise ValueError('user_id is required')
        if not chat_id:
            raise ValueError('chat_id is required')

        # Retrieve or load the user+chat's index (supports persistent indices)
        logger.info('[UserRAG-Search-2] Getting/loading user+chat index...')
        index = self._ensure_user_index(user_id, chat_id)
        if index is None:
            logger.warning(
                f"[UserRAG-Search-2] No index found for user {user_id} chat {chat_id}. "
                f"This usually means no documents have been indexed yet. "
                f"Please ensure documents are uploaded and indexed before "
                f"querying.",
            )
            return []
        logger.info(
            f"[UserRAG-Search-2] User+chat index ready in "
            f"{time.time()-search_start:.3f}s",
        )

        # Retrieve more candidates initially for MMR, but limit to avoid
        # context overflow. Upper limit reduced from 100 to 60 to reduce
        # LLM pressure
        retrieve_multiplier = getattr(
            self,
            '_settings',
            AppSettings(),
        ).retrieve_multiplier
        initial_k = min(60, top_k * retrieve_multiplier)
        logger.info(
            f"[UserRAG-Search-3] Starting retrieval with "
            f"similarity_top_k={initial_k}...",
        )
        retrieval_start = time.time()
        retriever = index.as_retriever(similarity_top_k=initial_k)
        nodes = retriever.retrieve(query)
        logger.info(
            f"[UserRAG-Search-3] Retrieval completed in "
            f"{time.time()-retrieval_start:.3f}s - got {len(nodes)} nodes",
        )

        # Critical validation: ensure all results belong to this user
        logger.info(
            '[UserRAG-Search-4] Filtering and validating results...',
        )
        filter_start = time.time()
        results: list[SearchResult] = []
        for node in nodes:
            metadata = node.metadata or {}

            # Validate user_id and chat_id for security
            if metadata.get('user_id') != user_id:
                logger.error(
                    f"SECURITY VIOLATION: Found document from different "
                    f"user! Expected: {user_id}, "
                    f"Found: {metadata.get('user_id')}",
                )
                continue  # Skip documents not belonging to this user

            if metadata.get('chat_id') != chat_id:
                logger.error(
                    f"SECURITY VIOLATION: Found document from different "
                    f"chat! Expected: {chat_id}, "
                    f"Found: {metadata.get('chat_id')}",
                )
                continue  # Skip documents not belonging to this chat

            # Filter by doc_ids if specified
            if doc_ids and metadata.get('doc_id') not in doc_ids:
                continue

            results.append(
                SearchResult(
                    text=node.text,
                    source=metadata.get('original_name', 'unknown'),
                    source_ref=f"chunk{metadata.get('chunk_id', 0)}",
                    score=node.score if hasattr(node, 'score') else 0.0,
                    metadata=DocumentMetadata(**metadata),
                ),
            )

        logger.info(
            f"[UserRAG-Search-4] Filtering completed in "
            f"{time.time()-filter_start:.3f}s - {len(results)} valid results",
        )

        # Apply MMR for diversity if we have more results than needed
        if len(results) > top_k:
            logger.info(
                '[UserRAG-Search-5] Applying MMR to reduce redundancy...',
            )
            mmr_start = time.time()
            results = self._apply_mmr(
                results,
                target_k=top_k,
                lambda_param=0.4,
            )
            logger.info(
                f"[UserRAG-Search-5] MMR completed in " f"{time.time()-mmr_start:.3f}s",
            )

        logger.info(
            f"[UserRAG-Search-6] search_user_documents total time: "
            f"{time.time()-search_start:.3f}s",
        )

        return results

    def answer_question(
        self,
        user_id: str,
        chat_id: str,
        question: str,
        top_k: int = 10,
        doc_ids: list[str] | None = None,
    ) -> AnswerResponse:
        """Retrieve relevant document segments for question answering.

        This method performs retrieval only and does not generate answers
        using LLM. The answer field is left empty for the upper-layer
        agent/service to populate.

        Args:
            user_id: The user identifier (required for security).
            chat_id: The chat identifier (required for isolation).
            question: The question to answer.
            top_k: Maximum number of retrieval results (default: 10).
            doc_ids: Optional list of document IDs to filter results.

        Returns:
            A dictionary containing:
                - answer: Empty string (to be filled by caller)
                - results: Retrieved search results
                - sources: Source references
                - user_id: The user identifier
                - context_length: Total context length in characters

        Note:
            The answer field is intentionally left empty. The calling
            agent or service is responsible for generating the final answer
            based on the retrieved context.
        """
        start = time.time()
        logger.info(
            f"[UserRAG-1] answer_question called - user_id={user_id}, "
            f"chat_id={chat_id}, top_k={top_k}, doc_ids={doc_ids}",
        )

        # Retrieve relevant documents
        logger.info('[UserRAG-2] Starting document search...')
        results = self.search_user_documents(
            user_id=user_id,
            chat_id=chat_id,
            query=question,
            top_k=top_k,
            doc_ids=doc_ids,
        )
        logger.info(
            f"[UserRAG-2] Document search completed in "
            f"{time.time()-start:.2f}s - found {len(results)} results",
        )

        if not results:
            logger.info(
                '[UserRAG-3] No results found, returning empty retrieval ' 'result',
            )
            return AnswerResponse(
                answer='',
                results=[],
                sources=[],
                user_id=user_id,
            )

        # Build context with length limit to avoid LLM timeouts
        logger.info('[UserRAG-3] Building context from results...')
        context_parts: list[str] = []
        sources: list[SourceReference] = []
        max_chars = getattr(
            self,
            '_settings',
            AppSettings(),
        ).max_context_chars
        running_len = 0
        included = 0

        for i, result in enumerate(results, 1):
            # Build context WITHOUT inline source references to prevent LLM from including them in answers
            # Only include document number and filename, NOT the source_ref (para20, etc.)
            part = f"[Document {i}] {result['source']}\n" f"{result['text']}\n"
            part_len = len(part)
            if running_len + part_len > max_chars:
                logger.info(
                    f"[UserRAG-3] Context limit reached at doc {i}: "
                    f"running={running_len}, next={part_len}, "
                    f"max={max_chars}",
                )
                break
            context_parts.append(part)
            running_len += part_len
            included += 1
            # Keep detailed source references separate for the sources list
            sources.append(
                SourceReference(
                    source=result['source'],
                    source_ref=result['source_ref'],
                    score=result['score'],
                ),
            )

        context = '\n'.join(context_parts)
        logger.info(
            f"[UserRAG-3] Context built - length={len(context)} chars, "
            f"sources={len(sources)}, included_results={included}/"
            f"{len(results)}",
        )

        # Return retrieval results with empty answer field
        total_time = time.time() - start
        logger.info(
            f"[UserRAG-6] retrieval-only answer_question completed in "
            f"{total_time:.2f}s total",
        )

        return AnswerResponse(
            answer='',
            results=results,
            sources=sources,
            user_id=user_id,
            context_length=len(context),
        )

    def list_user_documents(
        self,
        user_id: str,
        chat_id: str | None = None,
    ) -> list[DocumentRecord]:
        """List all documents registered for a specific user and chat.

        Args:
            user_id: The user identifier.
            chat_id: Optional chat identifier.

        Returns:
            A list of document records with metadata for the user.
            Returns empty list if user has no documents.
        """
        if not chat_id:
            logger.error(
                '[UserRAG] list_user_documents requires chat_id (no fallbacks)',
            )
            return []

        index_key = f"{user_id}_{chat_id}"
        if index_key not in self._user_documents:
            return []
        return list(self._user_documents[index_key].values())

    def remove_user_document(self, user_id: str, chat_id: str, doc_id: str) -> bool:
        """Remove a document from the user+chat's registry and vector index.

        Args:
            user_id: The user identifier.
            chat_id: The chat room identifier.
            doc_id: The document identifier (filename) to remove.

        Returns:
            True if the document was removed, False if not found.

        Note:
            This removes all chunks of the document from both the registry
            and the ChromaDB collection. Searches by original_name metadata.
        """
        try:
            collection_name = f"user_{user_id}_chat_{chat_id}"
            chroma_collection = self._chroma_client.get_collection(
                collection_name,
            )

            # Get all chunks with this original_name (filename)
            # Note: ChromaDB stores metadata, we search by original_name
            results = chroma_collection.get(include=['metadatas'])

            # Find chunk IDs that match the filename
            chunk_ids_to_delete = []
            for chunk_id, meta in zip(results['ids'], results['metadatas']):
                if meta and meta.get('original_name') == doc_id:
                    chunk_ids_to_delete.append(chunk_id)

            if not chunk_ids_to_delete:
                logger.warning(
                    f"No chunks found for document {doc_id} "
                    f"(user {user_id} chat {chat_id})",
                )
                return False

            # Delete all matching chunks
            chroma_collection.delete(ids=chunk_ids_to_delete)
            logger.info(
                f"Removed document {doc_id} for user {user_id} chat {chat_id}: "
                f"deleted {len(chunk_ids_to_delete)} chunks from ChromaDB",
            )

            # Remove from registry if exists
            index_key = f"{user_id}_{chat_id}"
            if index_key in self._user_documents:
                # Remove by any matching key (could be UUID or filename)
                keys_to_remove = [
                    k
                    for k, v in self._user_documents[index_key].items()
                    if k == doc_id or v.get('filename') == doc_id
                ]
                for key in keys_to_remove:
                    del self._user_documents[index_key][key]

            return True

        except Exception as e:
            logger.error(
                f"Error removing document {doc_id} from ChromaDB: {e}",
            )
            return False

    def clear_user_index(self, user_id: str, chat_id: str | None = None) -> None:
        """Clear all indices and documents for a specific user or chat.

        Args:
            user_id: The user identifier.
            chat_id: Optional chat identifier. If provided, only clears
                that chat's index. If None, clears all chats for the user.

        Note:
            This completely removes all data for the user/chat, including both
            the vector index and document registry.
        """
        if chat_id:
            # Clear specific chat
            index_key = f"{user_id}_{chat_id}"
            if index_key in self._user_indexes:
                del self._user_indexes[index_key]
            if index_key in self._user_documents:
                del self._user_documents[index_key]
            logger.info(f"Cleared data for user: {user_id}, chat: {chat_id}")
        else:
            # Clear all for user
            # Note: This assumes keys are formatted as "{user_id}_{chat_id}"
            # or just "{user_id}" for legacy/global indices
            keys_to_remove = [
                k
                for k in self._user_indexes.keys()
                if k == user_id or k.startswith(f"{user_id}_")
            ]
            for k in keys_to_remove:
                del self._user_indexes[k]

            keys_to_remove_docs = [
                k
                for k in self._user_documents.keys()
                if k == user_id or k.startswith(f"{user_id}_")
            ]
            for k in keys_to_remove_docs:
                del self._user_documents[k]

            logger.info(f"Cleared all data for user: {user_id}")

    def get_status(
        self,
        user_id: str | None = None,
        chat_id: str | None = None,
    ) -> UserStatus | GlobalStatus:
        """Retrieve status information for a user or the entire system.

        Args:
            user_id: Optional user identifier. If provided with chat_id,
                returns status for that specific user+chat combination.
            chat_id: Optional chat identifier. Used with user_id for
                specific chat status.

        Returns:
            UserStatus if user_id is provided, GlobalStatus otherwise.
        """
        if user_id:
            # Individual user status
            if chat_id:
                index_key = f"{user_id}_{chat_id}"
            else:
                # Legacy support: show first chat or all user data
                index_key = user_id

            doc_count = len(self._user_documents.get(index_key, {}))
            has_index = index_key in self._user_indexes

            return UserStatus(
                user_id=user_id,
                document_count=doc_count,
                has_index=has_index,
                documents=list(
                    self._user_documents.get(index_key, {}).keys(),
                ),
            )
        else:
            # Global system status
            return GlobalStatus(
                total_users=len(self._user_indexes),
                total_documents=sum(
                    len(docs) for docs in self._user_documents.values()
                ),
                users=list(self._user_indexes.keys()),
            )


# Global singleton instance (optional, can also create new instances each time)
_user_rag_instance: UserIsolatedRAG | None = None


def get_user_isolated_rag() -> UserIsolatedRAG:
    """Retrieve the global User-Isolated RAG singleton instance.

    Returns:
        The global UserIsolatedRAG instance, creating it if necessary.

    Note:
        This implements a lazy singleton pattern. The instance is created
        on first access and reused for subsequent calls.
    """
    global _user_rag_instance
    if _user_rag_instance is None:
        _user_rag_instance = UserIsolatedRAG()
    return _user_rag_instance


__all__ = [
    'UserIsolatedRAG',
    'get_user_isolated_rag',
]
