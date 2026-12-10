"""
Member 2 Owned File: src/validation/standards.py
Author: KRISHNAGOPAL RAJAGOPAL NAIR (Reg No: 2025AA05451 | Email: 2025aa05451@wilp.bits-pilani.ac.in)
Freshwater quality thresholds, instrument physical plausibility limits,
APHA 24th Ed. holding-time windows, and cited BIS IS 10500:2012 / CPCB Class A-C
guideline passages used for both deterministic validation and local retrieval.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class ParameterSpec:
    canonical_key: str
    display_name: str
    unit: str
    physical_min: float
    physical_max: float
    acceptable_min: Optional[float]
    acceptable_max: Optional[float]
    permissible_max: Optional[float]
    max_holding_hours_preserved: float
    max_holding_hours_unpreserved: float
    standard_citation: str


FRESHWATER_PARAMETER_SPECS: Dict[str, ParameterSpec] = {
    "ph": ParameterSpec(
        canonical_key="ph",
        display_name="pH",
        unit="pH units",
        physical_min=0.0,
        physical_max=14.0,
        acceptable_min=6.5,
        acceptable_max=8.5,
        permissible_max=8.5,
        max_holding_hours_preserved=6.0,
        max_holding_hours_unpreserved=6.0,
        standard_citation="BIS IS 10500:2012 Table 1 & CPCB Class A-C (6.5–8.5)",
    ),
    "dissolved_oxygen_mg_l": ParameterSpec(
        canonical_key="dissolved_oxygen_mg_l",
        display_name="Dissolved Oxygen (DO)",
        unit="mg/L",
        physical_min=0.0,
        physical_max=20.0,
        acceptable_min=5.0,
        acceptable_max=14.5,
        permissible_max=14.5,
        max_holding_hours_preserved=8.0,
        max_holding_hours_unpreserved=4.0,
        standard_citation="CPCB Surface Water Class B/C (DO >= 5.0 mg/L) & APHA 4500-O",
    ),
    "turbidity_ntu": ParameterSpec(
        canonical_key="turbidity_ntu",
        display_name="Turbidity",
        unit="NTU",
        physical_min=0.0,
        physical_max=4000.0,
        acceptable_min=0.0,
        acceptable_max=5.0,
        permissible_max=10.0,
        max_holding_hours_preserved=48.0,
        max_holding_hours_unpreserved=24.0,
        standard_citation="BIS IS 10500:2012 Table 1 (Acceptable <= 1-5 NTU; Permissible <= 10 NTU) & APHA 2130-B",
    ),
    "nitrate_mg_l": ParameterSpec(
        canonical_key="nitrate_mg_l",
        display_name="Nitrate (as NO3)",
        unit="mg/L",
        physical_min=0.0,
        physical_max=1000.0,
        acceptable_min=0.0,
        acceptable_max=45.0,
        permissible_max=45.0,
        max_holding_hours_preserved=96.0,
        max_holding_hours_unpreserved=48.0,
        standard_citation="BIS IS 10500:2012 Table 2 (Max 45 mg/L, no relaxation) & APHA 4500-NO3",
    ),
    "tds_mg_l": ParameterSpec(
        canonical_key="tds_mg_l",
        display_name="Total Dissolved Solids (TDS)",
        unit="mg/L",
        physical_min=0.0,
        physical_max=50000.0,
        acceptable_min=0.0,
        acceptable_max=500.0,
        permissible_max=2000.0,
        max_holding_hours_preserved=168.0,
        max_holding_hours_unpreserved=72.0,
        standard_citation="BIS IS 10500:2012 Table 1 (Acceptable <= 500 mg/L; Permissible <= 2000 mg/L)",
    ),
    "conductivity_us_cm": ParameterSpec(
        canonical_key="conductivity_us_cm",
        display_name="Electrical Conductivity (EC)",
        unit="uS/cm",
        physical_min=1.0,
        physical_max=80000.0,
        acceptable_min=10.0,
        acceptable_max=1000.0,
        permissible_max=2250.0,
        max_holding_hours_preserved=168.0,
        max_holding_hours_unpreserved=72.0,
        standard_citation="CPCB Freshwater Irrigation/Surface Guideline (<= 1000-2250 uS/cm) & APHA 2510-B",
    ),
    "bod_mg_l": ParameterSpec(
        canonical_key="bod_mg_l",
        display_name="Biochemical Oxygen Demand (BOD, 5-day 20C)",
        unit="mg/L",
        physical_min=0.0,
        physical_max=2000.0,
        acceptable_min=0.0,
        acceptable_max=3.0,
        permissible_max=5.0,
        max_holding_hours_preserved=48.0,
        max_holding_hours_unpreserved=24.0,
        standard_citation="CPCB Designated Best Use Class B (BOD <= 3.0 mg/L) & APHA 5210-B (48h max holding)",
    ),
    "temperature_c": ParameterSpec(
        canonical_key="temperature_c",
        display_name="Water Temperature",
        unit="C",
        physical_min=-2.0,
        physical_max=60.0,
        acceptable_min=4.0,
        acceptable_max=32.0,
        permissible_max=35.0,
        max_holding_hours_preserved=24.0,
        max_holding_hours_unpreserved=12.0,
        standard_citation="CPCB Thermal Discharge / Surface Freshwater Ecology Limit (<= 32-35 C)",
    ),
}

PARAMETER_SYNONYMS: Dict[str, str] = {
    "ph": "ph",
    "do": "dissolved_oxygen_mg_l",
    "dissolved oxygen": "dissolved_oxygen_mg_l",
    "dissolved_oxygen": "dissolved_oxygen_mg_l",
    "dissolved_oxygen_mg_l": "dissolved_oxygen_mg_l",
    "turbidity": "turbidity_ntu",
    "turbidity_ntu": "turbidity_ntu",
    "ntu": "turbidity_ntu",
    "nitrate": "nitrate_mg_l",
    "no3": "nitrate_mg_l",
    "nitrate_mg_l": "nitrate_mg_l",
    "tds": "tds_mg_l",
    "total dissolved solids": "tds_mg_l",
    "tds_mg_l": "tds_mg_l",
    "ec": "conductivity_us_cm",
    "conductivity": "conductivity_us_cm",
    "electrical conductivity": "conductivity_us_cm",
    "conductivity_us_cm": "conductivity_us_cm",
    "bod": "bod_mg_l",
    "biochemical oxygen demand": "bod_mg_l",
    "bod_mg_l": "bod_mg_l",
    "temp": "temperature_c",
    "temperature": "temperature_c",
    "temperature_c": "temperature_c",
}

REGULATORY_GUIDELINE_CORPUS: List[Dict[str, str]] = [
    {
        "doc_id": "BIS-10500-PH",
        "title": "BIS IS 10500:2012 & CPCB Surface Water Criteria — pH Range",
        "source": "Bureau of Indian Standards IS 10500:2012, Table 1",
        "content": (
            "Freshwater pH must lie between 6.5 and 8.5 with no relaxation under BIS IS 10500:2012 and CPCB Class A/B/C "
            "surface water norms. Values below 6.5 indicate acidic corrosion/mine-drainage risk, while pH above 8.5 indicates "
            "alkaline industrial discharge or intense algal bloom photosynthesis. Physical sensor readings outside 0–14 are invalid."
        ),
    },
    {
        "doc_id": "CPCB-DO-BOD",
        "title": "CPCB Designated Best Use — Dissolved Oxygen (DO) & BOD Limits",
        "source": "Central Pollution Control Board (CPCB) Water Quality Criteria",
        "content": (
            "Surface freshwater requires Dissolved Oxygen (DO) >= 6.0 mg/L for Class A, >= 5.0 mg/L for Class B, and >= 4.0 mg/L "
            "for Class C/D aquatic life protection. Biochemical Oxygen Demand (5-day, 20C) should be <= 2.0 mg/L (Class A) or "
            "<= 3.0 mg/L (Class B). Hypoxic DO (< 4.0 mg/L) paired with elevated BOD (> 5.0 mg/L) signals organic/sewage loading."
        ),
    },
    {
        "doc_id": "BIS-10500-NITRATE",
        "title": "BIS IS 10500:2012 — Nitrate (NO3) Toxicity & Agricultural Runoff",
        "source": "Bureau of Indian Standards IS 10500:2012, Table 2",
        "content": (
            "Nitrate (as NO3) in freshwater has a strict acceptable maximum of 45 mg/L with NO relaxation in the absence of "
            "alternate source. Exceeding 45 mg/L poses methemoglobinemia (blue-baby syndrome) risk and indicates fertilizer runoff "
            "or wastewater intrusion. Unpreserved nitrate samples must be analyzed within 48 hours of collection (APHA 4500-NO3)."
        ),
    },
    {
        "doc_id": "BIS-10500-TDS-EC",
        "title": "TDS and Electrical Conductivity (EC) Cross-Parameter Ratio Rule",
        "source": "APHA Standard Methods 24th Ed. Section 1030-E & BIS IS 10500:2012",
        "content": (
            "Total Dissolved Solids (TDS) acceptable limit is 500 mg/L (permissible up to 2000 mg/L). Under APHA 1030-E ion-balance "
            "QA/QC checks, the ratio TDS (mg/L) / Electrical Conductivity (uS/cm) in natural freshwater must lie between 0.50 and 0.90 "
            "(typically ~0.65). A TDS/EC ratio outside [0.50, 0.90] flags instrument calibration drift, unit mismatch, or transcription error."
        ),
    },
    {
        "doc_id": "APHA-HOLDING-TIME",
        "title": "APHA 24th Edition Chain-of-Custody & Maximum Sample Holding Times",
        "source": "APHA Standard Methods 24th Ed., Table 1060:I",
        "content": (
            "Chain-of-custody validation requires matching sample_id, sampling station_id, and collection_time against laboratory intake. "
            "Analysis timestamp must strictly follow collection timestamp. Maximum holding times: BOD5 <= 48 hours at 4C (<= 24h if "
            "unpreserved/warm); unpreserved Nitrate <= 48 hours; Turbidity <= 48 hours. Exceeding holding time invalidates compliance clearance."
        ),
    },
    {
        "doc_id": "BIS-10500-TURBIDITY",
        "title": "BIS IS 10500:2012 — Turbidity & Suspended Sediment Criteria",
        "source": "Bureau of Indian Standards IS 10500:2012, Table 1 & APHA 2130-B",
        "content": (
            "Nephelometric Turbidity in drinking/raw freshwater is acceptable up to 1–5 NTU and permissible up to 10 NTU during high flow. "
            "Readings > 10 NTU interfere with disinfection and indicate sediment erosion, urban storm-drain inflow, or industrial effluent."
        ),
    },
]


def get_parameter_threshold_summary() -> Dict[str, Dict[str, Optional[float | str]]]:
    """Returns BIS IS 10500 / CPCB bounds and APHA holding limits for all monitored parameters."""
    return {
        key: {
            "display_name": spec.display_name,
            "unit": spec.unit,
            "acceptable_min": spec.acceptable_min,
            "acceptable_max": spec.acceptable_max,
            "permissible_max": spec.permissible_max,
            "max_holding_hours_preserved": spec.max_holding_hours_preserved,
            "max_holding_hours_unpreserved": spec.max_holding_hours_unpreserved,
            "standard_citation": spec.standard_citation,
        }
        for key, spec in FRESHWATER_PARAMETER_SPECS.items()
    }
