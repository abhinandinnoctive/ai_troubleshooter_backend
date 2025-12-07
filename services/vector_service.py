import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
from uuid import uuid4
from config.settings import Config

# --- Chroma Client Setup ---
chroma_client = chromadb.PersistentClient(path="./chroma_data")

# --- Embedding Function ---
# Using sentence-transformers for local embeddings (Claude doesn't provide embedding API)
embedder = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

# --- Create or Get Collection ---
collection = chroma_client.get_or_create_collection(
    name="ai_troubleshooter_memory",
    embedding_function=embedder
)

# --- Core Functions ---
def add_to_memory(error_message: str, analysis: str, function_name: str):
    """Store new issue + analysis in the vector DB."""
    doc_id = str(uuid4())
    collection.add(
        documents=[error_message],
        metadatas=[{"analysis": analysis, "function_name": function_name}],
        ids=[doc_id]
    )
    return {"status": "success", "id": doc_id}


def find_similar_issues(query: str, n_results: int = 3):
    """Find similar error messages using vector search."""
    try:
        # Check if collection has any documents
        count = collection.count()
        if count == 0:
            print("⚠️  Vector DB is empty, no similar issues found")
            return []
        
        results = collection.query(
            query_texts=[query],
            n_results=min(n_results, count)
        )
        
        if not results["documents"] or not results["documents"][0]:
            return []

        output = []
        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            output.append({
                "error_message": doc,
                "ai_analysis": meta.get("analysis", ""),
                "function_name": meta.get("function_name", "")
            })
        print(f"✅ Found {len(output)} similar issues in vector DB")
        return output
    except Exception as e:
        print(f"⚠️  Error searching vector DB: {str(e)}")
        return []
