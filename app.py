"""Streamlit dashboard for DocuQuery AI."""
import os
import json
from datetime import datetime
from pathlib import Path

import streamlit as st
from docuquery.client import Client
from docuquery.errors import DocumentError
from docuquery.config import MAX_DOCS

st.set_page_config(page_title="DocuQuery AI", page_icon="📑", layout="wide",
                   initial_sidebar_state="expanded")

st.markdown("""
<style>
[data-testid="stAppViewContainer"]{background:linear-gradient(135deg,#f7f9ff 0%,#eef4fa 58%,#f8fafc 100%);}
[data-testid="stSidebar"]{background:#101b31;color:#eef3ff;border-right:1px solid #223252}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] label,[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,[data-testid="stSidebar"] h4,[data-testid="stSidebar"] small{color:#e8efff!important}
[data-testid="stSidebar"] hr{border-color:#2c3c58}
[data-testid="stSidebar"] [data-testid="stRadio"] label{padding:7px 0}
[data-testid="stSidebar"] button{background:#21334e;color:#fff;border:1px solid #334863}
[data-testid="stSidebar"] button:hover{background:#324e77;color:#fff}
.block-container{max-width:1320px;padding-top:2.1rem;padding-bottom:3rem}
.hero{position:relative;overflow:hidden;display:flex;align-items:center;justify-content:space-between;gap:24px;background:linear-gradient(115deg,#101e3c,#153a60 65%,#1a636f);padding:32px;border-radius:20px;color:#fff;margin:0 0 22px;box-shadow:0 8px 30px #16335320;}
.hero h1{font-size:clamp(1.55rem,4vw,2.45rem);line-height:1.13;margin:8px 0 12px;color:white;font-weight:760;letter-spacing:-.04em}
.hero p{font-size:1rem;color:#d5e7f4;margin:0;max-width:650px;line-height:1.5}
.eyebrow{color:#75e9cd;font-size:.77rem;letter-spacing:.15em;text-transform:uppercase;font-weight:750}
.hero-graphic{flex:0 0 148px; height:130px;display:grid;place-items:center;position:relative}
.hero-graphic .paper{width:84px;height:112px;background:#fff;border-radius:9px;transform:rotate(-11deg);box-shadow:15px 13px 0 #57bda966;padding:15px}
.paper div{height:5px;background:#9db5cd;border-radius:2px;margin:9px 0}
.paper div:nth-child(1){height:10px;background:#38aa95;width:55%}.paper div:last-child{width:58%}
.paper-badge{position:absolute;right:5px;bottom:8px;border-radius:12px;padding:9px;background:#60d7b9;color:#12233b;font-size:21px;box-shadow:0 6px 12px #0003}
[data-testid="stMetric"]{background:#ffffff;border:1px solid #e2e8f1;border-radius:15px;padding:15px 18px;box-shadow:0 3px 10px #152c4b06}
[data-testid="stMetricLabel"]{color:#51708b;font-weight:600}
[data-testid="stMetricValue"]{font-weight:700;color:#132b49}
[data-testid="stVerticalBlockBorderWrapper"]{border-color:#dce4ee;background:#fff;border-radius:15px}
.stButton>button,.stDownloadButton>button,.stFormSubmitButton>button{border-radius:9px;font-weight:650}
[data-testid="stFileUploaderDropzone"]{border:1px dashed #a2bccf;border-radius:12px;background:#f6faff}
.brand{display:flex;align-items:center;gap:10px;padding:12px 0 15px;font-weight:750;color:#fff;font-size:1.25rem}
.brandmark{display:grid;place-items:center;width:38px;height:38px;background:#64dfb8;border-radius:12px;color:#10243b;font-size:25px}
.section-kicker{font-size:.75rem;letter-spacing:.08em;font-weight:700;color:#147b75;text-transform:uppercase}
.info-box{padding:15px;border:1px solid #dbe6f1;border-radius:12px;background:#f7fbff;color:#344b68;}
.avatar{background:linear-gradient(140deg,#153655,#168d88);color:white;width:84px;height:84px;border-radius:24px;display:grid;place-items:center;font-weight:800;font-size:30px;margin-bottom:14px}
@media(max-width:640px){.hero{padding:23px}.hero-graphic{display:none}.block-container{padding:1rem}}
</style>
""", unsafe_allow_html=True)

