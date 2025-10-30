#!/usr/bin/env python3
"""
Main entry point for the Armis Data Pipeline
"""

from datetime import datetime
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
    config["api"]["tenable"]["token"] = os.getenv("TENABLE_TOKEN", config["api"]["tenable"]["token"])
    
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
            "/dashboard": "GET - View dashboard",
            "/mongodb/stats": "GET - Get MongoDB statistics",
            "/mongodb/hosts": "GET - Get deduplicated hosts from MongoDB",
            "/api/pagination/stats": "GET - Get API pagination statistics",
            "/api/pagination/reset": "POST - Reset pagination state for an API"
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


@app.get("/mongodb/stats")
async def get_mongodb_stats():
    """Get MongoDB pipeline statistics"""
    if not pipeline:
        raise HTTPException(status_code=500, detail="Pipeline not initialized")
    
    try:
        stats = pipeline.get_pipeline_stats()
        return stats
    except Exception as e:
        logging.error(f"Failed to get MongoDB stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/mongodb/hosts")
async def get_mongodb_hosts(limit: int = 100):
    """Get deduplicated hosts from MongoDB"""
    if not pipeline:
        raise HTTPException(status_code=500, detail="Pipeline not initialized")
    
    try:
        hosts = pipeline.get_stored_hosts(limit=limit)
        # Convert to dict for JSON serialization
        host_data = []
        for host in hosts:
            host_dict = host.dict()
            host_dict['first_seen'] = host.first_seen.isoformat()
            host_dict['last_seen'] = host.last_seen.isoformat()
            host_data.append(host_dict)
        
        return {
            "hosts": host_data,
            "total": len(host_data),
            "limit": limit
        }
    except Exception as e:
        logging.error(f"Failed to get hosts from MongoDB: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/pagination/stats")
async def get_api_pagination_stats():
    """Get API pagination statistics"""
    if not pipeline:
        raise HTTPException(status_code=500, detail="Pipeline not initialized")
    
    try:
        # Get pagination stats from all clients
        qualys_stats = pipeline.qualys_client.get_pagination_stats()
        crowdstrike_stats = pipeline.crowdstrike_client.get_pagination_stats()
        tenable_stats = pipeline.tenable_client.get_pagination_stats()
        
        return {
            "qualys": qualys_stats,
            "crowdstrike": crowdstrike_stats,
            "tenable": tenable_stats,
            "timestamp": str(datetime.now())
        }
    except Exception as e:
        logging.error(f"Failed to get pagination stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/pagination/reset")
async def reset_api_pagination(api_name: str):
    """Reset pagination state for a specific API"""
    if not pipeline:
        raise HTTPException(status_code=500, detail="Pipeline not initialized")
    
    try:
        if api_name.lower() == "qualys":
            pipeline.qualys_client.reset_pagination_state()
        elif api_name.lower() == "crowdstrike":
            pipeline.crowdstrike_client.reset_pagination_state()
        elif api_name.lower() == "tenable":
            pipeline.tenable_client.reset_pagination_state()
        else:
            raise HTTPException(status_code=400, detail=f"Unknown API: {api_name}. Valid options: qualys, crowdstrike, tenable")
        
        return {
            "message": f"Reset pagination state for {api_name}",
            "timestamp": str(datetime.now())
        }
    except Exception as e:
        logging.error(f"Failed to reset pagination for {api_name}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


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
                print(f"Raw Tenable hosts: {results['raw_data']['tenable_hosts']}")
                print(f"Normalized hosts: {results['normalized_hosts']}")
                print(f"Final unique hosts: {results['final_hosts']}")
                print(f"Deduplication rate: {results['deduplication_stats']['duplication_rate']}%")
                print(f"Charts generated: {list(results['charts_generated'].keys())}")
                
                # Show MongoDB storage info
                if 'mongodb_storage' in results:
                    print(f"\nMongoDB Storage:")
                    print(f"  Raw Qualys stored: {results['mongodb_storage']['raw_qualys_stored']}")
                    print(f"  Raw CrowdStrike stored: {results['mongodb_storage']['raw_crowdstrike_stored']}")
                    print(f"  Raw Tenable stored: {results['mongodb_storage']['raw_tenable_stored']}")
                    print(f"  Normalized stored: {results['mongodb_storage']['normalized_stored']}")
                    print(f"  Deduplicated stored: {results['mongodb_storage']['deduplicated_stored']}")
            else:
                print(f"Error: {results.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"Pipeline execution failed: {e}")
            sys.exit(1)
        finally:
            if pipeline:
                pipeline.close()
    
    elif args.server:
        # Start web server
        uvicorn.run(app, host=args.host, port=args.port)
    
    else:
        parser.print_help()


if __name__ == "__main__":
    run_cli() 