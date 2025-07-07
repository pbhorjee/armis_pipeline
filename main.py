#!/usr/bin/env python3
"""
Main entry point for the Armis Data Pipeline
"""

import os
import sys
import logging
import argparse
from typing import Dict, Any
import yaml
from dotenv import load_dotenv
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from src.pipeline import DataPipeline

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Create FastAPI app
app = FastAPI(
    title="Armis Data Pipeline",
    description="Host data processing and deduplication system",
    version="1.0.0"
)

# Global pipeline instance
pipeline = None


def load_config() -> Dict[str, Any]:
    """Load configuration from YAML file and environment variables"""
    config_path = "config.yaml"
    
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    # Replace environment variables
    config["api"]["qualys"]["token"] = os.getenv("QUALYS_TOKEN", config["api"]["qualys"]["token"])
    config["api"]["crowdstrike"]["token"] = os.getenv("CROWDSTRIKE_TOKEN", config["api"]["crowdstrike"]["token"])
    
    return config


@app.on_event("startup")
async def startup_event():
    """Initialize the pipeline on startup"""
    global pipeline
    try:
        config = load_config()
        pipeline = DataPipeline(config)
        logging.info("Pipeline initialized successfully")
    except Exception as e:
        logging.error(f"Failed to initialize pipeline: {e}")
        raise


@app.get("/")
async def root():
    """Root endpoint with basic information"""
    return {
        "message": "Armis Data Pipeline API",
        "version": "1.0.0",
        "endpoints": {
            "/run": "POST - Run the data pipeline",
            "/status": "GET - Get pipeline status",
            "/charts": "GET - List generated charts",
            "/dashboard": "GET - View dashboard"
        }
    }


@app.post("/run")
async def run_pipeline():
    """Run the complete data pipeline"""
    if not pipeline:
        raise HTTPException(status_code=500, detail="Pipeline not initialized")
    
    try:
        results = pipeline.run()
        return results
    except Exception as e:
        logging.error(f"Pipeline execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/status")
async def get_status():
    """Get pipeline status"""
    from datetime import datetime
    return {
        "status": "running" if pipeline else "not_initialized",
        "timestamp": str(datetime.now())
    }


@app.get("/charts")
async def list_charts():
    """List generated chart files"""
    charts_dir = "charts"
    if not os.path.exists(charts_dir):
        return {"charts": [], "message": "No charts directory found"}
    
    charts = []
    for file in os.listdir(charts_dir):
        if file.endswith('.html'):
            charts.append({
                "name": file,
                "path": f"/charts/{file}",
                "type": file.replace('.html', '')
            })
    
    return {"charts": charts}


@app.get("/dashboard", response_class=HTMLResponse)
async def view_dashboard():
    """View the main dashboard"""
    dashboard_path = "charts/dashboard.html"
    if not os.path.exists(dashboard_path):
        raise HTTPException(status_code=404, detail="Dashboard not found")
    
    with open(dashboard_path, 'r') as f:
        content = f.read()
    
    return HTMLResponse(content=content)


# Mount static files for charts
if os.path.exists("charts"):
    app.mount("/charts", StaticFiles(directory="charts"), name="charts")


def run_cli():
    """Run the pipeline from command line"""
    parser = argparse.ArgumentParser(description="Armis Data Pipeline")
    parser.add_argument("--config", default="config.yaml", help="Configuration file path")
    parser.add_argument("--run", action="store_true", help="Run the pipeline")
    parser.add_argument("--server", action="store_true", help="Start the web server")
    parser.add_argument("--host", default="0.0.0.0", help="Server host")
    parser.add_argument("--port", type=int, default=8000, help="Server port")
    
    args = parser.parse_args()
    
    if args.run:
        # Run pipeline in CLI mode
        try:
            config = load_config()
            pipeline = DataPipeline(config)
            results = pipeline.run()
            
            print("Pipeline Results:")
            print(f"Status: {results['pipeline_status']}")
            if results['pipeline_status'] == 'completed':
                print(f"Raw Qualys hosts: {results['raw_data']['qualys_hosts']}")
                print(f"Raw CrowdStrike hosts: {results['raw_data']['crowdstrike_hosts']}")
                print(f"Normalized hosts: {results['normalized_hosts']}")
                print(f"Final unique hosts: {results['final_hosts']}")
                print(f"Deduplication rate: {results['deduplication_stats']['duplication_rate']}%")
                print(f"Charts generated: {list(results['charts_generated'].keys())}")
            else:
                print(f"Error: {results.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"Pipeline execution failed: {e}")
            sys.exit(1)
    
    elif args.server:
        # Start web server
        uvicorn.run(app, host=args.host, port=args.port)
    
    else:
        parser.print_help()


if __name__ == "__main__":
    run_cli() 