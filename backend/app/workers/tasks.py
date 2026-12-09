"""RQ tasks (executed by `rq worker diagnoses`)."""

from __future__ import annotations

import logging

from app.services.diagnosis import run_diagnosis as _run_diagnosis

logging.basicConfig(level=logging.INFO)


def run_diagnosis(diagnosis_id: int) -> None:
    _run_diagnosis(diagnosis_id)