def setting(name, default=""):
    try:
        return os.getenv(name) or str(st.secrets.get(name, default))
    except Exception:
        return os.getenv(name, default)

@st.cache_resource
def get_client(url):
    return Client(url)

url = setting("DOC_API_URL")
client = get_client(url)
if "workspace" not in st.session_state:
    st.session_state.workspace = None
if "history" not in st.session_state:
    st.session_state.history = []
if "uploader_version" not in st.session_state:
    st.session_state.uploader_version = 0
if "last_result" not in st.session_state:
    st.session_state.last_result = None

def refresh_workspace():
    st.session_state.workspace = client.create()["workspace"]
    st.session_state.history = []
    st.session_state.last_result = None
    st.session_state.uploader_version += 1

def show_error(exc):
    st.error(str(exc))

try:
    if not st.session_state.workspace:
        refresh_workspace()
    try:
        docs = client.docs(st.session_state.workspace)
    except DocumentError as exc:
        if exc.status != 404:
            raise
        refresh_workspace()
        docs = []
        st.toast("Your previous workspace expired. A new one was created.")
    health = client.health()
except DocumentError as exc:
    st.error(str(exc))
    st.info("For the local FastAPI + Streamlit setup, make sure the backend process is running. Use the embedded mode for a single-process deployment.")
    if st.button("Retry"):
        st.rerun()
    st.stop()

ws = st.session_state.workspace
with st.sidebar:
    st.markdown('<div class="brand"><span class="brandmark">◈</span> DocuQuery AI</div>', unsafe_allow_html=True)
    st.caption("DOCUMENT INTELLIGENCE")
    page = st.radio("Navigation", ["Overview", "Document library", "Ask documents", "Research & history", "About project"],
                    label_visibility="collapsed", key="navigation")
    st.divider()
    st.markdown("#### Workspace")
    st.caption(f"{len(docs)} of {MAX_DOCS} document slots used")
    st.progress(len(docs)/MAX_DOCS)
    if health.get("qa_mode")=="ollama":
        llm_health=health.get("ollama",{})
        if llm_health.get("ready"):
            st.caption("Engine: Local generative AI (Ollama ready)")
            st.caption("Model: "+str(llm_health.get("model","qwen2.5:1.5b")))
        else:
            st.caption("Engine: Ollama configured · fallback available")
            st.warning(llm_health.get("detail","Local Ollama is not ready."))
    else:
        st.caption("Engine: " + ("Semantic + language-model QA (configured)" if health["retrieval_mode"]=="semantic" else "CPU-friendly QA + summaries"))
    st.caption("Connection: " + ("FastAPI backend" if url else "Embedded service"))
    with st.expander("Privacy & limits"):
        st.caption("Text and metadata are stored in an isolated workspace. Inactive workspaces are removed during maintenance calls after 24 hours. Avoid sensitive files on public hosts. Raw PDFs are not retained by the application.")
    if st.button("Reset workspace", use_container_width=True, help="Delete indexed text and clear your current history"):
        try:
            client.clear(ws)
            refresh_workspace()
            st.rerun()
        except DocumentError as exc:
            show_error(exc)
    st.divider()
    st.caption("Built by Raviranjan Kumar")
    st.markdown("[GitHub profile](https://github.com/rawi27272)")

def hero(kicker, headline, description):
    st.markdown(f'<div class="hero"><div><div class="eyebrow">{kicker}</div><h1>{headline}</h1><p>{description}</p></div><div class="hero-graphic" aria-hidden="true"><div class="paper"><div></div><div></div><div></div><div></div><div></div></div><div class="paper-badge">✓</div></div></div>', unsafe_allow_html=True)

def navigate(target):
    st.session_state.navigation = target

def metrics():
    cols = st.columns(4)
    total_chunks = sum(d["chunks"] for d in docs)
    total_pages = sum(d["pages"] for d in docs)
    for c, label, value in zip(cols, ["Indexed documents","PDF pages","Text chunks","Questions asked"],
                                [len(docs),total_pages,total_chunks,len(st.session_state.history)]):
        c.metric(label,value)

