# Armis Data Pipeline

A comprehensive data pipeline for processing and deduplicating host data from multiple security vendors (Qualys and CrowdStrike).

## Features

- **Data Fetching**: API clients for Qualys and CrowdStrike with retry logic and rate limiting
- **Data Normalization**: Convert vendor-specific formats to unified schema
- **Deduplication**: Intelligent host matching and merging using multiple criteria
- **Visualization**: Interactive charts and dashboards using Plotly
- **Docker Support**: Containerized deployment ready for AWS ECS
- **REST API**: FastAPI web interface for pipeline management

## Quick Start

### Prerequisites

- Python 3.10+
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

2. **Configure API tokens**:
```bash
export QUALYS_TOKEN="your_qualys_token"
export CROWDSTRIKE_TOKEN="your_crowdstrike_token"
```

3. **Run the pipeline**:
```bash
# Command line mode
python main.py --run

# Web server mode
python main.py --server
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

## Project Structure

```
armis/
├── src/
│   ├── api_clients/          # API clients for data fetching
│   ├── data_models/          # Pydantic models for data validation
│   ├── normalization/        # Data normalization logic
│   ├── deduplication/        # Host deduplication algorithms
│   ├── visualization/        # Chart generation and dashboards
│   └── pipeline/            # Main pipeline orchestration
├── tests/                   # Unit tests
├── docker/                  # Docker configuration
├── charts/                  # Generated visualizations
├── config.yaml             # Configuration file
├── main.py                 # Application entry point
└── requirements.txt        # Python dependencies
```

## Configuration

Edit `config.yaml` to customize:
- API endpoints and timeouts
- Deduplication thresholds
- Batch processing sizes
- Chart generation settings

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