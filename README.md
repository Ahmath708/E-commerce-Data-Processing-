# E-commerce Data Processing Pipeline

ETL pipeline for processing confidential customer data with MongoDB, data normalization, validation, and API integrations.

## Features

- **Extract**: Data extraction from APIs, databases, and files (CSV/JSON)
- **Transform**: Data normalization for inconsistent data sources
- **Load**: MongoDB storage with batch processing
- **Validate**: Automated data validation and quality checks
- **API**: REST API for real-time data synchronization

## Project Structure

```
ecommerce-data-pipeline/
├── src/
│   ├── config.py          # Configuration management
│   ├── models.py          # Pydantic data models
│   ├── database.py       # MongoDB connection and operations
│   ├── validator.py      # Data validation and quality checks
│   ├── extract.py        # Data extraction (API, File, DB sources)
│   ├── transform.py      # Data normalization and transformation
│   ├── load.py           # Data loading to MongoDB
│   ├── pipeline.py       # ETL pipeline orchestration
│   ├── api.py            # REST API endpoints
│   └── main.py           # Entry point with scheduler
├── tests/
│   └── test_pipeline.py  # Unit tests
├── .env.example          # Environment variables template
├── requirements.txt      # Python dependencies
└── README.md            # Documentation
```

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure environment:
```bash
cp .env.example .env
# Edit .env with your MongoDB and API settings
```

3. Run the pipeline:
```bash
python src/main.py
```

4. Run the API server:
```bash
python src/api.py
```

## API Endpoints

- `GET /health` - Health check
- `GET /api/customers` - List customers
- `POST /api/customers` - Create customer
- `GET /api/products` - List products
- `GET /api/orders` - List orders
- `PUT /api/orders/<id>/status` - Update order status
- `POST /api/sync` - Trigger data sync

## Testing

```bash
pytest tests/ -v
```