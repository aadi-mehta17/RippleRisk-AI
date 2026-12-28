"""Install the approved public embedding model locally, then warm the index."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def main():
    from sentence_transformers import SentenceTransformer
    from src.supplier_documents import INDEX, status
    target = INDEX.parent / "models" / "all-MiniLM-L6-v2"
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", trust_remote_code=False,
                                cache_folder=str(INDEX.parent / "model-downloads"))
    model.save(str(target))
    print(status())

if __name__ == "__main__":
    main()
