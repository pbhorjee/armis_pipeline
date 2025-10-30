# Armis Data Pipeline

A comprehensive data pipeline for processing and deduplicating host data from multiple security vendors (Qualys, CrowdStrike, and Tenable).

## Features

- **Data Fetching**: API clients for Qualys, CrowdStrike, and Tenable with retry logic, rate limiting, and parameter validation
  - **Qualys & CrowdStrike**: Skip/limit pagination with constraint validation
  - **Tenable**: Cursor-based pagination for efficient data retrieval
- **Data Normalization**: Convert vendor-specific formats to unified schema
- **Deduplication**: Intelligent host matching and merging using multiple criteria
- **Visualization**: Interactive charts and dashboards using Plotly
  - **Real-Time Dashboard**: Current snapshot analysis with OS distribution, host age, vendor distribution, and cloud providers
  - **Time-Series Dashboard**: Historical trend analysis showing host count trends, OS distribution changes, vendor trends, and deduplication performance over time
- **Docker Support**: Containerized deployment ready for AWS ECS
- **REST API**: FastAPI web interface for pipeline management
- **Error Handling**: Comprehensive error handling for API constraints and validation errors

## Quick Start

### Prerequisites

- Python 3.10+
- MongoDB (for data storage)
- Docker and Docker Compose (for containerized deployment)

### Local Development

1. **Clone and setup**:
```bash
git clone <repository-url>
cd armis
python3.10 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Start MongoDB** (choose one option):
```bash
# Option 1: Using Docker
docker run -d -p 27017:27017 --name mongodb mongo:latest

# Option 2: Using Homebrew (macOS)
brew tap mongodb/brew
brew install mongodb-community
brew services start mongodb/brew/mongodb-community

# Option 3: Using MongoDB Atlas (cloud)
# Update config.yaml with your connection string
```

3. **Configure API tokens**:
```bash
export QUALYS_TOKEN="your_qualys_token"
export CROWDSTRIKE_TOKEN="your_crowdstrike_token"
export TENABLE_TOKEN="your_tenable_token"
```

4. **Set up MongoDB database**:
```bash
# Option 1: Simple setup (recommended for first time)
python setup_mongodb_simple.py

# Option 2: Full setup with advanced features
python setup_mongodb.py

# Option 3: Validate existing setup
python setup_mongodb.py --validate-only
```

5. **Test MongoDB connection**:
```bash
python tests/test_mongodb.py
```

6. **Run the pipeline**:
```bash
# Test with sample data
python tests/test_pipeline.py

# Command line mode
python main.py --run

# Web server mode
python main.py --server
```

7. **Generate synthetic historical data** (optional):
```bash
# Generate 6 months of synthetic data for time-series visualizations
python generate_synthetic_data_simple.py

