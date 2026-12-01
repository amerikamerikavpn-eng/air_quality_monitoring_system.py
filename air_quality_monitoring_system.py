#!/usr/bin/env python3
"""
===============================================================================
GLOBAL & URBAN AIR QUALITY MONITORING AND ENVIRONMENTAL ANALYSIS SYSTEM (AQMAS)
===============================================================================
Version: 2.4.0
License: MIT Open Source License
Description:
    A comprehensive, dependency-free Python framework for calculating multi-pollutant
    Air Quality Index (AQI) values based on US Environmental Protection Agency (EPA)
    standards. Supports PM2.5, PM10, Ozone (O3), Nitrogen Dioxide (NO2), Sulfur
    Dioxide (SO2), and Carbon Monoxide (CO). Includes historical data logging,
    statistical trend analysis, multi-city benchmarking, health risk assessment,
    and CSV/JSON report generation.
===============================================================================
"""

import os
import sys
import json
import csv
import math
import datetime
from typing import Dict, List, Tuple, Optional, Any


# =============================================================================
# 1. EPA BREAKPOINT STANDARDS & CONFIGURATION CONSTANTS
# =============================================================================

EPA_BREAKPOINTS: Dict[str, List[Tuple[float, float, int, int]]] = {
    # Fine Particulate Matter (ug/m3, 24-hour average)
    "PM2.5": [
        (0.0, 12.0, 0, 50),
        (12.1, 35.4, 51, 100),
        (35.5, 55.4, 101, 150),
        (55.5, 150.4, 151, 200),
        (150.5, 250.4, 201, 300),
        (250.5, 350.4, 301, 400),
        (350.5, 500.4, 401, 500),
    ],
    # Coarse Particulate Matter (ug/m3, 24-hour average)
    "PM10": [
        (0.0, 54.0, 0, 50),
        (55.0, 154.0, 51, 100),
        (155.0, 254.0, 101, 150),
        (255.0, 354.0, 151, 200),
        (355.0, 424.0, 201, 300),
        (425.0, 504.0, 301, 400),
        (505.0, 604.0, 401, 500),
    ],
    # Ground-Level Ozone (ppb, 8-hour average)
    "O3": [
        (0.0, 54.0, 0, 50),
        (55.0, 70.0, 51, 100),
        (71.0, 85.0, 101, 150),
        (86.0, 105.0, 151, 200),
        (106.0, 200.0, 201, 300),
    ],
    # Nitrogen Dioxide (ppb, 1-hour average)
    "NO2": [
        (0.0, 53.0, 0, 50),
        (54.0, 100.0, 51, 100),
        (101.0, 360.0, 101, 150),
        (361.0, 649.0, 151, 200),
        (650.0, 1249.0, 201, 300),
        (1250.0, 1649.0, 301, 400),
        (1650.0, 2049.0, 401, 500),
    ],
    # Sulfur Dioxide (ppb, 1-hour average)
    "SO2": [
        (0.0, 35.0, 0, 50),
        (36.0, 75.0, 51, 100),
        (76.0, 185.0, 101, 150),
        (186.0, 304.0, 151, 200),
        (305.0, 604.0, 201, 300),
        (605.0, 804.0, 301, 400),
        (805.0, 1004.0, 401, 500),
    ],
    # Carbon Monoxide (ppm, 8-hour average)
    "CO": [
        (0.0, 4.4, 0, 50),
        (4.5, 9.4, 51, 100),
        (9.5, 12.4, 101, 150),
        (12.5, 15.4, 151, 200),
        (15.5, 30.4, 201, 300),
        (30.5, 40.4, 301, 400),
        (40.5, 50.4, 401, 500),
    ],
}

