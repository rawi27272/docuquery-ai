"""Check the actual local model connection, then run a tiny real generation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from docuquery.local_llm import check_ollama, generate_answer

health=check_ollama()
print("Ollama local API:",health["status"],"|",health["model"],flush=True)
print(health["detail"],flush=True)
if not health["ready"]:
    raise SystemExit(1)
print("Testing a small cited answer. Please wait...",flush=True)
result=generate_answer("What is the minimum accuracy target?",[
    {"name":"diagnostic.pdf","page":1,"text":"The minimum evaluation accuracy target is 85 percent."}])
print("Model response status:",result.status,flush=True)
print("Model time:",round(result.latency_ms/1000,1),"seconds",flush=True)
print("Answer:",result.answer or "(none)",flush=True)
print(result.detail,flush=True)
raise SystemExit(0 if result.answer else 2)
