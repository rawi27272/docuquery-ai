"""FastAPI interface; workspace capability supplied via request header, not URL."""
from fastapi import FastAPI, File, UploadFile, Header, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from .config import MAX_PDF_BYTES
from .errors import DocumentError
from .service import DocumentService

def create_app(service=None):
    svc = service or DocumentService()
    app = FastAPI(title="DocuQuery AI API", version="1.0.0",
                  description="PDF parsing, retrieval and evidence-grounded question answering.")

    @app.exception_handler(DocumentError)
    async def document_error(request, exc):
        return JSONResponse(status_code=exc.status, content={"detail":str(exc)})

    def workspace(x_workspace: str = Header(..., min_length=20, max_length=100)):
        return x_workspace

    class Question(BaseModel):
        question: str = Field(min_length=3,max_length=500)
        document_ids: list[str] | None = None
        top_k: int = Field(default=4,ge=1,le=8)

    @app.get("/")
    def root():
        return {"name":"DocuQuery AI", "docs":"/docs", "health":"/health"}

    @app.get("/health")
    def health():
        return svc.health()

    @app.post("/workspaces", status_code=201)
    def new_workspace():
        return svc.create()

    @app.delete("/workspaces")
    def clear(ws=Depends(workspace)):
        return svc.clear(ws)

    @app.get("/documents")
    def list_docs(ws=Depends(workspace)):
        return svc.docs(ws)

    @app.post("/documents", status_code=201)
    def upload(file: UploadFile = File(...), ws=Depends(workspace)):
        try:
            data = file.file.read(MAX_PDF_BYTES + 1)
            if len(data) > MAX_PDF_BYTES:
                raise DocumentError("PDF exceeds the 15 MB file limit.", 413)
            return svc.upload(ws,file.filename or "document.pdf",data)
        finally:
            file.file.close()

    @app.delete("/documents/{doc_id}")
    def delete(doc_id: str, ws=Depends(workspace)):
        return svc.remove(ws,doc_id)

    @app.post("/ask")
    def ask(payload: Question, ws=Depends(workspace)):
        return svc.ask(ws,payload.question,payload.document_ids,payload.top_k)

    return app

app = create_app()
