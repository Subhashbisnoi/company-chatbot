"""Advanced RAG module with hybrid search and re-ranking for 1buy.ai knowledge base."""

import os
from pathlib import Path
from typing import Optional, List, Tuple, Dict
from docx import Document
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document as LangchainDocument

# Optional imports for advanced features
try:
    from rank_bm25 import BM25Okapi
    HAS_BM25 = True
except ImportError:
    HAS_BM25 = False
    print("⚠️ rank_bm25 not installed. Install with: pip install rank-bm25")

try:
    from sentence_transformers import CrossEncoder
    HAS_RERANKER = True
except ImportError:
    HAS_RERANKER = False
    print("⚠️ sentence-transformers not installed. Install with: pip install sentence-transformers")


class RAGRetriever:
    """
    Advanced RAG Retriever with hybrid search and re-ranking.
    
    Features:
    - Semantic search (FAISS embeddings)
    - Keyword search (BM25)
    - Reciprocal Rank Fusion (RRF) for combining results
    - Cross-encoder re-ranking for final ranking
    """
    
    def __init__(
        self,
        docx_path: str,
        vectorstore_path: str = "data/vectorstore",
        chunk_size: int = 800,
        chunk_overlap: int = 200,
        top_k: int = 5,
        use_hybrid: bool = True,
        use_reranking: bool = True
    ):
        """
        Initialize the RAG retriever.
        
        Args:
            docx_path: Path to the 1BUY.docx knowledge base
            vectorstore_path: Path to store/load the FAISS vector store
            chunk_size: Size of text chunks for splitting
            chunk_overlap: Overlap between chunks
            top_k: Number of relevant chunks to retrieve
            use_hybrid: Enable hybrid search (semantic + BM25)
            use_reranking: Enable cross-encoder re-ranking
        """
        self.docx_path = docx_path
        self.vectorstore_path = vectorstore_path
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.top_k = top_k
        self.use_hybrid = use_hybrid and HAS_BM25
        self.use_reranking = use_reranking and HAS_RERANKER
        
        self.embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
        self.vectorstore: Optional[FAISS] = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        
        # BM25 components
        self.bm25: Optional[BM25Okapi] = None
        self.documents: List[LangchainDocument] = []
        self.tokenized_docs: List[List[str]] = []
        
        # Re-ranker
        self.reranker: Optional[CrossEncoder] = None
        if self.use_reranking:
            print("🔄 Loading cross-encoder re-ranker...")
            self.reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
            print("✅ Re-ranker loaded!")
        
    def _load_docx(self) -> str:
        """Load and extract text from the DOCX file."""
        doc = Document(self.docx_path)
        full_text = []
        
        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if text:
                full_text.append(text)
                
        # Also extract from tables if any
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_text.append(cell_text)
                if row_text:
                    full_text.append(" | ".join(row_text))
                    
        return "\n\n".join(full_text)
    
    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenization for BM25."""
        return text.lower().split()
    
    def _create_vectorstore(self) -> FAISS:
        """Create a new vector store from the document."""
        print("📚 Loading and processing 1BUY.docx...")
        raw_text = self._load_docx()
        
        # Create document chunks
        print(f"✂️ Splitting into chunks (size={self.chunk_size}, overlap={self.chunk_overlap})...")
        chunks = self.text_splitter.split_text(raw_text)
        
        # Create LangChain documents with metadata
        self.documents = [
            LangchainDocument(
                page_content=chunk,
                metadata={"source": "1BUY.docx", "chunk_id": i}
            )
            for i, chunk in enumerate(chunks)
        ]
        
        print(f"🧠 Creating embeddings for {len(self.documents)} chunks...")
        vectorstore = FAISS.from_documents(self.documents, self.embeddings)
        
        # Initialize BM25 for hybrid search
        if self.use_hybrid:
            print("📊 Initializing BM25 keyword search...")
            self.tokenized_docs = [self._tokenize(doc.page_content) for doc in self.documents]
            self.bm25 = BM25Okapi(self.tokenized_docs)
            print("✅ BM25 initialized!")
        
        # Save for future use
        Path(self.vectorstore_path).parent.mkdir(parents=True, exist_ok=True)
        vectorstore.save_local(self.vectorstore_path)
        print(f"💾 Vector store saved to {self.vectorstore_path}")
        
        return vectorstore
    
    def initialize(self, force_rebuild: bool = False) -> None:
        """
        Initialize the vector store.
        
        Args:
            force_rebuild: If True, rebuild even if cached store exists
        """
        if not force_rebuild and os.path.exists(self.vectorstore_path):
            print(f"📂 Loading existing vector store from {self.vectorstore_path}...")
            self.vectorstore = FAISS.load_local(
                self.vectorstore_path,
                self.embeddings,
                allow_dangerous_deserialization=True
            )
            
            # We need to reload documents for BM25
            if self.use_hybrid:
                print("📚 Reloading documents for BM25...")
                raw_text = self._load_docx()
                chunks = self.text_splitter.split_text(raw_text)
                self.documents = [
                    LangchainDocument(
                        page_content=chunk,
                        metadata={"source": "1BUY.docx", "chunk_id": i}
                    )
                    for i, chunk in enumerate(chunks)
                ]
                self.tokenized_docs = [self._tokenize(doc.page_content) for doc in self.documents]
                self.bm25 = BM25Okapi(self.tokenized_docs)
                print("✅ BM25 initialized!")
            
            print("✅ Vector store loaded successfully!")
        else:
            self.vectorstore = self._create_vectorstore()
    
    def _semantic_search(self, query: str, k: int = 10) -> List[Tuple[LangchainDocument, float]]:
        """Perform semantic similarity search."""
        docs_with_scores = self.vectorstore.similarity_search_with_score(query, k=k)
        return docs_with_scores
    
    def _bm25_search(self, query: str, k: int = 10) -> List[Tuple[LangchainDocument, float]]:
        """Perform BM25 keyword search."""
        if not self.bm25 or not self.documents:
            return []
        
        tokenized_query = self._tokenize(query)
        scores = self.bm25.get_scores(tokenized_query)
        
        # Get top k indices
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        
        return [(self.documents[i], scores[i]) for i in top_indices if scores[i] > 0]
    
    def _reciprocal_rank_fusion(
        self,
        semantic_results: List[Tuple[LangchainDocument, float]],
        bm25_results: List[Tuple[LangchainDocument, float]],
        k: int = 60
    ) -> List[LangchainDocument]:
        """
        Combine results using Reciprocal Rank Fusion.
        
        RRF Score = Σ 1/(k + rank)
        """
        doc_scores = {}
        
        # Score from semantic search
        for rank, (doc, _) in enumerate(semantic_results):
            doc_id = doc.metadata.get("chunk_id", id(doc))
            doc_scores[doc_id] = doc_scores.get(doc_id, 0) + 1 / (k + rank + 1)
            if doc_id not in [d.metadata.get("chunk_id") for d in doc_scores.values() if hasattr(d, 'metadata')]:
                doc_scores[doc_id] = {"score": doc_scores[doc_id], "doc": doc}
        
        # Score from BM25 search
        for rank, (doc, _) in enumerate(bm25_results):
            doc_id = doc.metadata.get("chunk_id", id(doc))
            if doc_id in doc_scores and isinstance(doc_scores[doc_id], dict):
                doc_scores[doc_id]["score"] += 1 / (k + rank + 1)
            else:
                doc_scores[doc_id] = {"score": 1 / (k + rank + 1), "doc": doc}
        
        # Sort by RRF score and return documents
        sorted_results = sorted(
            [(v["doc"], v["score"]) for v in doc_scores.values() if isinstance(v, dict)],
            key=lambda x: x[1],
            reverse=True
        )
        
        return [doc for doc, _ in sorted_results]
    
    def _rerank(self, query: str, documents: List[LangchainDocument], top_k: int = 5) -> List[LangchainDocument]:
        """Re-rank documents using cross-encoder."""
        if not self.reranker or not documents:
            return documents[:top_k]
        
        # Create query-document pairs
        pairs = [(query, doc.page_content) for doc in documents]
        
        # Get re-ranking scores
        scores = self.reranker.predict(pairs)
        
        # Sort by score and return top_k
        scored_docs = list(zip(documents, scores))
        scored_docs.sort(key=lambda x: x[1], reverse=True)
        
        return [doc for doc, _ in scored_docs[:top_k]]
    
    def retrieve(self, query: str) -> str:
        """
        Retrieve relevant context using hybrid search and re-ranking.
        
        Args:
            query: User's question
            
        Returns:
            Concatenated relevant context from the knowledge base
        """
        if self.vectorstore is None:
            raise RuntimeError("Vector store not initialized. Call initialize() first.")
        
        # Step 1: Get candidates from both search methods
        semantic_results = self._semantic_search(query, k=10)
        
        if self.use_hybrid and self.bm25:
            bm25_results = self._bm25_search(query, k=10)
            # Step 2: Combine using RRF
            candidates = self._reciprocal_rank_fusion(semantic_results, bm25_results)
        else:
            candidates = [doc for doc, _ in semantic_results]
        
        # Step 3: Re-rank if enabled
        if self.use_reranking:
            final_docs = self._rerank(query, candidates, top_k=self.top_k)
        else:
            final_docs = candidates[:self.top_k]
        
        # Combine into context string
        context_parts = []
        for i, doc in enumerate(final_docs, 1):
            context_parts.append(f"[Source {i}]\n{doc.page_content}")
            
        return "\n\n---\n\n".join(context_parts)
    

    async def aretrieve(self, query: str) -> str:
        """Async version of retrieve for FastAPI compatibility."""
        return self.retrieve(query)


# Global cache for RAG retrievers
_retrievers: Dict[str, RAGRetriever] = {}


def get_company_retriever(company_name: str) -> RAGRetriever:
    """
    Get or create a RAG retriever for a specific company.
    """
    from chatbot.company_manager import get_company_manager
    
    if company_name in _retrievers:
        return _retrievers[company_name]
    
    manager = get_company_manager()
    info = manager.get_company_info(company_name)
    
    if not info:
        # Auto-create if not exists? Or raise error?
        # For now, let's auto-create structure but we need docs to actually initialize meaningful RAG
        # If no docs, RAG might fail or be empty.
        # Let's try to initialize.
        info = manager.create_company(company_name)
    
    # Check if we have a vectorstore, if not we might need to build it from docs
    # If no docs, we can't build.
    
    # We need to find the main doc.
    # For now, let's assume there is at least one .docx or we handle empty nicely.
    # The original code assumed a specific docx_path.
    
    # Find a docx in the source_docs
    docs_dir = Path(info.docs_path)
    docx_path = None
    if docs_dir.exists():
        for f in docs_dir.glob("*.docx"):
            docx_path = str(f)
            break
            
    if not docx_path:
        # Fallback or error?
        # If we are just starting, maybe we don't have docs yet.
        # But RAGRetriever expects a docx_path.
        # We can pass None and handle it in RAGRetriever or just fail.
        # Let's assume the user will upload one.
        pass

    # Initialize retriever
    # We might need to modify RAGRetriever to handle "no docs yet" gracefully if we want to support that.
    # implementation in RAGRetriever.__init__ expects docx_path.
    
    # For now, if no docx is found, we can't really initialize a functional RAG.
    # But to prevent crashing, maybe we create a dummy one or raise a specific error.
    
    if not docx_path:
         # Check if we can use a default one for "1buy" migration
         if company_name == "1buy" and os.path.exists("1BUY.docx"):
             # Migration case: copy 1BUY.docx to company dir
             manager.save_document("1buy", open("1BUY.docx", "rb").read(), "1BUY.docx")
             docx_path = str(docs_dir / "1BUY.docx")
    
    # If still no docx_path, we can't init RAG.
    if not docx_path:
        # Return specific error or handle
        raise ValueError(f"No documents found for company '{company_name}'. Please upload a document first.")

    retriever = RAGRetriever(
        docx_path=docx_path,
        vectorstore_path=info.vectorstore_path
    )
    
    # Only initialize if vectorstore exists or we have docs to build it
    if os.path.exists(info.vectorstore_path) or docx_path:
        retriever.initialize()
        _retrievers[company_name] = retriever
        
    return retriever


def reset_company_retriever(company_name: str):
    """Remove a company's retriever from cache to force reload."""
    if company_name in _retrievers:
        del _retrievers[company_name]


