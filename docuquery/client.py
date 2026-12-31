"""Identical interface for embedded and HTTP deployments."""
import httpx
from urllib.parse import urlsplit
from .errors import DocumentError
from .service import DocumentService

class Client:
    def __init__(self, url="", service=None):
        self.url = url.rstrip("/")
        self.service = service if service is not None else (DocumentService() if not url else None)

    def _call(self, method, endpoint, workspace=None, **kwargs):
        headers = {"X-Workspace":workspace} if workspace else {}
        try:
            response = httpx.request(method, self.url+endpoint, headers=headers, timeout=300 if endpoint=="/ask" else 30, trust_env=urlsplit(self.url).hostname not in ("127.0.0.1","localhost","::1"), **kwargs)
        except httpx.TimeoutException as exc:
            raise DocumentError("Backend response timed out. For local AI, wait for the model and try a shorter question.", 504) from exc
        except httpx.HTTPError as exc:
            raise DocumentError("Backend is unavailable. Check the API URL and server.", 503) from exc
        if not response.is_success:
            try:
                detail = response.json().get("detail", "API request failed.")
            except ValueError:
                detail = "API request failed."
            raise DocumentError(str(detail), response.status_code)
        return response.json()

    def health(self):
        return self._call("GET","/health") if self.url else self.service.health()
    def create(self):
        return self._call("POST","/workspaces") if self.url else self.service.create()
    def docs(self, ws):
        return self._call("GET","/documents",ws) if self.url else self.service.docs(ws)
    def upload(self,ws,name,data):
        return self._call("POST","/documents",ws,files={"file":(name,data,"application/pdf")}) if self.url else self.service.upload(ws,name,data)
    def remove(self,ws,doc):
        return self._call("DELETE",f"/documents/{doc}",ws) if self.url else self.service.remove(ws,doc)
    def clear(self,ws):
        return self._call("DELETE","/workspaces",ws) if self.url else self.service.clear(ws)
    def ask(self,ws,question,document_ids,top_k):
        return self._call("POST","/ask",ws,json={"question":question,"document_ids":document_ids,"top_k":top_k}) if self.url else self.service.ask(ws,question,document_ids,top_k)
