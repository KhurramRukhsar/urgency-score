# Agricultural Urgency Advisory System

A modular, secure, and real-time urgency scoring and SMS generation system for agricultural diagnostics. This system is a refactored and synchronized version of the legacy `app_v17.py`, providing a production-ready architecture while maintaining 100% logic parity.

## 🚀 Features

- **Modular Architecture**: Separated concerns into specialized modules for database, weather, LLM, agronomy, and scoring.
- **Dynamic Weather Integration**: Real-time urgency calculation based on local 30-day weather anomalies.
- **Synchronized Scoring**: Implements the identical urgency weighting and band logic as the base system.
- **Secure Configuration**: Externalized credentials and API settings using `.env`.
- **LLM-Powered SMS**: Automated generation of localized, character-constrained crisis intervention messages.
- **Interactive UI**: Full 11-step interactive Streamlit pipeline with real-time logs and performance metrics.

## 📁 Project Structure

```text
├── app.py                # Main Streamlit application entry point
├── config.py             # Configuration loader (security layer)
├── .env                  # Environment secrets (DO NOT COMMIT)
├── src/
│   ├── database.py       # Database connection & data fetching
│   ├── llm.py            # LLM API interface & prompt generation
│   ├── scoring.py        # Urgency scoring algorithm logic
│   ├── weather.py        # Weather API & threshold processing
│   ├── agronomy.py       # Crop/Disease data enrichment logic
│   └── utils.py          # Logging & performance helpers
├── disease_severity.csv  # Reference dataset
├── updated_growth_stages.csv # Reference dataset
├── crop_disease_stage.csv # Reference dataset
└── requirements.txt      # Project dependencies
```

## 🛠️ Setup & Installation

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment**:
   Create a `.env` file in the root directory with the following variables:
   ```env
   # Main DB
   DB_NAME=...
   DB_USER=...
   DB_HOST=...
   DB_PASSWORD=...

   # Weather DB
   WEATHER_DB_NAME=...
   WEATHER_DB_USER=...
   WEATHER_DB_HOST=...
   WEATHER_DB_PASSWORD=...

   # LLM API
   LLM_API_URL=http://localhost:11434/api/chat
   LLM_MODEL_NAME=rfmmodel_v2:latest
   ```

3. **Run the Application**:
   ```bash
   streamlit run app.py
   ```

## ⚙️ Configuration

Settings are managed in `config.py`. You can adjust LLM models, API timeouts, and logging levels globally from here.
