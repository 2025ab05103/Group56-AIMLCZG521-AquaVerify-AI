"""
Member 2 Owned Unit Tests: tests/test_member2_validation.py
Author: KRISHNAGOPAL RAJAGOPAL NAIR (Reg No: 2025AA05451 | Email: 2025aa05451@wilp.bits-pilani.ac.in)
Direct unit tests for the 5-stage FreshwaterValidationEngine and BIS/CPCB/APHA standards.
"""

from pathlib import Path
from src.database.db_manager import DatabaseManager
from src.database.seed_data import seed_initial_database
from src.validation.reconciler import FreshwaterValidationEngine
from src.validation.standards import get_parameter_threshold_summary

def test_bis_threshold_summary_catalog() -> None:
    summary = get_parameter_threshold_summary()
    assert len(summary) == 8
    assert summary["nitrate_mg_l"]["permissible_max"] == 45.0
    assert summary["ph"]["acceptable_min"] == 6.5

def test_chronological_inversion_and_station_mismatch(tmp_path: Path) -> None:
    db = DatabaseManager(str(tmp_path / "m2_val.db"))
    seed_initial_database(db, force_reset=True)
    engine = FreshwaterValidationEngine(db)

    res = engine.validate_sample("FW-2026-0103")
    codes = {f.rule_code for f in res.findings}
    assert "META_STATION_MISMATCH" in codes
    assert "TIME_CHRONOLOGICAL_INVERSION" in codes
    assert res.data["validation_status"] == "FLAGGED_MISMATCH"

def test_holding_time_and_tds_ec_ratio_rules(tmp_path: Path) -> None:
    db = DatabaseManager(str(tmp_path / "m2_cross.db"))
    seed_initial_database(db, force_reset=True)
    engine = FreshwaterValidationEngine(db)

    hold_res = engine.validate_sample("FW-2026-0104")
    assert any(f.rule_code == "HOLDING_TIME_EXCEEDED" for f in hold_res.findings)

    ratio_res = engine.validate_sample("FW-2026-0106")
    assert any(f.rule_code == "CROSS_TDS_EC_RATIO_ANOMALY" for f in ratio_res.findings)
