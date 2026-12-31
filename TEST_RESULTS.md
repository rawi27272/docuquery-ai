# DocuQuery AI — Verification report

Tested in a Linux/Python 3.12 execution environment with actual Python dependencies installed. Windows scripts were prepared for Python 3.12 and VS Code, but were not executed on a Windows host.

## Measured checks

- 21 automated tests passed, including real PyPDF2 parsing, workspace isolation, invalid input, API upload and retrieval, Streamlit dashboard navigation, sample indexing, answer and history.
- FAISS was tested with controlled vectors; additionally, the real MiniLM embedding model and FAISS were exercised in semantic evaluation.
- Both real Hugging Face pretrained models were successfully downloaded and loaded on CPU.
- Actual local FastAPI and Streamlit server startup and health endpoints were verified.
- The included sample is synthetic. Its ten questions are only a functional demonstration.

| Metric | Lite: TF-IDF + excerpt | Full: MiniLM + FAISS + QA model |
|---|---:|---:|
| Questions | 10 | 10 |
| Correct page Recall@3 | 100% | 100% |
| MRR@3 | 1.00 | 0.95 |
| Expected-answer string contained | 100% | 90% |
| Mean latency for sample run | 3 ms | 1,379 ms |

Semantic model answer “30” was scored as a miss for expected “30 marks”; the number was correct but the unit was absent. Latency depends on CPU, model initialization, number of pages and system load. These values are not realistic general accuracy guarantees or cross-machine performance benchmarks.

Raw measured result files: samples/lite_evaluation_results.json and samples/semantic_evaluation_results.json.

## Deployment status and limitations

Source, local launch scripts, automated CI, and free-tier deployment configuration are included. Deployment to external accounts requires authenticated GitHub and hosting-service access. Production deployment is not assumed merely from the configuration. Public demos should process non-sensitive text-based PDFs only.
