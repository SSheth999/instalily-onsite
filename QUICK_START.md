# Quick Start Guide

## Initial Setup (Already Completed)

The project has been set up with:
- ✅ Virtual environment created (`venv/`)
- ✅ All dependencies installed
- ✅ Project structure created

## Activating the Virtual Environment

**Option 1: Using the activation script**
```bash
source activate.sh
```

**Option 2: Manual activation**
```bash
source venv/bin/activate
```

## Project Structure

```
case-study-onsite/
├── venv/                    # Virtual environment (gitignored)
├── src/                     # Source code
│   ├── scraper/            # Web scraping module
│   ├── etl/                # ETL pipeline
│   ├── ai/                 # AI insights engine
│   ├── api/                # Backend API
│   └── models/             # Data models
├── tests/                  # Test files
├── data/                   # Data storage (gitignored)
├── requirements.txt        # Python dependencies
├── .gitignore             # Git ignore rules
├── README.md              # Full documentation
└── setup.sh               # Setup script
```

## Next Steps

1. **Create `.env` file** with your API keys:
   ```bash
   cp .env.example .env
   # Then edit .env with your actual API keys
   ```

2. **Start developing**:
   - Implement the scraper in `src/scraper/`
   - Build the ETL pipeline in `src/etl/`
   - Create AI insights in `src/ai/`
   - Set up the API in `src/api/`

## Installed Dependencies

- **Web Scraping**: requests, beautifulsoup4, selenium, httpx
- **Data Processing**: pandas, numpy
- **AI APIs**: openai, anthropic
- **Backend**: fastapi, uvicorn, sqlalchemy
- **Utilities**: python-dotenv, loguru, pytest

## Running Commands

All commands should be run with the virtual environment activated:

```bash
# Install new packages
pip install <package-name>

# Run tests
pytest

# Start the API server (once implemented)
uvicorn src.api.app:app --reload
```

