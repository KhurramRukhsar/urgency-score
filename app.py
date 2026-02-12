import streamlit as st
import pandas as pd
import numpy as np
import time
from datetime import datetime
from config import Config
from src.utils import setup_logging, StreamlitLogHandler, timer
from src.database import get_main_db_connection, fetch_valid_msisdns, fetch_case_data
from src.weather import get_weather_db_connection, fetch_weather_data, calculate_dynamic_weather_contextual
from src.scoring import ScoringSystem
from src.llm import query_llm, generate_sms_prompt
from src.agronomy import assign_realistic_data

# Setup logging
logger = setup_logging()

# Streamlit Page Config
st.set_page_config(page_title="Agricultural Urgency Advisory System", layout="wide")
st.title("🌾 Agricultural Urgency Advisory System")
st.caption("Real-time Urgency Scoring & SMS Generation Demo with Weather Integration")

# Sidebar
st.sidebar.header("📊 System Logs")
log_container = st.sidebar.empty()
logger.addHandler(StreamlitLogHandler(log_container))

st.sidebar.header("⚙️ Controls")
run_pipeline = st.sidebar.button("▶ Run Full Pipeline")
limit_cases = st.sidebar.slider("Cases to process", 10, 200, 100)

if run_pipeline:
    pipeline_start_time = time.time()
    step_times = {}
    progress = st.progress(0)
    status = st.empty()

    logger.info("=" * 60)
    logger.info("STARTING PIPELINE EXECUTION")
    logger.info(f"Processing limit: {limit_cases} cases")
    logger.info("=" * 60)

    # 1. Main DB Connection
    step_start = time.time()
    try:
        status.info("Step 1/11: Connecting to main database...")
        conn = get_main_db_connection()
        cursor = conn.cursor()
        step_times['db_connection'] = time.time() - step_start
        status.success("Main database connected")
    except Exception as e:
        logger.error(f"✗ Main database connection failed: {e}")
        st.error(f"Main database connection failed: {e}")
        st.stop()
    progress.progress(5)

    # 2. MSISDN Fetching
    step_start = time.time()
    status.info("Step 2/11: Fetching valid MSISDNs...")
    numbers_df = fetch_valid_msisdns(cursor, limit_cases, logger)
    step_times['msisdn_fetch'] = time.time() - step_start
    status.success(f"Fetched {len(numbers_df)} MSISDNs")
    progress.progress(10)

    # 3. Case Data Fetching
    step_start = time.time()
    status.info("Step 3/11: Fetching case metadata...")
    df = fetch_case_data(cursor, limit_cases)
    cursor.close()
    conn.close()
    step_times['case_fetch'] = time.time() - step_start
    status.success(f"Fetched {len(df)} cases")
    progress.progress(25)

    # 4. MSISDN Assignment
    step_start = time.time()
    status.info("Step 4/11: Assigning MSISDNs to cases...")
    df['msisdn'] = np.random.choice(numbers_df['msisdn'], size=len(df), replace=(len(numbers_df) < len(df)))
    step_times['msisdn_assignment'] = time.time() - step_start
    status.success(f"Assigned MSISDNs to {len(df)} cases")
    progress.progress(30)

    # 5. Weather Data
    step_start = time.time()
    try:
        status.info("Step 5/11: Fetching weather data...")
        w_conn = get_weather_db_connection()
        w_df = fetch_weather_data(w_conn.cursor(), logger)
        w_conn.close()
        step_times['weather_fetch'] = time.time() - step_start
        status.success(f"Fetched weather for {len(w_df)} locations")
        
        with st.expander("🌤️ Weather Statistics Summary"):
            st.write(f"**Locations:** {len(w_df)}")
            st.write(f"**Temperature Range:** {w_df['temp_95th'].mean():.1f}°C (95th %ile)")
            st.write(f"**Precipitation Range:** {w_df['precip_95th'].mean():.1f}mm (95th %ile)")
            st.dataframe(w_df[['location_name', 'temp_95th', 'precip_95th']].head(5), width='stretch')
    except Exception as e:
        logger.warning(f"Weather database failed, using fallback: {e}")
        st.warning(f"Weather database failed: {e}")
        w_df = pd.DataFrame() 
    progress.progress(40)

    # 6. Weather Assignment
    step_start = time.time()
    status.info("Step 6/11: Assigning weather locations...")
    df['location_key'] = np.random.choice(w_df['location_key'], size=len(df), replace=(len(w_df) < len(df)))
    df = pd.merge(df, w_df, on='location_key', how='left')
    df['name'] = df['location_name']
    step_times['weather_assignment'] = time.time() - step_start
    status.success("Weather locations assigned")
    progress.progress(45)

    # 7. Loading Reference CSVs
    step_start = time.time()
    status.info("Step 7/11: Loading references...")
    try:
        diseases = pd.read_csv("disease_severity.csv")
        growth_stages = pd.read_csv("updated_growth_stages.csv")
        crop_mapping = pd.read_csv("crop_disease_stage.csv")
        step_times['csv_load'] = time.time() - step_start
        
        st.subheader("📚 Reference Knowledge Base")
        col1, col2 = st.columns(2)
        with col1:
            with st.expander(f"🦠 Disease Severity ({len(diseases)} rows)", expanded=True):
                st.dataframe(diseases.head(20), width='stretch', height=300)
        with col2:
            with st.expander(f"🌱 Growth Stages ({len(growth_stages)} rows)", expanded=True):
                st.dataframe(growth_stages.head(20), width='stretch', height=300)
        with st.expander(f"🔗 Crop-Disease Mapping ({len(crop_mapping)} rows)", expanded=True):
            st.dataframe(crop_mapping, width='stretch', height=400)
    except Exception as e:
        st.error(f"CSV loading failed: {e}")
        st.stop()
    progress.progress(50)

    # 8. Data Assignment
    step_start = time.time()
    status.info("Step 8/11: Data enrichment...")
    df = assign_realistic_data(df, crop_mapping)
    step_times['data_assignment'] = time.time() - step_start
    status.success("Data enrichment completed")
    progress.progress(60)

    # 9. Scoring
    step_start = time.time()
    status.info("Step 9/11: Calculating scores...")
    df['V_Contextual'] = df.apply(calculate_dynamic_weather_contextual, axis=1)
    scoring = ScoringSystem(diseases, growth_stages, crop_mapping)
    df_scored = scoring.calculate_scores(df).head(limit_cases)
    step_times['urgency_calculation'] = time.time() - step_start
    status.success("Scoring completed")
    
    st.subheader("📊 Scoring Summary")
    col1, col2, col3 = st.columns(3)
    col1.metric("CRITICAL Cases", (df_scored['Urgency Band'] == 'CRITICAL').sum())
    col2.metric("HIGH Cases", (df_scored['Urgency Band'] == 'HIGH').sum())
    col3.metric("MEDIUM Cases", (df_scored['Urgency Band'] == 'MEDIUM').sum())
    progress.progress(75)

    # 10. SMS Generation
    step_start = time.time()
    status.info("Step 10/11: Generating SMS messages...")
    results = []
    sms_progress = st.progress(0)
    for i, row in df_scored.iterrows():
        sms_start = time.time()
        prompt = generate_sms_prompt(row)
        sms = query_llm(prompt, logger)
        sms_time = time.time() - sms_start
        
        # Build results with exact v17 column keys
        results.append({
            "Case ID": row.get("draft_case_id"),
            "MSISDN": row['msisdn'],
            "Created At": row.get("create_dt"),
            "Weather Location": row['location_name'],
            "Site ID": row['site_id'],
            "Latitude": row['lat'],
            "Longitude": row['lng'],
            "Crop": row['crop'],
            "Disease": row['disease'],
            "Growth Stage": row['Stage Name'],
            "V_Severity": round(row['V_Severity'], 2),
            "V_Growth": round(row['V_Growth'], 2),
            "V_Disease_Type": round(row['V_Disease_Type'], 2),
            "V_Time": row['V_Time'],
            "V_Contextual": round(row['V_Contextual'], 2),
            "U_Score": round(row['U_Score'], 2),
            "Urgency Band": row['Urgency Band'],
            "Product Name": row['product_name'],
            "Product URL": row['online_store_url'],
            "SMS": sms,
            "Character Count": len(sms),
            "Generation Time (s)": round(sms_time, 2)
        })
        sms_progress.progress((len(results))/len(df_scored))
    
    results_df = pd.DataFrame(results)
    sms_progress.empty()
    step_times['sms_generation'] = time.time() - step_start
    status.success("SMS generation completed")
    progress.progress(95)

    # 11. Results Display
    st.subheader("📊 Results Overview with All Scores")
    
    # Matching display columns from v17
    display_columns = [
        "Case ID", "MSISDN", "Created At", "Weather Location",
        "Crop", "Disease", "Growth Stage",
        "V_Severity", "V_Growth", "V_Disease_Type", "V_Time", "V_Contextual",
        "U_Score", "Urgency Band",
        "Product Name", "Product URL",
        "SMS", "Character Count", "Generation Time (s)"
    ]
    available_columns = [col for col in display_columns if col in results_df.columns]
    st.dataframe(results_df[available_columns], use_container_width=True, height=500)
    
    with st.expander("📈 Performance Metrics"):
        total_time = time.time() - pipeline_start_time
        perf_df = pd.DataFrame([{"Step": s.replace('_', ' ').title(), "Time (s)": f"{t:.2f}"} for s, t in step_times.items()])
        st.table(perf_df)
        st.metric("Total Processing Time", f"{total_time:.2f}s")

    st.subheader("📈 Urgency Distribution")
    st.bar_chart(results_df['Urgency Band'].value_counts())
    
    st.subheader("📱 SMS Length Distribution")
    c1, c2, c3 = st.columns(3)
    c1.metric("Average Length", f"{results_df['Character Count'].mean():.0f}")
    c2.metric("Min Length", f"{results_df['Character Count'].min():.0f}")
    c3.metric("Max Length", f"{results_df['Character Count'].max():.0f}")

    st.download_button("⬇ Download Complete Results CSV", results_df.to_csv(index=False), "results.csv", "text/csv")
    progress.progress(100)
    status.success("✅ Pipeline completed successfully!")
