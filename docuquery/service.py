from .config import RETRIEVAL_MODE, QA_MODE
from .errors import DocumentError
from .retrieval import retrieve, answer_question
from .summary import is_summary_request, summarize, recruitment_evidence
from .local_llm import generate_answer, check_ollama
from .store import Store
import time

class DocumentService:
    def __init__(self, store=None, retrieval_mode=RETRIEVAL_MODE, qa_mode=QA_MODE):
        self.store = store or Store()
        self.retrieval_mode = retrieval_mode
        self.qa_mode = qa_mode

    def health(self):
        result={"status":"ok", "retrieval_mode":self.retrieval_mode, "qa_mode":self.qa_mode}
        if self.qa_mode=="ollama":
            result["ollama"]=check_ollama()
        return result

    def create(self):
        return {"workspace": self.store.create_workspace()}

    def docs(self, workspace):
        return self.store.list_documents(workspace)

    def upload(self, workspace, filename, data):
        return self.store.upload(workspace, filename, data)

    def remove(self, workspace, doc_id):
        self.store.delete_document(workspace, doc_id)
        return {"status":"deleted"}

    def clear(self, workspace):
        self.store.delete_workspace(workspace)
        return {"status":"deleted"}

    def ask(self, workspace, question, document_ids=None, top_k=4):
        question = question.strip()
        if not 3 <= len(question) <= 500:
            raise DocumentError("Question must be between 3 and 500 characters.")
        if not 1 <= top_k <= 8:
            raise DocumentError("Number of sources must be between 1 and 8.")
        started = time.perf_counter()
        chunks = self.store.chunks(workspace, document_ids)
        if not chunks:
            raise DocumentError("Upload and select at least one indexed PDF.")
        if is_summary_request(question):
            answer,hits = summarize(chunks, max_sources=8)
            retrieval, answer_mode, rank = "Document-wide summary", "Extractive summary", None
            w1 = w2 = None
        else:
            # Recruitment notices often contain tabular dates, fees and salary.
            # Prefer complete source excerpts for these recognizable requests.
            direct,source = recruitment_evidence(question,chunks)
            if direct:
                hits=[source]
                answer,rank,answer_mode=direct,0,"Topic-based evidence excerpt"
                retrieval,w1,w2="Document topic extraction",None,None
            else:
                hits, retrieval, w1 = retrieve(question, chunks, self.retrieval_mode, top_k)
                answer, rank, answer_mode, w2 = answer_question(question, hits, self.qa_mode)
        generation=None
        if self.qa_mode == "ollama" and hits:
            generation=generate_answer(question,hits)
            if generation.answer:
                answer,rank=generation.answer,None
                answer_mode="Local generative AI (Ollama)" if generation.status=="cited" else "Local generative AI draft (unverified citations)"
                w2=generation.detail
            else:
                w2=generation.detail+" Showing extractive evidence instead."
        sources = [dict(hit, citation=i+1) for i, hit in enumerate(hits)]
        return {
            "question":question,
            "answer":answer or "I could not find a sufficiently supported answer in the selected documents.",
            "found": bool(answer),
            "answer_mode":answer_mode,
            "answer_citation": rank+1 if rank is not None else None,
            "retrieval":retrieval,
            "sources":sources,
            "latency_ms":round((time.perf_counter()-started)*1000),
            "chunks_searched":len(chunks),
            "warnings":[w for w in (w1,w2) if w],
            "llm_status":generation.status if generation else None,
            "llm_model":generation.model if generation else None,
            "llm_latency_ms":generation.latency_ms if generation else None,
        }
