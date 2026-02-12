import psycopg2
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from config import Config

def get_weather_db_connection():
    """Establish connection to the weather database."""
    return psycopg2.connect(
        dbname=Config.WEATHER_DB_NAME,
        user=Config.WEATHER_DB_USER,
        host=Config.WEATHER_DB_HOST,
        password=Config.WEATHER_DB_PASSWORD,
        connect_timeout=10
    )

def fetch_weather_data(cursor, logger=None):
    """Fetch weather statistics and latest values from weather store."""
    thirty_days_ago = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
    
    # Step 1: Get location statistics
    cursor.execute("""
        SELECT 
            CONCAT(location_name, '|', site_id) as location_key,
            location_name,
            site_id,
            lat,
            lng,
            PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY max_temp_c) as temp_95th,
            PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY max_temp_c) as temp_75th,
            PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY max_temp_c) as temp_median,
            PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY min_temp_c) as temp_25th,
            PERCENTILE_CONT(0.05) WITHIN GROUP (ORDER BY min_temp_c) as temp_5th,
            PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY precipitation_mm) as precip_95th,
            PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY precipitation_mm) as precip_75th,
            PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY precipitation_mm) as precip_median,
            MAX(snow_cm) as max_snow,
            AVG(COALESCE(daytime_cloud_cover_pct, 50)) as avg_cloud_cover,
            MAX(weather_date) as latest_date
        FROM weather_urgency_score
        WHERE location_name IS NOT NULL AND site_id IS NOT NULL
        GROUP BY location_name, site_id, lat, lng
        ORDER BY location_name, site_id;
    """)
    
    weather_df = pd.DataFrame(cursor.fetchall(), columns=[desc[0] for desc in cursor.description])
    
    if not weather_df.empty:
        location_keys = weather_df['location_key'].tolist()
        cursor.execute("""
        SELECT 
            CONCAT(w1.location_name, '|', w1.site_id) as location_key,
            w1.max_temp_c as latest_max_temp,
            w1.min_temp_c as latest_min_temp,
            w1.precipitation_mm as latest_precipitation,
            w1.snow_cm as latest_snow,
            COALESCE(w1.daytime_cloud_cover_pct, 50) as latest_cloud_cover
        FROM weather_urgency_score w1
        """)
        
        latest_df = pd.DataFrame(cursor.fetchall(), columns=[desc[0] for desc in cursor.description])
        weather_df = pd.merge(weather_df, latest_df, on='location_key', how='left')
        
    return weather_df

def calculate_dynamic_weather_contextual(row):
    """
    Calculate contextual urgency based on weather conditions using
    DYNAMIC THRESHOLDS from 30-day historical data.
    """
    score = 5.0
    try:
        # Extract and convert values
        latest_max_temp = float(row['latest_max_temp']) if pd.notna(row['latest_max_temp']) else 20.0
        latest_min_temp = float(row['latest_min_temp']) if pd.notna(row['latest_min_temp']) else 10.0
        latest_precipitation = float(row['latest_precipitation']) if pd.notna(row['latest_precipitation']) else 0.0
        latest_snow = float(row['latest_snow']) if pd.notna(row['latest_snow']) else 0.0
        latest_cloud_cover = float(row['latest_cloud_cover']) if pd.notna(row['latest_cloud_cover']) else 50.0
        
        # Thresholds from historical data
        temp_95th = float(row['temp_95th']) if pd.notna(row['temp_95th']) else 30.0
        temp_75th = float(row['temp_75th']) if pd.notna(row['temp_75th']) else 25.0
        temp_median = float(row['temp_median']) if pd.notna(row['temp_median']) else 20.0
        temp_25th = float(row['temp_25th']) if pd.notna(row['temp_25th']) else 15.0
        temp_5th = float(row['temp_5th']) if pd.notna(row['temp_5th']) else 10.0
        
        precip_95th = float(row['precip_95th']) if pd.notna(row['precip_95th']) else 20.0
        precip_75th = float(row['precip_75th']) if pd.notna(row['precip_75th']) else 5.0
        precip_median = float(row['precip_median']) if pd.notna(row['precip_median']) else 0.0
        
        max_snow = float(row['max_snow']) if pd.notna(row['max_snow']) else 0.0
        
        avg_temp = (latest_max_temp + latest_min_temp) / 2
        
        if avg_temp >= temp_95th: score += 3.0
        elif avg_temp >= temp_75th:  score += 1.5
        elif avg_temp <= temp_5th: score += 3.0
        elif avg_temp <= temp_25th: score += 1.5
        
        if latest_max_temp > 40: score += 2.0
        if latest_min_temp < 0: score += 2.0
        
        if latest_precipitation >= precip_95th: score += 3.0
        elif latest_precipitation >= precip_75th: score += 2.0
        elif latest_precipitation > precip_median: score += 1.0
        
        if latest_precipitation > 50: score += 1.0
        
        if max_snow > 0:
            if latest_snow > 10: score += 2.0
            elif latest_snow > 0: score += 1.0
            
        if latest_cloud_cover > 80: score += 1.0
        elif latest_cloud_cover < 20: score += 0.5
        
        if (latest_max_temp - latest_min_temp) > 15: score += 1.0
        
        if abs(avg_temp - temp_median) > 5: score += 1.0
        if abs(latest_precipitation - precip_median) > precip_median * 2: score += 1.0
                
    except Exception:
        score = 5.0
        
    return max(1.0, min(10.0, score))
