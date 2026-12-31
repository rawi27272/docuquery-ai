import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from io import BytesIO
import importlib.util
import numpy as np
from fastapi.testclient import TestClient

from docuquery.parsing import parse_pdf, make_chunks, Page, normalize_text
from docuquery.store import Store
from docuquery.service import DocumentService
from docuquery.retrieval import retrieve, semantic_scores, answer_question
from docuquery.errors import DocumentError
from docuquery.api import create_app

SAMPLE=Path(__file__).resolve().parents[1]/"samples"/"Research_Handbook.pdf"

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=Store(Path(self.tmp.name)/"test.db")
        self.svc=DocumentService(self.store,"lite","extractive")
        self.ws=self.svc.create()["workspace"]
    def tearDown(self):
        self.tmp.cleanup()
    def upload(self):
        return self.svc.upload(self.ws,"Research.pdf",SAMPLE.read_bytes())
    def test_pdf_pages(self):
        pages,total=parse_pdf(SAMPLE.read_bytes())
        self.assertEqual(total,3)
        self.assertEqual([p.number for p in pages],[1,2,3])
        self.assertIn("85 percent",pages[1].text)
    def test_invalid_pdf(self):
        with self.assertRaises(DocumentError):
            parse_pdf(b"not a pdf")
    def test_encrypted_pdf(self):
        from PyPDF2 import PdfWriter
        writer=PdfWriter();writer.add_blank_page(100,100);writer.encrypt("secret")
        buf=BytesIO();writer.write(buf)
        with self.assertRaisesRegex(DocumentError,"Password-protected"):
            parse_pdf(buf.getvalue())
    def test_blank_pdf(self):
        from PyPDF2 import PdfWriter
        writer=PdfWriter();writer.add_blank_page(100,100)
        buf=BytesIO();writer.write(buf)
        with self.assertRaisesRegex(DocumentError,"No selectable text"):
            parse_pdf(buf.getvalue())
    def test_chunk_overlap(self):
        text=" ".join(f"word{x}" for x in range(20))
        chunks=make_chunks([Page(5,text)],size=8,overlap=2)
        self.assertEqual(chunks[0].text.split()[-2:],chunks[1].text.split()[:2])
        self.assertTrue(all(c.page==5 for c in chunks))
        self.assertEqual(chunks[-1].text.split()[-1],"word19")
    def test_normalize(self):
        self.assertEqual(normalize_text("infor-\nmation\t  retrieval"),"information retrieval")
    def test_upload(self):
        doc=self.upload()
        self.assertEqual(doc["pages"],3)
        self.assertGreaterEqual(doc["chunks"],3)
        self.assertEqual(len(self.svc.docs(self.ws)),1)
    def test_duplicate(self):
        self.upload()
        with self.assertRaises(DocumentError) as error:
            self.upload()
        self.assertEqual(error.exception.status,409)
    def test_ask(self):
        doc=self.upload()
        response=self.svc.ask(self.ws,"What is the minimum evaluation accuracy target?",[doc["id"]],3)
        self.assertTrue(response["found"])
        self.assertIn("85 percent",response["answer"])
        source=response["sources"][response["answer_citation"]-1]
        self.assertEqual(source["page"],2)
        self.assertIn(response["answer"],source["text"])
    def test_no_unrelated_answer(self):
        self.upload()
        response=self.svc.ask(self.ws,"Who discovered Neptune?",None,3)
        self.assertFalse(response["found"])
    def test_scope(self):
        doc=self.upload()
        other=self.svc.create()["workspace"]
        self.assertEqual(self.svc.docs(other),[])
        with self.assertRaises(DocumentError):
            self.svc.remove(other,doc["id"])
        with self.assertRaises(DocumentError):
            self.svc.ask(other,"What is the target?",[doc["id"]],3)
    def test_delete(self):
        doc=self.upload()
        self.svc.remove(self.ws,doc["id"])
        self.assertEqual(self.store.chunks(self.ws),[])
    def test_reset(self):
        self.upload();self.svc.clear(self.ws)
        with self.assertRaises(DocumentError):
            self.svc.docs(self.ws)
    def test_empty_selection(self):
        self.upload()
        with self.assertRaises(DocumentError):
            self.svc.ask(self.ws,"What is deadline?",[],3)
    def test_workspace_expiration(self):
        with self.store.connect() as conn:
            conn.execute("UPDATE workspaces SET touched=0 WHERE id=?",(self.ws,))
        with self.assertRaises(DocumentError):
            self.svc.docs(self.ws)
    def test_semantic_fallback(self):
        self.upload()
        with patch("docuquery.retrieval.semantic_scores",side_effect=RuntimeError("offline")):
            service=DocumentService(self.store,"semantic","extractive")
            r=service.ask(self.ws,"What is the accuracy target?",None,3)
        self.assertIn("fallback",r["retrieval"])
        self.assertTrue(r["warnings"])
    @unittest.skipUnless(importlib.util.find_spec("faiss"),"Optional FAISS not installed")
    def test_faiss_with_controlled_embeddings(self):
        class FakeModel:
            def encode(self,texts,**kwargs):
                return np.array([[1,0] if "apple" in x else [0,1] for x in texts],dtype=np.float32)
        with patch("docuquery.retrieval.embedding_model",return_value=FakeModel()):
            scores=semantic_scores("apple",["apple samples","banana samples"])
        self.assertAlmostEqual(scores[0],1.)
        self.assertAlmostEqual(scores[1],0.)
    def test_hf_answer_path_with_controlled_model(self):
        hits=[{"text":"The answer is 85 percent.","score":.6}]
        with patch("docuquery.retrieval.qa_model",return_value=lambda **kw: {"answer":"85 percent","score":.9}):
            answer,rank,mode,_=answer_question("What is target?",hits,"hf")
        self.assertEqual((answer,rank,mode),("85 percent",0,"Hugging Face extractive QA"))
    def test_api_end_to_end(self):
        with TestClient(create_app(self.svc)) as api:
            self.assertEqual(api.get("/health").status_code,200)
            ws=api.post("/workspaces").json()["workspace"]
            headers={"X-Workspace":ws}
            self.assertEqual(api.get("/documents",headers=headers).json(),[])
            pdf=api.post("/documents",headers=headers,files={"file":("demo.pdf",SAMPLE.read_bytes(),"application/pdf")})
            self.assertEqual(pdf.status_code,201,pdf.text)
            doc=pdf.json()
            answer=api.post("/ask",headers=headers,json={"question":"What is the minimum evaluation accuracy target?","document_ids":[doc["id"]],"top_k":3})
            self.assertEqual(answer.status_code,200,answer.text)
            self.assertIn("85 percent",answer.json()["answer"])
            self.assertEqual(api.delete("/documents/"+doc["id"],headers=headers).status_code,200)
            self.assertEqual(api.get("/documents",headers=headers).json(),[])
            self.assertEqual(api.delete("/workspaces",headers=headers).status_code,200)
            self.assertEqual(api.get("/documents",headers=headers).status_code,404)
    def test_api_validation(self):
        with TestClient(create_app(self.svc)) as api:
            self.assertEqual(api.get("/documents").status_code,422)
            headers={"X-Workspace":self.ws}
            self.assertEqual(api.post("/ask",headers=headers,json={"question":"a"}).status_code,422)
            self.assertEqual(api.post("/documents",headers=headers,files={"file":("bad.pdf",b"bad","application/pdf")}).status_code,400)
if __name__=="__main__":
    unittest.main()
