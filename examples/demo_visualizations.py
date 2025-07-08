#!/usr/bin/env python3
"""
Demo script to showcase both real-time and time-series visualizations.
Run this after you have data in MongoDB (e.g. via generate_synthetic_data_simple.py).
"""

import yaml
import logging
import os
import sys
from pathlib import Path

# Ensure src is on path when executing from examples directory
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.pipeline.main_pipeline import DataPipeline

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

CONFIG_PATH = Path(__file__).resolve().parent.parent / 'config.yaml'

def main() -> None:
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"Config file not found: {CONFIG_PATH}")

    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    pipeline = DataPipeline(config)

    try:
        print("🚀 Running pipeline to generate real-time charts …")
        results = pipeline.run()
        if results["pipeline_status"] != "completed":
            print("❌ Pipeline failed, aborting demo")
            return

        rt = results['charts_generated']['realtime']
        ts = results['charts_generated']['timeseries']
        print(f"✅ Real-time charts: {len(rt)} ‑ saved to charts/ directory")
        if ts:
            print(f"✅ Time-series charts: {len(ts)} ‑ saved to charts/ directory")
        else:
            print("⚠️  No time-series charts generated (insufficient historical data)")

        # Generate additional time-series charts for last 7 days
        print("\n📈 Generating additional time-series visualisations (7-day) …")
        extra_ts = pipeline.generate_timeseries_visualizations(days_back=7)
        if extra_ts:
            print(f"✅ Additional charts: {len(extra_ts)}")
        else:
            print("⚠️  Still no historical data available")

        print("\n🎉 Demo complete! Open the HTML files in the charts/ folder to view.")

    finally:
        pipeline.close()


if __name__ == '__main__':
    main() 