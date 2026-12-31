"""Pre-download the CPU models; documents are never sent to a hosted inference API."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from docuquery.retrieval import embedding_model, qa_model
print("Downloading and loading MiniLM embeddings...")
embedding_model()
print("Downloading and loading the extractive QA model...")
qa_model()
print("Models cached successfully.")
