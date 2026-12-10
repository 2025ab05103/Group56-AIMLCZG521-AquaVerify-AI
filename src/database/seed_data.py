"""
Member 1 Owned File: src/database/seed_data.py
Author: MOHAN RAO D (Reg No: 2025AB05103 | Email: 2025ab05103@wilp.bits-pilani.ac.in) — Coordinator
Authorized synthetic dataset of Indian freshwater monitoring stations, field samples,
and laboratory records covering compliant baselines, out-of-range anomalies,
timestamp inversions, holding-time exceedances, station mismatches, and pending samples.
No real PII or proprietary lab data is used.
"""

from __future__ import annotations

from .db_manager import DatabaseManager
from .schemas import FieldSampleRecord, LabResultRecord


SYNTHETIC_STATIONS = [
    {
        "station_id": "STN-GANGA-01",
        "station_name": "Haridwar Upstream Monitoring Pier",
        "basin_name": "Ganga Basin",
        "water_body_type": "River",
        "designated_class": "CPCB_CLASS_A",
        "latitude": 29.9560,
        "longitude": 78.1710,
    },
    {
        "station_id": "STN-YAMUNA-02",
        "station_name": "Okhla Barrage Intake Point",
        "basin_name": "Yamuna Basin",
        "water_body_type": "River",
        "designated_class": "CPCB_CLASS_C",
        "latitude": 28.5441,
        "longitude": 77.3125,
    },
    {
        "station_id": "STN-CAUVERY-03",
        "station_name": "KRS Reservoir North Outflow",
        "basin_name": "Cauvery Basin",
        "water_body_type": "Reservoir",
        "designated_class": "CPCB_CLASS_B",
        "latitude": 12.4214,
        "longitude": 76.5728,
    },
    {
        "station_id": "STN-CHILIKA-04",
        "station_name": "Daya River Freshwater Tributary Inlet",
        "basin_name": "Mahanadi-Chilika Basin",
        "water_body_type": "Lake",
        "designated_class": "CPCB_CLASS_B",
        "latitude": 19.8450,
        "longitude": 85.4780,
    },
]

SYNTHETIC_FIELD_SAMPLES = [
    # 1. Clean compliant sample
    FieldSampleRecord(
        sample_id="FW-2026-0101",
        station_id="STN-GANGA-01",
        water_body_type="River",
        collection_time="2026-11-10T08:30:00Z",
        collector_name="Field_Team_North",
        preserved_properly=True,
        field_temp_c=18.5,
        notes="Clear mountain flow, cold-chain 4C intact.",
    ),
    # 2. Out-of-range physicochemical parameters (alkaline pH, hypoxic DO, high nitrate & turbidity)
    FieldSampleRecord(
        sample_id="FW-2026-0102",
        station_id="STN-YAMUNA-02",
        water_body_type="River",
        collection_time="2026-11-10T09:15:00Z",
        collector_name="Field_Team_Central",
        preserved_properly=True,
        field_temp_c=27.2,
        notes="Foaming observed near storm-drain confluence.",
    ),
    # 3. Timestamp mismatch & chronological inversion (lab analysis recorded BEFORE collection time + wrong reported station)
    FieldSampleRecord(
        sample_id="FW-2026-0103",
        station_id="STN-CAUVERY-03",
        water_body_type="Reservoir",
        collection_time="2026-11-11T14:20:00Z",
        collector_name="Field_Team_South",
        preserved_properly=True,
        field_temp_c=23.0,
        notes="Afternoon grab sample at 1.5m depth.",
    ),
    # 4. Holding-time violation (>48h delay for unpreserved BOD/Nitrate sample)
    FieldSampleRecord(
        sample_id="FW-2026-0104",
        station_id="STN-CAUVERY-03",
        water_body_type="Reservoir",
        collection_time="2026-11-08T07:00:00Z",
        collector_name="Field_Team_South",
        preserved_properly=False,
        field_temp_c=24.4,
        notes="Ice-pack depleted during transit delay.",
    ),
    # 5. Field sample awaiting lab result submission (used in Multi-Turn Use Case UC-4)
    FieldSampleRecord(
        sample_id="FW-2026-0105",
        station_id="STN-YAMUNA-02",
        water_body_type="River",
        collection_time="2026-11-12T07:15:00Z",
        collector_name="Field_Team_Central",
        preserved_properly=True,
        field_temp_c=25.1,
        notes="Morning composite grab sample awaiting lab entry.",
    ),
    # 6. Cross-parameter TDS vs Electrical Conductivity anomaly (instrument calibration drift)
    FieldSampleRecord(
        sample_id="FW-2026-0106",
        station_id="STN-CAUVERY-03",
        water_body_type="Reservoir",
        collection_time="2026-11-12T09:00:00Z",
        collector_name="Field_Team_South",
        preserved_properly=True,
        field_temp_c=22.8,
        notes="Routine weekly reservoir intake check.",
    ),
    # 7. Compliant tributary lake sample
    FieldSampleRecord(
        sample_id="FW-2026-0107",
        station_id="STN-CHILIKA-04",
        water_body_type="Lake",
        collection_time="2026-11-12T10:00:00Z",
        collector_name="Field_Team_East",
        preserved_properly=True,
        field_temp_c=26.0,
        notes="Freshwater inflow post-monsoon baseline.",
    ),
]

