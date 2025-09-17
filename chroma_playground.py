import argparse
from pprint import pprint
import chromadb
import os 
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()
chroma_api_key = os.getenv("CHROMA_API_KEY")

# Init Chroma (default in-memory or server if CHROMA_SERVER_* env vars are set)
# chroma_client = chromadb.CloudClient(
#   api_key=chroma_api_key,
#   tenant='9277e225-7f59-4964-8453-a2838a7c48cc',
#   database='argo-data'
# )

chroma_client = chromadb.Client()
collection = chroma_client.get_or_create_collection("argo_data")

# Load the same embedding model used in the pipeline
model = SentenceTransformer("all-MiniLM-L6-v2")


def show_overview() -> None:
    """Print a quick overview of the collection."""
    try:
        total = collection.count()
    except Exception:
        total = 0
    print(f"Collection: argo_data | Items: {total}")


def peek_items(limit: int = 3) -> None:
    """Peek at a few stored items to verify ingestion."""
    if limit <= 0:
        return
    try:
        # Chroma doesn't have a direct 'head' call; we can use where={} with limit via get
        data = collection.get(limit=limit)
    except Exception as exc:
        print(f"Failed to fetch items: {exc}")
        return

    ids = data.get("ids", [])
    docs = data.get("documents", [])
    metas = data.get("metadatas", [])

    if not ids:
        print("No items found.")
        return

    print(f"Showing first {len(ids)} item(s):")
    for i in range(len(ids)):
        print("- id:", ids[i])
        if i < len(metas) and metas[i] is not None:
            print("  metadata:")
            pprint(metas[i])
        if i < len(docs) and docs[i] is not None:
            print("  document:")
            print("  ", (docs[i][:300] + "...") if len(docs[i]) > 300 else docs[i])


def query_chroma(query: str, n_results: int = 5) -> None:
    """Run a semantic query against argo_data and pretty-print the results."""
    if not query:
        print("Empty query.")
        return
    try:
        query_embedding = model.encode(query).tolist()
        results = collection.query(query_embeddings=[query_embedding], n_results=n_results)
    except Exception as exc:
        print(f"Query failed: {exc}")
        return

    ids = results.get("ids", [[]])[0]
    distances = results.get("distances", [[]])[0]
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]

    if not ids:
        print("No results.")
        return

    print(f"Top {len(ids)} results for: '{query}'")
    for i in range(len(ids)):
        print(f"#{i+1} id={ids[i]} distance={distances[i] if i < len(distances) else 'n/a'}")
        if i < len(metas) and metas[i] is not None:
            print("  metadata:")
            pprint(metas[i])
        if i < len(docs) and docs[i] is not None:
            print("  document:")
            print("  ", (docs[i][:300] + "...") if len(docs[i]) > 300 else docs[i])


def main() -> None:
    parser = argparse.ArgumentParser(description="Chroma playground for argo_data collection")
    parser.add_argument("--query", type=str, default="high temperature records in the Indian Ocean",
                        help="Semantic query text")
    parser.add_argument("--n", type=int, default=5, help="Number of results to return")
    parser.add_argument("--peek", type=int, default=3, help="Show this many stored items before querying")
    args = parser.parse_args()

    show_overview()
    peek_items(args.peek)
    query_chroma(args.query, args.n)


if __name__ == "__main__":
    main()