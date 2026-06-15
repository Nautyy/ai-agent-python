"""Unit tests for OCR pass-through."""

import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ocr.document_ocr import decode_text_file, run_ocr_on_documents
from schemas import ClaimDocument


def test_prefilled_content_summary_skips_ocr():
    doc = ClaimDocument(
        file_id="F1",
        file_name="rx.txt",
        content_summary="Patient: Rajesh Kumar\nDiagnosis: Fever",
    )
    updated, logs, degraded = run_ocr_on_documents([doc])
    assert updated[0].content_summary.startswith("Patient:")
    assert not degraded
    assert "pre-filled" in logs[0]


def test_text_file_decode():
    text = "Patient: Test User"
    encoded = base64.b64encode(text.encode()).decode()
    assert decode_text_file(encoded) == text
