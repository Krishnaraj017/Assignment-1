import os
from typing import Dict, Any, List
import warnings

from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from langchain_community.embeddings.fastembed import FastEmbedEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain_core.documents import Document
warnings.filterwarnings('ignore', category=UserWarning, module='torch')
os.environ['TOKENIZERS_PARALLELISM'] = 'false'


class RAGManager:
    """
    Qdrant-powered RAG system for IT policy search.
    Ingests policy.txt => stores in Qdrant => supports semantic search.
    """

    def __init__(
        self,
        policy_file: str = "policy.txt",
        collection_name: str = "it_policies",
        embedding_model: str = "BAAI/bge-small-en",
        vector_size: int = 384,
    ):
        load_dotenv()
        self.policy_file = policy_file
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.vector_size = vector_size

        # Initialize Qdrant client
        self.client = QdrantClient(
            url=os.getenv("QDRANT_API_URL"),
            api_key=os.getenv("QDRANT_API_KEY"),
            prefer_grpc=False,
        )

        # Embeddings
        self.embeddings = FastEmbedEmbeddings(
            model_name=self.embedding_model,
            threads=4,
        )

        # Setup collection first
        self._setup_collection()

        # Ingest policy data if collection is empty
        self._ingest_if_required()

        # VectorStore wrapper (AFTER ingestion)
        # force_recreate=False to avoid recreating collection every time
        self.vector_store = QdrantVectorStore(
            client=self.client,
            collection_name=self.collection_name,
            embedding=self.embeddings,
        )

    def _setup_collection(self):
        """Create or load Qdrant collection"""
        if not self.client.collection_exists(self.collection_name):
            print(f"✓ Creating Qdrant collection '{self.collection_name}'...")

            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=qmodels.VectorParams(
                    size=self.vector_size,
                    distance=qmodels.Distance.COSINE,
                ),
            )
        else:
            print(
                f"✓ Using existing Qdrant collection '{self.collection_name}'")

    def _parse_policy_file(self) -> List[Document]:
        """Split policy.txt into sections and convert into LangChain Documents"""
        if not os.path.exists(self.policy_file):
            raise FileNotFoundError(
                f"Policy file not found: {self.policy_file}")

        with open(self.policy_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Split by double newlines to get sections
        sections = [sec.strip()
                    for sec in content.split("\n\n") if len(sec.strip()) > 10]

        documents = []
        for idx, section in enumerate(sections):
            lines = section.split("\n")
            title = lines[0].rstrip(":") if lines else f"Policy {idx}"

            documents.append(
                Document(
                    page_content=section,
                    metadata={
                        "policy_id": f"policy_{idx}",
                        "title": title,
                        "section_index": idx,
                    },
                )
            )

        return documents

    def _ingest_if_required(self):
        """Ingest only if collection is empty"""
        count = self.client.count(collection_name=self.collection_name).count

        if count == 0:
            print("✓ Qdrant collection is empty → ingesting policy data...")
            docs = self._parse_policy_file()

            # Create temporary vector store for ingestion
            temp_store = QdrantVectorStore(
                client=self.client,
                collection_name=self.collection_name,
                embedding=self.embeddings,
            )
            temp_store.add_documents(docs)
            print(f"✓ Ingested {len(docs)} policy sections")
        else:
            print(
                f"✓ Qdrant collection already populated with {count} documents")

    def query(self, query_text: str, n_results: int = 3) -> Dict[str, Any]:
        """Semantic search using Qdrant"""
        results = self.vector_store.similarity_search_with_score(
            query_text,
            k=n_results,
        )

        docs = []
        metas = []
        distances = []

        for doc, score in results:
            docs.append(doc.page_content)
            metas.append(doc.metadata)
            distances.append(score) 

        return {
            "documents": docs,
            "metadatas": metas,
            "distances": distances,
        }

    def get_context(self, query_text: str, n_results: int = 3) -> str:
        """Build formatted LLM-ready context"""
        results = self.query(query_text, n_results)

        if not results["documents"]:
            return "No relevant policy information found."

        context = "Relevant Policy Information:\n\n"

        for doc, meta in zip(results["documents"], results["metadatas"]):
            title = meta.get("title", "Policy")
            context += f"--- {title} ---\n{doc}\n\n"

        return context

    def reset_collection(self):
        """Delete and rebuild collection (for testing)"""
        print("⚠ Resetting Qdrant collection...")
        self.client.delete_collection(self.collection_name)
        self._setup_collection()
        self._ingest_if_required()

        # Recreate vector store
        self.vector_store = QdrantVectorStore(
            client=self.client,
            collection_name=self.collection_name,
            embedding=self.embeddings,
            force_recreate=False,
        )
