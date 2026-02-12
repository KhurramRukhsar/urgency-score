import psycopg2
import pandas as pd
import numpy as np
from config import Config

def get_main_db_connection():
    """Establish connection to the main application database."""
    return psycopg2.connect(
        dbname=Config.DB_NAME,
        user=Config.DB_USER,
        host=Config.DB_HOST,
        password=Config.DB_PASSWORD,
        connect_timeout=10
    )

def fetch_valid_msisdns(cursor, limit_cases=100, logger=None):
    """Fetch distinct MSISDNs from draft_cases with random fallback."""
    try:
        cursor.execute("""
        SELECT DISTINCT msisdn
        FROM (
            SELECT d.msisdn, cm.*
            FROM public.draft_cases d
            RIGHT JOIN public.case_metadata cm
                ON d.id = cm.draft_case_id
            WHERE d.msisdn IS NOT NULL
        ) valid_numbers;
        """)

        numbers_df = pd.DataFrame(
            cursor.fetchall(),
            columns=['msisdn']
        )
        
        if numbers_df.empty or len(numbers_df) < limit_cases:
            if logger:
                logger.warning(f"Only {len(numbers_df)} MSISDNs found. Using random fallback numbers.")
            random_numbers = np.random.randint(
                3000000000, 
                3500000000, 
                size=limit_cases,
                dtype=np.int64
            )
            numbers_df = pd.DataFrame({
                'msisdn': [f'+92{num}' for num in random_numbers]
            })
        return numbers_df
    except Exception as e:
        if logger:
            logger.error(f"✗ MSISDN fetch failed: {type(e).__name__}: {str(e)}")
        raise e

def fetch_case_data(cursor, limit_cases=100):
    """Fetch unique case metadata including products and categories."""
    cursor.execute("""
    WITH unique_cases AS (
        SELECT DISTINCT ON (draft_case_id) *
        FROM case_metadata
        WHERE draft_case_id IS NOT NULL
        ORDER BY draft_case_id, create_dt DESC
        LIMIT %s
    )
    SELECT
        uc.*,
        predicted_data->>'category'               AS category,
        predicted_data->>'subCategory'            AS subCategory,
        predicted_data->'crops'->>0               AS crop,
        predicted_data->'fruits'->>0              AS fruit,
        predicted_data->'vegetables'->>0          AS vegetable,
        predicted_data->'otherCrops'->>0          AS other_crop,
        predicted_data->'diseases'->>0             AS disease,
        predicted_data->'pests'->>0               AS pest,
        predicted_data->'weeds'->>0               AS weed,
        predicted_data->'categories'->>0          AS category_item,
        predicted_data->'locations'->>0           AS location,
        predicted_data->'livestocks'->>0          AS livestock,
        predicted_data->'livestockDisease'->>0    AS livestock_disease,
        predicted_data->'subCategories'->>0       AS sub_category_item,
        predicted_data->'nutrientDeficiency'->>0  AS nutrient_deficiency,
        predicted_data->'abioticStress'->>0       AS abiotic_stress,
        predicted_data->'livestockNutrition'->>0  AS livestock_nutrition,
        predicted_data->'livestockManagement'->>0 AS livestock_management,
        predicted_data->>'title'                  AS title,
        (recomended_products->0->>'title') as product_name,
        (recomended_products->0->>'onlineStoreUrl') as online_store_url
    FROM unique_cases uc;
    """, (limit_cases,))
    
    rows = cursor.fetchall()
    colnames = [desc[0] for desc in cursor.description]
    return pd.DataFrame(rows, columns=colnames)
