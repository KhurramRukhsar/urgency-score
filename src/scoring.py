import pandas as pd
import numpy as np
from datetime import datetime

class ScoringSystem:
    def __init__(self, diseases_df, growth_stages_df, crop_mapping_df):
        self.diseases = diseases_df
        self.growth_stages = growth_stages_df
        self.crop_mapping = crop_mapping_df
        
        # Pre-process mapping
        self.diseases.columns = self.diseases.columns.str.strip()
        self.growth_stages.columns = self.growth_stages.columns.str.strip()
        self.crop_mapping.columns = self.crop_mapping.columns.str.strip()

    def calculate_scores(self, df):
        """Perform comprehensive urgency scoring on the dataset."""
        df_scoring = df.copy()
        
        # 1. V_Severity
        severity_col = next((c for c in self.diseases.columns if c.startswith('Severity Score')), None)
        if severity_col:
            severity_df = self.diseases[['Disease Name', severity_col]].copy()
            severity_df = severity_df.rename(columns={severity_col: 'V_Severity'})
            df_scoring = pd.merge(df_scoring, severity_df, left_on='disease', right_on='Disease Name', how='left')
            df_scoring['V_Severity'] = pd.to_numeric(df_scoring['V_Severity'], errors='coerce').fillna(df_scoring['V_Severity'].median() if not df_scoring['V_Severity'].isna().all() else 5.0)
        else:
            df_scoring['V_Severity'] = 5.0

        # 2. V_Growth
        if 'V_Growth_Score' in self.growth_stages.columns:
            growth_df = self.growth_stages[['Stage Name', 'V_Growth_Score']].copy()
            growth_df = growth_df.rename(columns={'V_Growth_Score': 'V_Growth'})
            df_scoring = pd.merge(df_scoring, growth_df, on='Stage Name', how='left')
            df_scoring['V_Growth'] = pd.to_numeric(df_scoring['V_Growth'], errors='coerce').fillna(df_scoring['V_Growth'].median() if not df_scoring['V_Growth'].isna().all() else 5.0)
        else:
            df_scoring['V_Growth'] = 5.0

        # 3. V_Disease_Type
        if 'severity' in self.crop_mapping.columns:
            disease_type_df = self.crop_mapping[['crop', 'disease', 'growth_stage', 'severity']].copy()
            disease_type_df = disease_type_df.rename(columns={'severity': 'V_Disease_Type', 'growth_stage': 'Stage Name'})
            
            df_scoring = pd.merge(df_scoring, disease_type_df, on=['crop', 'disease', 'Stage Name'], how='left')
            
            if 'V_Disease_Type' in df_scoring.columns and df_scoring['V_Disease_Type'].notna().any():
                sample_value = df_scoring['V_Disease_Type'].iloc[0]
                if isinstance(sample_value, str):
                    disease_type_mapping = {
                        'Low': 2, 'Low/Medium': 3, 'Medium': 4,
                        'Medium/High': 5, 'High': 6, 'Very High': 8, 'Critical': 9
                    }
                    df_scoring['V_Disease_Type'] = df_scoring['V_Disease_Type'].map(disease_type_mapping)
                df_scoring['V_Disease_Type'] = pd.to_numeric(df_scoring['V_Disease_Type'], errors='coerce')
            
            df_scoring['V_Disease_Type'] = df_scoring['V_Disease_Type'].fillna(df_scoring['V_Disease_Type'].median() if not df_scoring['V_Disease_Type'].isna().all() else 4.0)
        else:
            df_scoring['V_Disease_Type'] = 4.0

        # 4. V_Time
        now = pd.to_datetime(datetime.now())
        if 'create_dt' in df_scoring.columns:
            df_scoring['create_dt'] = pd.to_datetime(df_scoring['create_dt'], errors='coerce')
            time_diff = (now - df_scoring['create_dt']).dt.total_seconds() / 3600
            df_scoring['V_Time'] = np.select([time_diff <= 24, time_diff <= 72, time_diff > 72], [10, 5, 1], default=5)
        else:
            df_scoring['V_Time'] = 5

        # 5. Final U_Score
        df_scoring['U_Score'] = (
            df_scoring['V_Severity'] * 0.40 +
            df_scoring['V_Growth'] * 0.25 +
            df_scoring['V_Disease_Type'] * 0.15 +
            df_scoring['V_Time'] * 0.10 +
            df_scoring['V_Contextual'] * 0.10
        )
        
        df_scoring['Urgency Band'] = np.select(
            [df_scoring['U_Score'] >= 6.5, df_scoring['U_Score'] >= 4.0],
            ['CRITICAL', 'HIGH'],
            default='MEDIUM'
        )
        
        return df_scoring
