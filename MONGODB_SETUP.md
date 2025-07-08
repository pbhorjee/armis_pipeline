# MongoDB Setup Guide for Armis Data Pipeline

This guide covers setting up MongoDB for the Armis data pipeline, including database creation, collection setup, and performance optimization.

## Quick Start

### 1. Start MongoDB

```bash
# Using Docker (recommended)
docker run -d -p 27017:27017 --name mongodb mongo:latest

# Using Docker Compose (includes the pipeline)
cd docker
docker-compose up -d mongodb

# Using Homebrew (macOS)
brew tap mongodb/brew
brew install mongodb-community
brew services start mongodb/brew/mongodb-community
```

### 2. Install Dependencies

```bash
pip install pymongo==4.6.0
```

### 3. Set Up Database

```bash
# Simple setup (recommended for first time)
python setup_mongodb_simple.py

# Full setup with advanced features
python setup_mongodb.py

# Validate existing setup
python setup_mongodb.py --validate-only
```

## Database Structure

### Collections

| Collection | Purpose | Key Fields |
|------------|---------|------------|
| `raw_hosts` | Original vendor data | vendor, ingested_at, pipeline_run_id |
| `normalized_hosts` | Unified host schema | hostname, ip_address, vendor, os_name |
| `deduplicated_hosts` | Final unique hosts | hostname (unique), ip_address, vendor |
| `pipeline_runs` | Execution metadata | deduplicated_at, pipeline_run_id |
| `host_metadata` | Additional metadata | host_id, metadata_type, updated_at |
| `vendor_configs` | Vendor configurations | vendor_name, is_active |

### Indexes

#### Raw Hosts
- `vendor_1` - Vendor filtering
- `ingested_at_-1` - Time-based queries
- `pipeline_run_id_1` - Pipeline run tracking

#### Normalized Hosts
- `hostname_1` - Hostname lookups
- `ip_address_1` - IP address queries
- `vendor_1` - Vendor filtering
- `os_name_1` - OS distribution analysis
- `last_seen_-1` - Recent host queries
- `normalized_at_-1` - Processing time tracking
- `pipeline_run_id_1` - Pipeline run tracking
- Text index on `hostname` and `ip_address` - Full-text search

#### Deduplicated Hosts
- `hostname_1` (unique) - Unique hostname constraint
- `ip_address_1` - IP address queries
- `vendor_1` - Vendor filtering
- `os_name_1` - OS distribution analysis
- `last_seen_-1` - Recent host queries
- `first_seen_1` - Host age analysis
- `cloud_provider_1` - Cloud provider analysis
- `deduplicated_at_-1` - Processing time tracking
- `pipeline_run_id_1` - Pipeline run tracking
- Text index on `hostname`, `ip_address`, and `os_name` - Full-text search

## Setup Scripts

### Simple Setup (`setup_mongodb_simple.py`)

Quick setup for basic functionality:
- Creates all required collections
- Sets up essential indexes
- Creates vendor configurations
- Basic validation

### Full Setup (`setup_mongodb.py`)

Comprehensive setup with advanced features:
- All collections and indexes
- Vendor configurations
- Database metadata
- MongoDB views for common queries
- Comprehensive validation
- Performance optimization

#### Command Line Options

```bash
python setup_mongodb.py --help

Options:
  --connection-string TEXT    MongoDB connection string (default: mongodb://localhost:27017/)
  --database-name TEXT        Database name (default: armis_pipeline)
  --validate-only            Only validate existing setup
```

## MongoDB Views

The full setup creates MongoDB views for common queries:

### `recent_hosts`
Shows hosts seen in the last 30 days with calculated days since last seen.

### `host_statistics`
Aggregated statistics including:
- Total host count
- OS distribution
- Vendor distribution
- Cloud provider distribution

## Performance Optimization

### Index Strategy

1. **Query Performance**: Indexes on frequently queried fields
2. **Unique Constraints**: Hostname uniqueness in deduplicated hosts
3. **Text Search**: Full-text search capabilities
4. **Time-based Queries**: Descending indexes on timestamp fields

### Connection Management

- Connection pooling with PyMongo
- Proper connection cleanup
- Error handling and retry logic

### Data Storage

- Efficient document structure
- Metadata tracking for audit trails
- Pipeline run identification for data lineage

## Monitoring and Maintenance

### Database Statistics

```bash
# Get database stats
python setup_mongodb.py --validate-only
```

### Collection Monitoring

```bash
# Query stored data
python query_mongodb.py

# Get pipeline statistics via API
curl http://localhost:8000/mongodb/stats
```

### Backup and Recovery

```bash
# Backup database
mongodump --db armis_pipeline --out ./backup

# Restore database
mongorestore --db armis_pipeline ./backup/armis_pipeline
```

## Troubleshooting

### Connection Issues

```bash
# Check if MongoDB is running
docker ps | grep mongodb

# Check MongoDB logs
docker logs mongodb

# Test connection
python test_mongodb.py
```

### Setup Issues

```bash
# Validate setup
python setup_mongodb.py --validate-only

# Re-run setup
python setup_mongodb.py --database-name armis_pipeline_new
```

### Performance Issues

1. Check index usage: `db.collection.getIndexes()`
2. Monitor query performance: `db.collection.explain().find()`
3. Review collection statistics: `db.collection.stats()`

## Integration with Pipeline

The MongoDB storage is automatically integrated into the pipeline:

1. **Raw Data Storage**: API responses stored in `raw_hosts`
2. **Normalized Data**: Unified schema stored in `normalized_hosts`
3. **Final Data**: Deduplicated hosts stored in `deduplicated_hosts`
4. **Metadata**: Pipeline execution info stored in `pipeline_runs`

### API Endpoints

- `GET /mongodb/stats` - Database statistics
- `GET /mongodb/hosts?limit=100` - Retrieve hosts

### CLI Integration

Pipeline results include MongoDB storage information:
```bash
python main.py --run
```

## Security Considerations

1. **Network Security**: MongoDB should not be exposed to public networks
2. **Authentication**: Enable MongoDB authentication for production
3. **Access Control**: Use role-based access control
4. **Data Encryption**: Enable encryption at rest and in transit

## Production Deployment

For production environments:

1. **Use MongoDB Atlas** or managed MongoDB service
2. **Enable authentication and authorization**
3. **Set up monitoring and alerting**
4. **Configure automated backups**
5. **Use connection string with credentials**

Example production connection string:
```
mongodb://username:password@host:port/armis_pipeline?authSource=admin
``` 