def add_demo():
    try:
        sample = Path(__file__).resolve().parent / "samples" / "Research_Handbook.pdf"
        client.upload(ws,sample.name,sample.read_bytes())
        st.toast("Sample handbook indexed.")
        st.rerun()
    except DocumentError as exc:
        show_error(exc)

def list_table():
    if not docs:
        st.info("No documents indexed yet.")
        return
    import pandas as pd
    rows = [{"Document":d["name"],"Pages":d["pages"],"Text pages":d["text_pages"],
             "Chunks":d["chunks"],"Size (KB)":round(d["size"]/1024,1)} for d in docs]
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

if page == "Overview":
    hero("Intelligent document processing", "Make your documents answer back.",
         "Extract insights from uploaded PDFs, ask precise questions, and verify every result against its source page.")
    metrics()
    st.write("")
    a,b = st.columns([1.35,1])
    with a:
        with st.container(border=True):
            st.markdown("### Get started")
            st.write("Index a text-based PDF or load the included research handbook, then ask questions across one or more selected documents.")
            st.button("Go to document library", type="primary", use_container_width=True,
                      on_click=navigate, args=("Document library",))
            if st.button("Load sample research handbook", use_container_width=True,
                         disabled=any(d["name"]=="Research_Handbook.pdf" for d in docs)):
                add_demo()
            if st.button("Ask your documents", use_container_width=True, disabled=not docs,
                         on_click=navigate,args=("Ask documents",)):
                pass
    with b:
        with st.container(border=True):
            st.markdown("### How it works")
            st.markdown("**1. Parse** — Extract selectable text with page metadata.\n\n**2. Retrieve** — Rank overlapping text chunks by similarity.\n\n**3. Answer** — Read passages with the configured QA engine.\n\n**4. Verify** — Inspect exact cited pages and text.")
    st.subheader("Recent documents")
    list_table()

elif page == "Document library":
    hero("Document workspace","Your document library",
         "Upload PDFs and prepare your private-session index for retrieval. Text extraction preserves page references.")
    metrics()
    st.write("")
    left,right=st.columns([1.2,1])
    with left:
        with st.container(border=True):
            st.subheader("Upload PDFs")
            files = st.file_uploader("Select text-based PDF files",type=["pdf"],accept_multiple_files=True,
                                     key=f"upload_{st.session_state.uploader_version}",help="15 MB per PDF; 120 pages maximum.")
            for level, message in st.session_state.pop("upload_feedback", []):
                (st.success if level == "success" else st.error)(message)
            if st.button("Process & index PDFs",type="primary",disabled=not files, use_container_width=True):
                feedback = []
                successes = 0
                for f in files:
                    try:
                        with st.spinner(f"Processing {f.name}…"):
                            client.upload(ws,f.name,f.getvalue())
                        successes += 1
                        feedback.append(("success", f"Indexed {f.name}"))
                    except DocumentError as exc:
                        feedback.append(("error", f"{f.name}: {exc}"))
                if successes:
                    st.session_state.uploader_version += 1
                    st.session_state.upload_feedback = feedback
                    st.rerun()
                for _, message in feedback:
                    st.error(message)
            st.caption("Scanned PDFs need OCR before upload. Duplicate files are detected by SHA-256.")
    with right:
        with st.container(border=True):
            st.subheader("Try the included sample")
            st.write("A fictional research handbook with project timelines, policies and evaluation facts to test source-grounded QA.")
            if st.button("Index sample handbook", use_container_width=True, disabled=any(d["name"]=="Research_Handbook.pdf" for d in docs)):
                add_demo()
            st.caption("Example: What is the minimum evaluation accuracy target?")
            st.button("Open question workspace",type="primary",use_container_width=True,disabled=not docs,
                      on_click=navigate,args=("Ask documents",))
    st.subheader("Indexed documents")
    list_table()
    if docs:
        st.write("Manage documents")
        for d in docs:
            with st.container(border=True):
                a,b=st.columns([4,1])
                with a:
                    st.text(d["name"])
                    st.caption(f'{d["pages"]} pages · {d["chunks"]} chunks · {d["text_pages"]} readable pages')
                with b:
                    if st.button("Remove",key=f'delete_{d["id"]}',use_container_width=True):
                        try:
                            client.remove(ws,d["id"])
                            st.session_state.last_result=None
                            st.session_state.history=[]
                            st.rerun()
                        except DocumentError as exc:
                            show_error(exc)