POLLUTANT_METADATA: Dict[str, Dict[str, str]] = {
    "PM2.5": {
        "name": "Fine Particulate Matter (<= 2.5 micrometers)",
        "unit": "ug/m3",
        "sources": "Vehicle exhaust, industrial combustion, wildfires, power plants",
        "environmental_impact": "Reduces visibility (haze), alters soil nutrient balance, acidifies water bodies",
    },
    "PM10": {
        "name": "Inhalable Coarse Particles (<= 10 micrometers)",
        "unit": "ug/m3",
        "sources": "Construction dust, unpaved roads, windblown soil, mining operations",
        "environmental_impact": "Settles on plant leaves inhibiting photosynthesis, degrades urban infrastructure",
    },
    "O3": {
        "name": "Tropospheric (Ground-Level) Ozone",
        "unit": "ppb",
        "sources": "Photochemical reaction between NOx and VOCs under sunlight",
        "environmental_impact": "Damages agricultural crops, reduces forest growth, increases plant vulnerability",
    },
    "NO2": {
        "name": "Nitrogen Dioxide",
        "unit": "ppb",
        "sources": "Fossil fuel combustion, motor vehicles, industrial boilers",
        "environmental_impact": "Contributes to acid rain, nutrient pollution (eutrophication) in coastal waters",
    },
    "SO2": {
        "name": "Sulfur Dioxide",
        "unit": "ppb",
        "sources": "Coal/oil burning at power plants, metal smelting, marine shipping",
        "environmental_impact": "Primary precursor to acid rain, harms sensitive ecosystems and aquatic life",
    },
    "CO": {
        "name": "Carbon Monoxide",
        "unit": "ppm",
        "sources": "Incomplete combustion of carbon-containing fuels, heavy traffic",
        "environmental_impact": "Indirectly contributes to greenhouse gas formation and ground-level ozone",
    },
}

AQI_CATEGORIES: List[Dict[str, Any]] = [
    {
        "min": 0,
        "max": 50,
        "level": "Good",
        "code": "GREEN",
        "general_advice": "Air quality is satisfactory, and air pollution poses little or no risk.",
        "sensitive_advice": "No restrictions. Ideal conditions for outdoor physical activities.",
        "policy_action": "Maintain standard environmental monitoring protocols.",
    },
    {
        "min": 51,
        "max": 100,
        "level": "Moderate",
        "code": "YELLOW",
        "general_advice": "Air quality is acceptable. However, there may be a risk for some people.",
        "sensitive_advice": "Unusually sensitive individuals should consider reducing prolonged outdoor exertion.",
        "policy_action": "Monitor industrial emissions and urban traffic density.",
    },
    {
        "min": 101,
        "max": 150,
        "level": "Unhealthy for Sensitive Groups",
        "code": "ORANGE",
        "general_advice": "Members of sensitive groups may experience health effects. General public less likely affected.",
        "sensitive_advice": "Children, elderly, and people with respiratory/heart disease should limit outdoor exertion.",
        "policy_action": "Issue public health advisory for vulnerable demographics; encourage public transit.",
    },
    {
        "min": 151,
        "max": 200,
        "level": "Unhealthy",
        "code": "RED",
        "general_advice": "Some members of the general public may experience health effects; sensitive groups more serious.",
        "sensitive_advice": "Avoid all prolonged or heavy outdoor exertion. Keep windows closed and use air purifiers.",
        "policy_action": "Restrict heavy-duty diesel vehicles and enforce temporary industrial output caps.",
    },
    {
        "min": 201,
        "max": 300,
        "level": "Very Unhealthy",
        "code": "PURPLE",
        "general_advice": "Health alert: The risk of health effects is increased for everyone.",
        "sensitive_advice": "Remain indoors with HEPA filtration. Wear N95/FFP2 respirators if travel is mandatory.",
        "policy_action": "Declare urban air quality alert; suspend outdoor school and municipal events.",
    },
    {
        "min": 301,
        "max": 500,
        "level": "Hazardous",
        "code": "MAROON",
        "general_advice": "Health warning of emergency conditions: everyone is more likely to be affected.",
        "sensitive_advice": "Strict indoor sheltering required. Seek medical attention if experiencing dyspnea or chest pain.",
        "policy_action": "Activate environmental emergency response; halt non-essential industrial and construction work.",
    },
]

