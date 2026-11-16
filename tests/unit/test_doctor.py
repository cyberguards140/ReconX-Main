import tempfile
from pathlib import Path

from reconx.core.dependency_manager.doctor import Doctor


def test_doctor_run_all():
    doc = Doctor()
    checks = doc.run_all()
    assert isinstance(checks, list)
    assert len(checks) > 0

    # Summary
    summary = doc.summary()
    assert "total" in summary
    assert "passed" in summary
    assert "failed" in summary
    assert "warned" in summary
    assert summary["total"] >= summary["passed"]

    # Report generation
    with tempfile.TemporaryDirectory() as tmpdir:
        report_file = Path(tmpdir) / "doctor_report.json"
        doc.generate_report(str(report_file))
        assert report_file.exists()
        assert report_file.stat().st_size > 0