elif page == "Ask documents":
    hero("Question answering","Ask with evidence.",
         "Find relevant passages and trace results to the documents and pages they came from.")
    if not docs:
        st.info("Index a PDF first to begin.")
        st.button("Upload a document",type="primary",on_click=navigate,args=("Document library",))
    else:
        left,right=st.columns([1.55,1])
        with left:
            with st.container(border=True):
                st.subheader("Ask a question")
                labels={d["id"]:d["name"]+" · "+d["id"][:5] for d in docs}
                selected=st.multiselect("Search within", list(labels), default=list(labels),
                                        format_func=lambda x: labels[x])
                with st.form("question_form"):
                    question=st.text_area("What would you like to know?",placeholder="e.g. Summarize this document, or what is the deadline?",height=100,max_chars=500)
                    k=st.slider("Maximum source passages for questions",1,8,4,
                                help="Document summaries use up to eight relevant passages across the selected PDFs.")
                    submitted=st.form_submit_button("Find answer",type="primary",use_container_width=True)
                    summary_clicked=st.form_submit_button("Summarize selected PDFs",use_container_width=True)
                if summary_clicked:
                    question="Summarize the selected documents."
                if submitted or summary_clicked:
                    if not selected:
                        st.warning("Select at least one document.")
                    elif len(question.strip())<3:
                        st.warning("Enter a question containing at least three characters.")
                    else:
                        try:
                            with st.spinner("Reading evidence and generating a local AI answer. The first request may take a few minutes…" if health.get("qa_mode")=="ollama" else "Retrieving relevant passages and checking the evidence…"):
                                r=client.ask(ws,question,selected,k)
                            st.session_state.last_result=r
                            st.session_state.history.insert(0,{"time":datetime.now().isoformat(timespec="seconds"),**r})
                            st.session_state.history=st.session_state.history[:30]
                        except DocumentError as exc:
                            show_error(exc)
        with right:
            with st.container(border=True):
                st.subheader("Ask or summarize")
                st.write("Create a document-wide summary or ask specific questions backed by cited passages.")
                st.markdown("- Summarize this document.\n- What is the last date for registration?\n- What is the salary or application fee?\n- What are the educational qualifications?")
                st.caption("Similarity scores rank passages; they are not calibrated probabilities of correctness. Extracted text may be incomplete.")
        r=st.session_state.last_result
        if r:
            st.markdown("### Result")
            for warning in r["warnings"]:
                st.warning(warning)
            with st.container(border=True):
                st.caption(r["question"])
                if r["found"]:
                    if r["answer_mode"]=="Extractive summary":
                        st.markdown("**Document summary — key source passages**")
                        for source in r["sources"]:
                            st.markdown(f'**{source.get("topic","Key passage")}** · Page {source["page"]} [{source["citation"]}]')
                            st.text(source["text"]+(" …" if source.get("excerpt_truncated") else ""))
                    else:
                        st.markdown("**Local AI-generated draft — citations not verified**" if r.get("llm_status")=="uncited" else "**Evidence-grounded answer**")
                        st.text(r["answer"])
                    if r["answer_citation"]:
                        st.caption(f'Answer citation: [{r["answer_citation"]}] · {r["answer_mode"]}')
                else:
                    st.info(r["answer"])
                a,b,c=st.columns(3)
                a.metric("Sources",len(r["sources"]))
                b.metric("Chunks searched",r["chunks_searched"])
                c.metric("Latency",f'{r["latency_ms"]:,} ms')
                st.caption(f'Retrieval: {r["retrieval"]} · Response: {r["answer_mode"]}')
                if r.get("llm_status"):
                    st.caption(f'Local model: {r["llm_model"]} · LLM status: {r["llm_status"]} · {r["llm_latency_ms"]:,} ms')
            st.subheader("Source evidence")
            for source in r["sources"]:
                with st.expander(f'[{source["citation"]}] {source["name"]} — page {source["page"]}',
                                 expanded=source["citation"]==r["answer_citation"]):
                    if source.get("kind")=="page_excerpt":
                        st.caption("Selected page excerpt · check the original PDF for layout and complete context")
                    else:
                        st.caption(f'Retrieval score: {source["score"]:.3f} · chunk {source["number"]}')
                    st.text(source["text"])
            st.download_button("Download result (JSON)",json.dumps(r,ensure_ascii=False,indent=2),
                               "docuquery_result.json","application/json")

