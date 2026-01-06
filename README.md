# GAF Contractor Data Collection & AI Insights System

A scalable web scraping and data processing system for collecting contractor information from GAF and generating AI-powered sales intelligence.

## Project Overview

This system consists of three main components:
1. **Data Collection System**: Web scraping for contractor information
2. **Data Processing Pipeline**: ETL pipeline for cleaning and structuring data
3. **AI Insights Engine**: Integration with ChatGPT/Perplexity APIs for generating actionable sales insights

## Setup Instructions

### 1. Create Virtual Environment

```bash
python3 -m venv venv
```

### 2. Activate Virtual Environment

**On macOS/Linux:**
```bash
source venv/bin/activate
```

**On Windows:**
```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Environment Configuration

Create a `.env` file in the root directory:

```env
# API Keys
OPENAI_API_KEY=your_openai_api_key_here
PERPLEXITY_API_KEY=your_perplexity_api_key_here

# Database Configuration
DATABASE_URL=postgresql://user:password@localhost:5432/contractor_db
# Or for SQLite (development):
# DATABASE_URL=sqlite:///./contractor_data.db

# Scraping Configuration
GAF_BASE_URL=https://www.gaf.com/en-us/roofing-contractors/residential
DEFAULT_ZIPCODE=10013
SEARCH_RADIUS=25

# Application Settings
LOG_LEVEL=INFO
```

### 5. Project Structure

```
case-study-onsite/
├── src/
│   ├── __init__.py
│   ├── scraper/          # Web scraping module
│   ├── etl/              # ETL pipeline
│   ├── ai/               # AI insights engine
│   ├── api/              # Backend API
│   └── models/           # Data models
├── tests/                # Test files
├── data/                 # Data storage (gitignored)
├── requirements.txt
├── .env                  # Environment variables (gitignored)
└── README.md
```

## Usage

### Running the Scraper

```bash
python -m src.scraper.main
```

### Running the ETL Pipeline

```bash
python -m src.etl.pipeline
```

### Running the API Server

```bash
uvicorn src.api.app:app --reload
```

## Features

- Scalable web scraping with rate limiting and error handling
- ETL pipeline for data cleaning and transformation
- AI-powered insights generation
- RESTful API for data access
- Database integration for structured and unstructured data
- Concurrent request handling

## Technology Stack

- **Web Scraping**: BeautifulSoup4, Selenium, httpx
- **Data Processing**: Pandas, NumPy
- **AI Integration**: OpenAI API, Anthropic API
- **Backend**: FastAPI, SQLAlchemy
- **Database**: PostgreSQL (or SQLite for development)