SAMPLE_CITY_BENCHMARKS: Dict[str, Dict[str, float]] = {
    "Baku (Industrial Zone)": {"PM2.5": 28.4, "PM10": 62.0, "O3": 44.0, "NO2": 39.5, "SO2": 18.2, "CO": 1.4},
    "Baku (Seaside Boulevard)": {"PM2.5": 14.2, "PM10": 31.5, "O3": 38.0, "NO2": 21.0, "SO2": 8.5, "CO": 0.7},
    "Sumqayit (Chemical District)": {"PM2.5": 36.8, "PM10": 78.4, "O3": 49.0, "NO2": 52.0, "SO2": 31.0, "CO": 1.9},
    "Ganja (City Center)": {"PM2.5": 19.5, "PM10": 45.0, "O3": 41.0, "NO2": 27.3, "SO2": 11.4, "CO": 0.9},
    "Oguz (Forest & Mountain Basin)": {"PM2.5": 5.8, "PM10": 14.2, "O3": 29.0, "NO2": 6.5, "SO2": 2.1, "CO": 0.2},
    "Zurich (Reference Clean City)": {"PM2.5": 7.9, "PM10": 16.0, "O3": 34.0, "NO2": 14.8, "SO2": 3.0, "CO": 0.3},
    "New Delhi (High Pollution Reference)": {"PM2.5": 168.0, "PM10": 295.0, "O3": 76.0, "NO2": 88.0, "SO2": 42.0, "CO": 4.8},
}


# =============================================================================
# 2. CORE SCIENTIFIC CALCULATION ENGINE
# =============================================================================

class AQICalculatorEngine:
    """Handles mathematical interpolation and validation for pollutant concentrations."""

    @staticmethod
    def truncate_concentration(pollutant: str, concentration: float) -> float:
        """Applies EPA truncation rules prior to linear interpolation."""
        if pollutant == "PM2.5" or pollutant == "CO":
            return math.floor(concentration * 10) / 10.0
        return math.floor(concentration)

    @classmethod
    def calculate_sub_index(cls, pollutant: str, concentration: float) -> Optional[int]:
        """
        Calculates the individual Air Quality Sub-Index using the US EPA linear
        interpolation formula:
            I_p = ((I_Hi - I_Lo) / (BP_Hi - BP_Lo)) * (C_p - BP_Lo) + I_Lo
        """
        if pollutant not in EPA_BREAKPOINTS:
            raise ValueError(f"Unsupported pollutant identifier: {pollutant}")

        if concentration < 0:
            raise ValueError(f"Concentration for {pollutant} cannot be negative.")

        truncated_c = cls.truncate_concentration(pollutant, concentration)
        breakpoints = EPA_BREAKPOINTS[pollutant]

        for bp_lo, bp_hi, i_lo, i_hi in breakpoints:
            if bp_lo <= truncated_c <= bp_hi:
                sub_index = ((i_hi - i_lo) / (bp_hi - bp_lo)) * (truncated_c - bp_lo) + i_lo
                return round(sub_index)

        # If concentration exceeds maximum EPA breakpoint scale
        max_bp_hi = breakpoints[-1][1]
        if truncated_c > max_bp_hi:
            return 500
        return 0

    @classmethod
    def evaluate_sample(cls, location: str, readings: Dict[str, float]) -> Dict[str, Any]:
        """
        Evaluates a complete multi-pollutant environmental sample, identifies the
        dominant pollutant, and attaches health and policy recommendations.
        """
        sub_indices: Dict[str, int] = {}
        valid_readings: Dict[str, float] = {}

        for pollutant, value in readings.items():
            if value is not None and pollutant in EPA_BREAKPOINTS:
                sub_aqi = cls.calculate_sub_index(pollutant, value)
                if sub_aqi is not None:
                    sub_indices[pollutant] = sub_aqi
                    valid_readings[pollutant] = value

        if not sub_indices:
            raise ValueError("At least one valid pollutant concentration must be provided.")

        overall_aqi = max(sub_indices.values())
        dominant_pollutant = max(sub_indices, key=lambda k: sub_indices[k])
        category_info = cls.classify_aqi(overall_aqi)

        return {
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "location": location.strip() or "Unnamed Monitoring Station",
            "concentrations": valid_readings,
            "sub_indices": sub_indices,
            "overall_aqi": overall_aqi,
            "dominant_pollutant": dominant_pollutant,
            "category": category_info["level"],
            "alert_code": category_info["code"],
            "general_advice": category_info["general_advice"],
            "sensitive_advice": category_info["sensitive_advice"],
            "policy_action": category_info["policy_action"],
        }

    @staticmethod
    def classify_aqi(aqi: int) -> Dict[str, Any]:
        """Maps an integer AQI score to its official EPA health risk category."""
        for category in AQI_CATEGORIES:
            if category["min"] <= aqi <= category["max"]:
                return category
        return AQI_CATEGORIES[-1]