SYNTHETIC_LAB_RESULTS = [
    LabResultRecord(
        sample_id="FW-2026-0101",
        reported_station_id="STN-GANGA-01",
        reported_collection_time="2026-11-10T08:30:00Z",
        lab_received_time="2026-11-10T11:00:00Z",
        analysis_time="2026-11-10T12:15:00Z",
        analyst_id="LAB-RISHIKESH-02",
        parameters={
            "ph": 7.4,
            "dissolved_oxygen_mg_l": 8.2,
            "turbidity_ntu": 2.1,
            "nitrate_mg_l": 6.4,
            "tds_mg_l": 245.0,
            "conductivity_us_cm": 380.0,
            "bod_mg_l": 1.4,
            "temperature_c": 19.0,
        },
    ),
    LabResultRecord(
        sample_id="FW-2026-0102",
        reported_station_id="STN-YAMUNA-02",
        reported_collection_time="2026-11-10T09:15:00Z",
        lab_received_time="2026-11-10T12:00:00Z",
        analysis_time="2026-11-10T14:10:00Z",
        analyst_id="LAB-DELHI-04",
        parameters={
            "ph": 9.6,
            "dissolved_oxygen_mg_l": 2.3,
            "turbidity_ntu": 44.0,
            "nitrate_mg_l": 68.5,
            "tds_mg_l": 1420.0,
            "conductivity_us_cm": 2150.0,
            "bod_mg_l": 19.5,
            "temperature_c": 28.0,
        },
    ),
    LabResultRecord(
        sample_id="FW-2026-0103",
        reported_station_id="STN-GANGA-01",  # Station mismatch! Actual is STN-CAUVERY-03
        reported_collection_time="2026-11-11T08:00:00Z",  # Collection time mismatch! Actual is 14:20:00Z
        lab_received_time="2026-11-11T10:30:00Z",
        analysis_time="2026-11-11T11:45:00Z",  # Chronological inversion! 11:45 < actual 14:20
        analyst_id="LAB-MYSURU-01",
        parameters={
            "ph": 7.6,
            "dissolved_oxygen_mg_l": 6.9,
            "turbidity_ntu": 3.4,
            "nitrate_mg_l": 11.2,
            "tds_mg_l": 310.0,
            "conductivity_us_cm": 475.0,
            "bod_mg_l": 2.1,
            "temperature_c": 23.5,
        },
    ),
    LabResultRecord(
        sample_id="FW-2026-0104",
        reported_station_id="STN-CAUVERY-03",
        reported_collection_time="2026-11-08T07:00:00Z",
        lab_received_time="2026-11-12T08:30:00Z",
        analysis_time="2026-11-12T10:30:00Z",  # 99.5 hours after collection (> 48h APHA limit)
        analyst_id="LAB-MYSURU-01",
        parameters={
            "ph": 7.2,
            "dissolved_oxygen_mg_l": 6.1,
            "turbidity_ntu": 4.2,
            "nitrate_mg_l": 18.0,
            "tds_mg_l": 340.0,
            "conductivity_us_cm": 520.0,
            "bod_mg_l": 2.8,
            "temperature_c": 24.0,
        },
    ),
    LabResultRecord(
        sample_id="FW-2026-0106",
        reported_station_id="STN-CAUVERY-03",
        reported_collection_time="2026-11-12T09:00:00Z",
        lab_received_time="2026-11-12T11:30:00Z",
        analysis_time="2026-11-12T13:00:00Z",
        analyst_id="LAB-MYSURU-02",
        parameters={
            "ph": 7.5,
            "dissolved_oxygen_mg_l": 7.1,
            "turbidity_ntu": 2.9,
            "nitrate_mg_l": 9.8,
            "tds_mg_l": 480.0,
            "conductivity_us_cm": 310.0,  # TDS/EC = 1.55 (physically implausible; normal is 0.50-0.90)
            "bod_mg_l": 1.9,
            "temperature_c": 23.1,
        },
    ),
    LabResultRecord(
        sample_id="FW-2026-0107",
        reported_station_id="STN-CHILIKA-04",
        reported_collection_time="2026-11-12T10:00:00Z",
        lab_received_time="2026-11-12T13:00:00Z",
        analysis_time="2026-11-12T15:20:00Z",
        analyst_id="LAB-BHUBANESWAR-01",
        parameters={
            "ph": 7.3,
            "dissolved_oxygen_mg_l": 7.4,
            "turbidity_ntu": 3.8,
            "nitrate_mg_l": 12.0,
            "tds_mg_l": 390.0,
            "conductivity_us_cm": 600.0,
            "bod_mg_l": 2.2,
            "temperature_c": 25.8,
        },
    ),
]


def seed_initial_database(db: DatabaseManager, force_reset: bool = False) -> bool:
    """Populates synthetic stations, samples, and lab records if the database is empty."""
    if force_reset:
        with db.connection() as conn:
            for tbl in (
                "validation_flags",
                "review_queue",
                "lab_results",
                "field_samples",
                "sampling_stations",
                "conversation_turns",
                "conversation_sessions",
                "action_audit_log",
            ):
                conn.execute(f"DELETE FROM {tbl}")

    existing = db.list_stations()
    if existing and not force_reset:
        return False

    for station in SYNTHETIC_STATIONS:
        db.upsert_station(station)
    for sample in SYNTHETIC_FIELD_SAMPLES:
        db.register_field_sample(sample, session_id="SYSTEM_SEED")
    for lab in SYNTHETIC_LAB_RESULTS:
        db.insert_lab_result(lab, session_id="SYSTEM_SEED")
    return True
