"""Smoke test the actual Streamlit widgets and callback navigation."""
import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

class DashboardTest(unittest.TestCase):
    def test_demo_qa_history_and_profile(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"DOC_API_URL":""}):
            from docuquery.service import DocumentService
            from docuquery.client import Client
            from docuquery.store import Store
            service=DocumentService(Store(Path(tmp)/"dashboard.db"),"lite","extractive")
            with patch("docuquery.client.Client",return_value=Client(service=service)):
                app=AppTest.from_file(str(root/"app.py"),default_timeout=30).run()
                self.assertFalse(app.exception)
                next(b for b in app.button if b.label=="Load sample research handbook").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(app.metric[0].value,"1")
                next(b for b in app.button if b.label=="Ask your documents").click().run()
                app.text_area[0].set_value("What is the minimum evaluation accuracy target?")
                next(b for b in app.button if b.label=="Find answer").click().run()
                self.assertFalse(app.exception)
                self.assertTrue(any("85 percent" in v.value for v in app.text))
                app.radio[0].set_value("Research & history").run()
                self.assertFalse(app.exception)
                self.assertEqual(app.metric[3].value,"1")
                app.radio[0].set_value("About project").run()
                self.assertFalse(app.exception)