# =============================================================================
# 3. DATA PERSISTENCE & EXPORT MANAGER
# =============================================================================

class MonitoringDataStore:
    """Manages local JSON storage, statistical summaries, and CSV exporting."""

    def __init__(self, storage_file: str = "aqmas_history.json"):
        self.storage_file = storage_file
        self.records: List[Dict[str, Any]] = self._load_records()

    def _load_records(self) -> List[Dict[str, Any]]:
        if not os.path.exists(self.storage_file):
            return []
        try:
            with open(self.storage_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def save_record(self, evaluation: Dict[str, Any]) -> None:
        self.records.append(evaluation)
        try:
            with open(self.storage_file, "w", encoding="utf-8") as f:
                json.dump(self.records, f, indent=4)
        except OSError as exc:
            print(f"[WARNING] Unable to write to local JSON storage: {exc}")

    def compute_statistics(self) -> Optional[Dict[str, Any]]:
        if not self.records:
            return None

        aqi_values = [r["overall_aqi"] for r in self.records]
        dominant_counts: Dict[str, int] = {}
        category_counts: Dict[str, int] = {}

        for rec in self.records:
            dom = rec["dominant_pollutant"]
            cat = rec["category"]
            dominant_counts[dom] = dominant_counts.get(dom, 0) + 1
            category_counts[cat] = category_counts.get(cat, 0) + 1

        most_frequent_pollutant = max(dominant_counts, key=lambda k: dominant_counts[k])

        return {
            "total_samples": len(self.records),
            "mean_aqi": round(sum(aqi_values) / len(aqi_values), 2),
            "min_aqi": min(aqi_values),
            "max_aqi": max(aqi_values),
            "most_frequent_dominant_pollutant": most_frequent_pollutant,
            "dominant_distribution": dominant_counts,
            "category_distribution": category_counts,
        }

    def export_to_csv(self, output_filename: str = "air_quality_report.csv") -> bool:
        if not self.records:
            return False

        fieldnames = [
            "timestamp",
            "location",
            "overall_aqi",
            "category",
            "dominant_pollutant",
            "PM2.5_ug_m3",
            "PM10_ug_m3",
            "O3_ppb",
            "NO2_ppb",
            "SO2_ppb",
            "CO_ppm",
        ]

        try:
            with open(output_filename, "w", newline="", encoding="utf-8") as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                for rec in self.records:
                    conc = rec.get("concentrations", {})
                    writer.writerow({
                        "timestamp": rec["timestamp"],
                        "location": rec["location"],
                        "overall_aqi": rec["overall_aqi"],
                        "category": rec["category"],
                        "dominant_pollutant": rec["dominant_pollutant"],
                        "PM2.5_ug_m3": conc.get("PM2.5", ""),
                        "PM10_ug_m3": conc.get("PM10", ""),
                        "O3_ppb": conc.get("O3", ""),
                        "NO2_ppb": conc.get("NO2", ""),
                        "SO2_ppb": conc.get("SO2", ""),
                        "CO_ppm": conc.get("CO", ""),
                    })
            return True
        except OSError as exc:
            print(f"[ERROR] Failed to export CSV report: {exc}")
            return False

    def clear_history(self) -> None:
        self.records = []
        if os.path.exists(self.storage_file):
            try:
                os.remove(self.storage_file)
            except OSError:
                pass


# =============================================================================
# 4. INTERACTIVE COMMAND-LINE INTERFACE (CLI) CONTROLLER
# =============================================================================

class AQMASApplication:
    """Main interactive controller for user workflows and reporting."""

    def __init__(self):
        self.engine = AQICalculatorEngine()
        self.store = MonitoringDataStore()

    @staticmethod
    def print_banner() -> None:
        print("\n" + "=" * 78)
        print("  AIR QUALITY MONITORING & ENVIRONMENTAL ANALYSIS SYSTEM (AQMAS v2.4)")
        print("  Multi-Pollutant US EPA Standard Engine | Open-Source Ecological Tool")
        print("=" * 78)

    @staticmethod
    def render_ascii_bar(value: int, max_value: int = 500, width: int = 30) -> str:
        clamped = max(0, min(value, max_value))
        filled = int((clamped / max_value) * width)
        return "[" + ("#" * filled) + ("-" * (width - filled)) + "]"

    def display_evaluation_report(self, result: Dict[str, Any]) -> None:
        print("\n" + "-" * 78)
        print(f"ENVIRONMENTAL ASSESSMENT REPORT | Station: {result['location']}")
        print(f"Timestamp: {result['timestamp']}")
        print("-" * 78)
        print(f"OVERALL AQI SCORE   : {result['overall_aqi']} / 500  {self.render_ascii_bar(result['overall_aqi'])}")
        print(f"AIR QUALITY STATUS  : {result['category'].upper()} (Alert Code: {result['alert_code']})")
        print(f"DOMINANT POLLUTANT  : {result['dominant_pollutant']} ({POLLUTANT_METADATA[result['dominant_pollutant']]['name']})")
        print("-" * 78)
        print("POLLUTANT BREAKDOWN:")
        print(f"{'Pollutant':<10} | {'Measured':<14} | {'Sub-AQI':<10} | {'Primary Emission Sources'}")
        print("-" * 78)

        for pol, sub_aqi in result["sub_indices"].items():
            conc = result["concentrations"][pol]
            unit = POLLUTANT_METADATA[pol]["unit"]
            sources = POLLUTANT_METADATA[pol]["sources"][:36] + "..."
            measured_str = f"{conc} {unit}"
            print(f"{pol:<10} | {measured_str:<14} | {sub_aqi:<10} | {sources}")

        dom = result["dominant_pollutant"]
        print("-" * 78)
        print(f"ECOLOGICAL IMPACT   : {POLLUTANT_METADATA[dom]['environmental_impact']}")
        print(f"GENERAL PUBLIC      : {result['general_advice']}")
        print(f"SENSITIVE GROUPS    : {result['sensitive_advice']}")
        print(f"REGULATORY ACTION   : {result['policy_action']}")
        print("-" * 78)

    def run_custom_measurement(self) -> None:
        print("\n--- NEW MULTI-POLLUTANT MEASUREMENT ---")
        location = input("Enter monitoring location or city name: ").strip()
        print("Enter measured concentrations (press ENTER to skip any unavailable sensor):")

        readings: Dict[str, float] = {}
        for pol, meta in POLLUTANT_METADATA.items():
            while True:
                raw_val = input(f"  > {pol} ({meta['unit']}) - {meta['name']}: ").strip()
                if raw_val == "":
                    break
                try:
                    val = float(raw_val)
                    if val < 0:
                        print("    [Invalid] Concentration cannot be negative. Try again.")
                        continue
                    readings[pol] = val
                    break
                except ValueError:
                    print("    [Invalid] Please enter a valid numeric value.")

        if not readings:
            print("\n[ABORTED] No sensor readings were entered.")
            return

        evaluation = self.engine.evaluate_sample(location, readings)
        self.store.save_record(evaluation)
        self.display_evaluation_report(evaluation)
        print("[SAVED] Measurement recorded to local monitoring history.")

    def run_city_benchmark(self) -> None:
        print("\n--- REGIONAL & GLOBAL CITY AIR QUALITY BENCHMARK ---")
        cities = list(SAMPLE_CITY_BENCHMARKS.keys())
        for idx, city in enumerate(cities, start=1):
            print(f"  {idx}. {city}")
        print(f"  {len(cities) + 1}. Compare All Benchmark Cities Side-by-Side")

        choice = input("\nSelect an option number: ").strip()
        if not choice.isdigit():
            print("[ERROR] Invalid selection.")
            return

        idx = int(choice)
        if 1 <= idx <= len(cities):
            selected_city = cities[idx - 1]
            evaluation = self.engine.evaluate_sample(selected_city, SAMPLE_CITY_BENCHMARKS[selected_city])
            self.display_evaluation_report(evaluation)
        elif idx == len(cities) + 1:
            print("\n" + "=" * 78)
            print(f"{'Location':<34} | {'AQI':<6} | {'Dominant':<9} | {'Classification'}")
            print("=" * 78)
            for city_name, data in SAMPLE_CITY_BENCHMARKS.items():
                res = self.engine.evaluate_sample(city_name, data)
                print(f"{city_name:<34} | {res['overall_aqi']:<6} | {res['dominant_pollutant']:<9} | {res['category']}")
            print("=" * 78)
        else:
            print("[ERROR] Selection out of range.")

    def show_statistics(self) -> None:
        stats = self.store.compute_statistics()
        if not stats:
            print("\n[INFO] No historical measurements recorded yet. Run a measurement first.")
            return

        print("\n" + "=" * 78)
        print("HISTORICAL MONITORING STATISTICAL SUMMARY")
        print("=" * 78)
        print(f"Total Recorded Samples         : {stats['total_samples']}")
        print(f"Mean Overall AQI               : {stats['mean_aqi']}")
        print(f"Minimum Recorded AQI           : {stats['min_aqi']}")
        print(f"Maximum Recorded AQI           : {stats['max_aqi']}")
        print(f"Primary Dominant Pollutant     : {stats['most_frequent_dominant_pollutant']}")
        print("\nAir Quality Category Breakdown:")
        for cat, count in stats["category_distribution"].items():
            pct = (count / stats["total_samples"]) * 100
            print(f"  - {cat:<32}: {count} samples ({pct:.1f}%)")
        print("=" * 78)

    def show_pollutant_encyclopedia(self) -> None:
        print("\n" + "=" * 78)
        print("ATMOSPHERIC POLLUTANTS REFERENCE GUIDE")
        print("=" * 78)
        for pol, meta in POLLUTANT_METADATA.items():
            print(f"[{pol}] {meta['name']} (Unit: {meta['unit']})")
            print(f"  * Primary Sources     : {meta['sources']}")
            print(f"  * Ecological Impact   : {meta['environmental_impact']}\n")
        print("=" * 78)

    def main_loop(self) -> None:
        self.print_banner()
        while True:
            print("\nMAIN MENU:")
            print("  1. Analyze New Air Quality Sample (Multi-Pollutant Input)")
            print("  2. Regional & Global City Benchmark Comparison")
            print("  3. View Historical Monitoring Statistics")
            print("  4. Export Monitoring History to CSV (Excel Compatible)")
            print("  5. Atmospheric Pollutants Scientific Reference Guide")
            print("  6. Clear Stored Monitoring History")
            print("  0. Exit Application")

            option = input("\nSelect an option [0-6]: ").strip()

            if option == "1":
                self.run_custom_measurement()
            elif option == "2":
                self.run_city_benchmark()
            elif option == "3":
                self.show_statistics()
            elif option == "4":
                if self.store.export_to_csv():
                    print("\n[SUCCESS] Exported all records to 'air_quality_report.csv'.")
                else:
                    print("\n[INFO] No records available to export.")
            elif option == "5":
                self.show_pollutant_encyclopedia()
            elif option == "6":
                confirm = input("Are you sure you want to delete all saved records? (y/n): ").strip().lower()
                if confirm == "y":
                    self.store.clear_history()
                    print("[DONE] Monitoring history cleared.")
            elif option == "0":
                print("\nExiting AQMAS. Thank you for contributing to environmental monitoring!")
                sys.exit(0)
            else:
                print("[ERROR] Invalid menu option. Please enter a number between 0 and 6.")


if __name__ == "__main__":
    app = AQMASApplication()
    app.main_loop()