# Interactive version with custom parameters
python generate_synthetic_data.py
```

8. **Demo visualizations**:
```bash
# Run the visualization demo to see both real-time and time-series dashboards
python examples/demo_visualizations.py
```

### Visualization Features

The pipeline generates two types of dashboards:

#### Real-Time Dashboard (`charts/dashboard_realtime.html`)
- **OS Distribution**: Pie chart showing current operating system distribution
- **Host Age Analysis**: Bar chart showing new vs old hosts (≤30 days vs >30 days)
- **Vendor Distribution**: Bar chart showing host distribution by vendor (Qualys, CrowdStrike, merged)
- **Cloud Provider Distribution**: Pie chart showing cloud vs on-premise hosts

#### Time-Series Dashboard (`charts/dashboard_timeseries.html`)
- **Host Count Trends**: Line chart showing total host count over time
- **OS Distribution Trends**: Stacked area chart showing OS distribution changes
- **Vendor Distribution Trends**: Line chart showing vendor-specific host counts
- **Deduplication Performance**: Dual-axis chart showing deduplication rate and total hosts

#### Individual Charts
- `os_distribution_realtime.html` - Current OS distribution
- `host_age_analysis_realtime.html` - Current host age analysis
- `vendor_distribution_realtime.html` - Current vendor distribution
- `cloud_provider_distribution_realtime.html` - Current cloud provider distribution
- `host_count_trend.html` - Host count trends over time
- `os_distribution_trend.html` - OS distribution trends over time
- `vendor_distribution_trend.html` - Vendor distribution trends over time
- `deduplication_trend.html` - Deduplication performance over time

### Synthetic Data Generation

For testing time-series visualizations, you can generate realistic synthetic data:

#### Quick Generation
```bash
python generate_synthetic_data_simple.py
```
- Generates 6 months of historical data
- Includes realistic growth patterns (2-2.5% monthly growth)
- Creates vendor-specific OS and cloud provider distributions
- Simulates deduplication with realistic rates

#### Interactive Generation
```bash
python generate_synthetic_data.py
```
- Interactive prompts for number of months
- Option to clean existing data
- More detailed logging and progress tracking

#### Generated Data Characteristics
- **Qualys**: ~1500 hosts/month, Windows-heavy, AWS-focused
- **CrowdStrike**: ~1200 hosts/month, mixed OS, Azure-focused
- **Growth**: 2-2.5% monthly growth with realistic variations
- **Deduplication**: 15-25% deduplication rates
- **Time Range**: Configurable (default: 6 months)

#### Data Patterns
- **OS Distribution**: Windows 10/11 dominance with Linux servers
- **Cloud Providers**: AWS/Azure focus with on-premise presence
- **Geographic Distribution**: US and EU regions
- **Department Distribution**: IT, Engineering, Sales, Marketing, Finance
- **Criticality Levels**: Mix of low, medium, high, critical hosts

### API Constraints and Error Handling

The pipeline includes comprehensive error handling for API constraints and validation errors:

#### Parameter Constraints
- **Limit**: Must be 1 or 2 (not 0 or 3+)
- **Skip**: Must be between 0 and 7
- **Skip + Limit**: Must not exceed 7 (total available records)

#### Error Types
- **APIParameterError**: Raised when parameters don't meet constraints before making requests
- **APIValidationError**: Raised when the API returns validation errors (400/500 responses)

#### Testing API Constraints
```bash
# Test the new API constraints and error handling
python test_api_constraints.py
```

### Docker Deployment

1. **Build and run with Docker Compose**:
```bash
cd docker
docker-compose up --build
```

2. **Access the web interface**:
- API Documentation: http://localhost:8000/docs
- Dashboard: http://localhost:8000/dashboard
- Pipeline Status: http://localhost:8000/status

## API Endpoints

- `GET /` - API information and available endpoints
- `POST /run` - Execute the complete data pipeline
- `GET /status` - Get pipeline status
- `GET /charts` - List generated chart files
- `GET /dashboard` - View interactive dashboard
- `GET /mongodb/stats` - Get MongoDB statistics
- `GET /mongodb/hosts` - Get deduplicated hosts from MongoDB
- `GET /api/pagination/stats` - Get API pagination statistics
- `POST /api/pagination/reset` - Reset pagination state for an API

## Project Structure

```
armis/
├── src/
│   ├── api_clients/          # HTTP clients for Qualys & CrowdStrike
│   ├── data_models/          # Pydantic & TypedDict models
│   ├── normalization/        # Vendor-specific → unified conversion
│   ├── deduplication/        # Host-matching algorithms
│   ├── storage/              # MongoDB integration & pagination state
│   ├── visualization/        # Plotly chart builders & dashboards
│   └── pipeline/             # End-to-end orchestration logic
├── tests/                    # Pytest suites (pipeline, MongoDB, etc.)
├── examples/                 # Demo & helper scripts (visualisations, MongoDB)
├── sample_data/              # Mock API JSON responses for local runs
├── charts/                   # Auto-generated HTML charts
├── docker/                   # Containerisation assets
├── config.yaml               # Pipeline & DB settings
├── main.py                   # CLI / FastAPI entry point
├── generate_synthetic_data.py            # Interactive synthetic data tool
├── generate_synthetic_data_simple.py     # Non-interactive quick generator
├── setup_mongodb.py                       # Advanced MongoDB bootstrap
├── setup_mongodb_simple.py                # Quick MongoDB bootstrap
└── requirements.txt          # Runtime dependencies
```

## Configuration

Edit `config.yaml` to customize:
- API endpoints and timeouts
- MongoDB connection settings
- Deduplication thresholds
- Batch processing sizes
- Chart generation settings

### MongoDB Configuration

The pipeline stores data in MongoDB collections:
- `raw_hosts`: Original vendor data with metadata
- `normalized_hosts`: Unified host schema after normalization
- `deduplicated_hosts`: Final deduplicated hosts
- `pipeline_runs`: Pipeline execution metadata and statistics
- `host_metadata`: Additional host metadata and database info
- `vendor_configs`: Vendor-specific configurations
- `api_pagination_state`: API pagination state for resume functionality

**Type Safety**: The codebase uses PyMongo's built-in type hints (v4.1+) for better IDE support and code quality. See [PyMongo Type Hints Guide](docs/PYMONGO_TYPE_HINTS.md) for details.

**Pagination State Management**: MongoDB-based pagination state tracking enables resume functionality across multiple instances and system restarts. See [Pagination State Demo](examples/pagination_state_demo.py) for details.

#### Database Setup

Use the provided setup scripts to initialize MongoDB:

```bash
# Quick setup (recommended)
python setup_mongodb_simple.py

# Full setup with advanced features
python setup_mongodb.py --connection-string "mongodb://localhost:27017/" --database-name "armis_pipeline"

# Validate existing setup
python setup_mongodb.py --validate-only
```

The setup scripts will:
- Create all required collections
- Set up optimal indexes for performance
- Create vendor configurations
- Initialize database metadata
- Create MongoDB views for common queries

## Testing

Run the test suite:
```bash
pytest tests/
```

## AWS ECS Deployment

The project is designed for easy deployment to AWS ECS:

1. **Build production image**:
```bash
docker build -f docker/Dockerfile --target production -t armis-pipeline .
```

2. **Push to ECR**:
```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com
docker tag armis-pipeline:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/armis-pipeline:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/armis-pipeline:latest
```

3. **Deploy to ECS** using the provided task definition and service configuration.

## Visualizations

The pipeline generates several interactive charts:
- **OS Distribution**: Pie chart showing host distribution by operating system
- **Host Age Analysis**: Bar chart comparing new vs old hosts (≤30 days vs >30 days)
- **Vendor Distribution**: Bar chart showing data sources
- **Cloud Provider Distribution**: Pie chart of cloud vs on-premise hosts
- **Dashboard**: Comprehensive view with all charts

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

This project is licensed under the MIT License.