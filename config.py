import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

class Config:
    # Main Database
    DB_NAME = os.getenv('DB_NAME', 'agri_main_db')
    DB_USER = os.getenv('DB_USER', 'postgres')
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PASSWORD = os.getenv('DB_PASSWORD')  # No hardcoded default for password
    
    # Weather Database
    WEATHER_DB_NAME = os.getenv('WEATHER_DB_NAME', 'weather_db')
    WEATHER_DB_USER = os.getenv('WEATHER_DB_USER', 'postgres')
    WEATHER_DB_HOST = os.getenv('WEATHER_DB_HOST', 'localhost')
    WEATHER_DB_PASSWORD = os.getenv('WEATHER_DB_PASSWORD')  # No hardcoded default for password
    
    # LLM Settings
    LLM_API_URL = os.getenv('LLM_API_URL', 'http://localhost:11434/api/chat')
    LLM_MODEL_NAME = os.getenv('LLM_MODEL_NAME', 'rfmmodel_v2:latest')
    
    # Application settings
    LOG_FILE = 'pipeline_debug.log'
    DEBUG_MODE = True