elif page == "Research & history":
    hero("Workspace analytics","Research history",
         "Review your recent questions, evidence sources and retrieval performance.")
    metrics()
    history=st.session_state.history
    if history:
        import pandas as pd
        st.subheader("Retrieval performance")
        recent=list(reversed(history))
        chart=pd.DataFrame({"Query":range(1,len(recent)+1),"Latency (ms)":[h["latency_ms"] for h in recent]}).set_index("Query")
        st.line_chart(chart,color="#168d88")
        st.subheader("Recent questions")
        for record in history:
            with st.expander(f'{record["time"]} · {record["question"]}'):
                st.text(record["answer"])
                st.caption(f'{record["answer_mode"]} · {len(record["sources"])} sources · {record["latency_ms"]} ms')
                for s in record["sources"]:
                    st.text(f'[{s["citation"]}] {s["name"]}, page {s["page"]}')
        st.download_button("Export history (JSON)",json.dumps(history,ensure_ascii=False,indent=2),"docuquery_history.json","application/json")
        if st.button("Clear history"):
            st.session_state.history=[]
            st.session_state.last_result=None
            st.rerun()
    else:
        st.info("Your question history and latency chart will appear after the first query.")
    st.subheader("Research methodology")
    st.markdown("Evaluate retrieval with **Recall@k** and **MRR**, and extractive QA with **Exact Match** / **token F1** on labelled question–answer pairs. See the included evaluation script and benchmark dataset; demo results are not a claim of general model accuracy.")

else:
    hero("Project & developer","Intelligent Document Processing and Retrieval System",
         "A full-stack NLP application for PDF extraction, information retrieval and evidence-grounded question answering.")
    a,b=st.columns([1,1.6])
    with a:
        with st.container(border=True):
            st.markdown('<div class="avatar">RK</div>',unsafe_allow_html=True)
            st.markdown("## Raviranjan Kumar")
            st.markdown("**AI/ML & Software Development**")
            st.write("B.Tech — Computer Science & Engineering, NIT Calicut")
            st.write("M.Tech — Artificial Intelligence & Data Science, NIELIT Ajmer (2025–2027)")
            st.write("Interested in AI/ML, natural language processing, document intelligence and practical applications of data science.")
            st.link_button("GitHub · rawi27272","https://github.com/rawi27272",use_container_width=True)
    with b:
        with st.container(border=True):
            st.subheader("Technical architecture")
            st.code("PDF → PyPDF2 → Text preprocessing → Page-aware chunks\n"
                    "                 ↓\n"
                    "SQLite document store → MiniLM embeddings → FAISS\n"
                    "                 ↓\n"
                    "Hugging Face extractive QA → Answer + page citations\n"
                    "                 ↓\n"
                    "FastAPI ↔ Streamlit dashboard",language=None)
            st.markdown("**Retrieval stack:** PyPDF2, Hugging Face, sentence-transformers, FAISS, scikit-learn.\n\n**Application:** FastAPI, Streamlit, SQLite, Python.\n\n**Fallback:** TF-IDF retrieval and verbatim evidence excerpts for resource-constrained environments.")
            st.caption("The full semantic/QA mode requires separate model installation. Text-only PDFs; no OCR. The optional local Ollama mode generates answers from retrieved evidence. Lite mode includes extractive document summaries.")
            if url:
                st.link_button("FastAPI interactive documentation",url.rstrip("/")+"/docs",use_container_width=True)
