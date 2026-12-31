# DocuQuery AI
## Intelligent Document Processing and Retrieval System

**Developed by Raviranjan Kumar** — B.Tech CSE, NIT Calicut; M.Tech Artificial Intelligence & Data Science, NIELIT Ajmer (2025–2027).  
[GitHub profile](https://github.com/rawi27272)

DocuQuery AI is an evidence-first PDF question-answering application. Upload text PDFs, extract and index page-aware text, retrieve relevant passages, and use a Hugging Face pretrained language model to identify supported answers. Every result includes source documents, page numbers and verbatim evidence.

## Quick start — Windows + VS Code

Prerequisites: Python 3.12, VS Code with the Python extension, internet during installation, and free disk space. No GPU or paid API key needed.

1. Extract the archive; in VS Code use File → Open Folder and open the docuquery-ai folder.
2. Open Terminal → New Terminal.
3. Run this command in PowerShell:

       .\START_HERE.bat

   It installs the core packages in .venv and launches both FastAPI and Streamlit. If a browser does not open, visit http://localhost:8501.
4. Select **Load sample research handbook**, then **Ask your documents**. Ask “What is the minimum evaluation accuracy target?” The answer refers to 85 percent, page 2.
5. Stop with Ctrl+C. On later runs you can use run_windows.bat.

### Full AI mode — recommended for your portfolio

The lightweight launch uses TF-IDF and evidence excerpts. To install the complete Hugging Face + FAISS stack, run once:

       .\setup_full_ai_windows.bat

This installs CPU PyTorch, FAISS, Transformers and sentence-transformers and downloads both pretrained models to the Hugging Face cache. Internet and additional storage are necessary; allow several minutes. Then run:

       .\run_full_ai_windows.bat

The dashboard opens at http://localhost:8501. Verify the result labels **MiniLM + FAISS (hybrid)** and **Hugging Face extractive QA**. If a model is unavailable, the application reports a fallback rather than silently presenting keyword retrieval as AI. The first query may be slower while models initialize.

The batch files do not require virtual-environment activation or a PowerShell execution-policy change. A Python 3.12 installation is still required. Close unnecessary apps when running full AI on an 8 GB RAM laptop.

### Manual launch

Windows:

       py -3.12 -m venv .venv
       .\.venv\Scripts\python.exe -m pip install -r requirements.txt
       .\.venv\Scripts\python.exe scripts\start.py --mode lite

On Linux/macOS use python3 -m venv .venv and .venv/bin/python instead. Install requirements-ai.txt and run start.py --mode full for the full model pipeline. Install CPU PyTorch from its official CPU wheel index first if necessary.

To run a single-process embedded dashboard: **python -m streamlit run app.py**. To run FastAPI separately: **python -m uvicorn docuquery.api:app --host 127.0.0.1 --port 8000**. Set DOC_API_URL=http://127.0.0.1:8000 in the Streamlit environment to connect the frontend.

## Features

- Responsive dashboard with overview, PDF library, Q&A, research history, charts and developer profile.
- Multi-document upload, duplicate detection, metadata and text store, selected-document question answering, deletion and workspace reset.
- Page-aware PDF parsing, text normalization, overlapping chunks, semantic or lexical retrieval, extractive language-model QA and citations.
- Retrieval scores, exact source text, latency, JSON results and history export.
- FastAPI REST routes and Swagger docs; identical local and remote service layer.
- Sample PDF, labelled evaluation questions, test suite, GitHub Actions, Windows launchers and deployment configurations.

## Architecture

       PDF upload → PyPDF2 → Text normalization → Page-aware chunks
                                      ↓
                              SQLite text store
                                      ↓
       Question → MiniLM embeddings / TF-IDF → FAISS hybrid retrieval
                                      ↓
                   Hugging Face extractive QA / evidence excerpt
                                      ↓
                            Answer + source pages
                                      ↓
                           FastAPI ↔ Streamlit

Ingestion uses 160-word overlapping chunks (30-word overlap). Semantic retrieval uses sentence-transformers/all-MiniLM-L6-v2, normalized vectors, FAISS flat inner-product search and a small TF-IDF signal for exact terms. The semantic index is built from the selected chunks at query time, appropriate for a bounded research prototype rather than a persistent large vector database. Lite mode uses TF-IDF cosine similarity.

The pretrained deepset/minilm-uncased-squad2 model extracts answer spans from retrieved evidence. It can abstain; it does not generate free-form prose. Lite mode returns verbatim evidence. The scores are not calibrated probabilities of correctness.

## REST API

Local launch prints the API URL (normally http://127.0.0.1:8000/docs).

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Backend status and configured modes |
| POST | /workspaces | Create a workspace capability |
| POST | /documents | Upload multipart PDF |
| GET | /documents | List indexed PDFs |
| POST | /ask | Ask a question |
| DELETE | /documents/{id} | Remove PDF text and metadata |
| DELETE | /workspaces | Remove workspace |

Workspace endpoints use the random X-Workspace header returned from POST /workspaces; the UI handles it automatically.

Sample POST /ask JSON:

       {"question":"What is the evaluation accuracy target?","document_ids":null,"top_k":4}

A null document_ids value searches all workspace documents. An empty list selects none.

## GitHub publication

Target: **rawi27272/docuquery-ai**. A new repository must first be authorized using the intended GitHub account. Do not commit local SQLite databases, uploaded private PDFs, secrets, virtual environments or model caches.

With Git and GitHub CLI installed, run the following in the project root if the repository has not already been created:

       gh auth login
       gh api user --jq ".login"
       git init -b main
       git add .
       git commit -m "Build DocuQuery AI document intelligence system"
       gh repo create rawi27272/docuquery-ai --public --source . --remote origin --push

Check that gh api user returns rawi27272. If Git requests identity configuration, use your own name and email (or your GitHub noreply email). The included publish_github.ps1 also checks the signed-in account and stops if the repository already exists; it never force-pushes.

## Free deployment

### Recommended: Streamlit Community Cloud (embedded lite mode)

1. Push the repository to GitHub.
2. Sign in at https://share.streamlit.io/ with GitHub.
3. Create an app, choose rawi27272/docuquery-ai, branch main and entrypoint app.py.
4. Select Python 3.12 in Advanced settings if available. Deploy. The platform installs requirements.txt.
5. Verify sample upload and question answering on the assigned streamlit.app URL.

### Optional: Render API + Streamlit Cloud frontend

1. Sign in at https://dashboard.render.com/ and link the GitHub account.
2. Create a Blueprint using render.yaml, or a Python Web Service with free instance, build command **pip install -r requirements.txt**, start command **python -m uvicorn docuquery.api:app --host 0.0.0.0 --port $PORT**, health check /health. Confirm the resource is free before applying.
3. Open the assigned HTTPS API URL, verify /health and /docs.
4. Streamlit Cloud → Advanced settings → Secrets (or app settings), enter:

       DOC_API_URL = "https://YOUR-ACTUAL-SERVICE.onrender.com"

5. Rerun Streamlit and verify indexing, answer, and cited page. The app uses the remote FastAPI service.

Free services may sleep, restart or erase temporary storage. This project uses lite mode on free cloud, since large pretrained models may exceed memory limits. Do not assume full AI mode fits free hosting. The Dockerfile is another portable lightweight option (port 7860).

Official deployment references: [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), [Streamlit secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management), [Render web services](https://render.com/docs/web-services), [GitHub CLI quickstart](https://docs.github.com/en/github-cli/github-cli/quickstart).

## Testing and evaluation

       .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
       .\.venv\Scripts\python.exe -m unittest discover -s tests -v
       .\.venv\Scripts\python.exe scripts\evaluate.py
       .\.venv\Scripts\python.exe scripts\evaluate.py --semantic

Semantic evaluation requires full AI setup. Tests exercise parsing, overlapping chunks, invalid/encrypted/image-only PDFs, duplicate detection, workspace isolation, deletion, API calls, controlled FAISS/QA behavior and Streamlit navigation.

samples/evaluation.json contains ten labelled questions for a fictional three-page research handbook. The included result JSON files are measured sample runs (Recall@3, MRR@3, expected-answer containment, latency). The actual Hugging Face model returned "30" rather than "30 marks" for one question: the strict expected-answer containment check reports this as a miss. These results are a small synthetic smoke benchmark, not evidence of real-world accuracy. A research paper should use a larger labelled dataset, multiple baselines, exact match, token F1, retrieval metrics and error analysis.

## Data handling and limitations

- Raw PDFs are not retained by app storage. Extracted text and metadata are written to SQLite. Workspaces use random capability tokens, not URLs.
- Maximum 8 PDFs per workspace, 15 MB and 120 pages per PDF, 400,000 extracted characters and 2,500 aggregate chunks. OCR, complex layout/table reconstruction, handwritten PDFs and password-protected PDFs are not supported.
- Reset logically deletes the workspace; inactive workspaces are removed on subsequent maintenance calls after 24 hours. This is not a secure-erase guarantee; SQLite files, host logs or backups may retain information.
- Local model inference does not send document text to hosted inference providers. Remote deployment sends uploads and questions to the configured backend.
- Public hosts are for non-sensitive demos only. This prototype is not a hardened multi-user enterprise system. A production service needs authentication, monitoring, encryption, upload sandboxing, rate/resource limits and durable storage. Verify model answers against the original source.

## Developer

Raviranjan Kumar · AI/ML and software development  
B.Tech CSE — NIT Calicut  
M.Tech AI & Data Science — NIELIT Ajmer (2025–2027)  
GitHub: [rawi27272](https://github.com/rawi27272)

Pretrained model licenses and documentation: [embedding model](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), [question-answering model](https://huggingface.co/deepset/minilm-uncased-squad2).
