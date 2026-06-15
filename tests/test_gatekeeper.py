"""Unit tests for gatekeeper document validation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from schemas import ClaimDocument, ClaimSubmission
from validators.document_validator import validate_documents


def _submission(docs, category="CONSULTATION"):
    return ClaimSubmission(
        member_id="EMP001",
        policy_id="PLUM_GHI_2024",
        claim_category=category,
        treatment_date="2024-11-01",
        claimed_amount=1500,
        documents=docs,
    )


def test_missing_hospital_bill():
    docs = [
        ClaimDocument(file_id="F1", file_name="rx.jpg", actual_type="PRESCRIPTION"),
        ClaimDocument(file_id="F2", file_name="rx2.jpg", actual_type="PRESCRIPTION"),
    ]
    result = validate_documents(_submission(docs))
    assert not result.passed
    assert "HOSPITAL" in result.message.upper() or "Hospital" in result.message


def test_patient_mismatch():
    docs = [
        ClaimDocument(
            file_id="F1",
            actual_type="PRESCRIPTION",
            patient_name_on_doc="Rajesh Kumar",
        ),
        ClaimDocument(
            file_id="F2",
            actual_type="HOSPITAL_BILL",
            patient_name_on_doc="Arjun Mehta",
        ),
    ]
    result = validate_documents(_submission(docs))
    assert not result.passed
    assert "Rajesh" in result.message and "Arjun" in result.message


def test_patient_not_on_member_roster():
    docs = [
        ClaimDocument(
            file_id="F1",
            file_name="dental_bill_priya.jpg",
            actual_type="HOSPITAL_BILL",
            patient_name_on_doc="Priya Singh",
        ),
    ]
    result = validate_documents(_submission(docs, category="DENTAL"))
    assert not result.passed
    assert "EMP001" in result.message
    assert "EMP002" in result.message
    assert "Priya Singh" not in result.message
    assert "Sunita Kumar" not in result.message
    assert "Rajesh Kumar" not in result.message


def test_primary_member_can_claim_for_dependent():
    docs = [
        ClaimDocument(
            file_id="F1",
            actual_type="HOSPITAL_BILL",
            patient_name_on_doc="Arjun Kumar",
        ),
    ]
    result = validate_documents(_submission(docs, category="DENTAL"))
    assert result.passed


def test_dependent_member_own_documents():
    submission = ClaimSubmission(
        member_id="DEP002",
        policy_id="PLUM_GHI_2024",
        claim_category="DENTAL",
        treatment_date="2024-10-15",
        claimed_amount=12000,
        documents=[
            ClaimDocument(
                file_id="F1",
                actual_type="HOSPITAL_BILL",
                patient_name_on_doc="Arjun Kumar",
            ),
        ],
    )
    result = validate_documents(submission)
    assert result.passed


def test_same_patient_with_ocr_whitespace_variants():
    docs = [
        ClaimDocument(
            file_id="F1",
            actual_type="PRESCRIPTION",
            content_summary="**Patient Name:** Rajesh Kumar\nDiagnosis: Viral Fever",
        ),
        ClaimDocument(
            file_id="F2",
            actual_type="HOSPITAL_BILL",
            content_summary="Patient:  Rajesh Kumar\nTotal Amount: Rs 1500",
        ),
    ]
    result = validate_documents(_submission(docs))
    assert result.passed


def test_blurry_pharmacy_bill_marked_unreadable():
    docs = [
        ClaimDocument(
            file_id="F1",
            file_name="blurry_pharmacy_bill.jpg",
            actual_type="PHARMACY_BILL",
            mime_type="image/jpeg",
            file_content_base64="fake",
            content_summary="Some garbled text without patient or amounts",
            content_source="groq_vision",
        ),
    ]
    result = validate_documents(_submission(docs, category="PHARMACY"))
    assert not result.passed
    assert "could not be read" in result.message.lower()
    assert "blurry_pharmacy_bill.jpg" in result.message
    assert "re-upload" in result.message.lower()
