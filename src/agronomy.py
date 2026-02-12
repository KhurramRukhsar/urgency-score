import numpy as np

def assign_realistic_data(df, crop_mapping_df):
    """
    Enrich the dataframe with realistic crops, diseases, and growth stages 
    based on the reference mapping. This is essential for the demo environment 
    where database entries might be incomplete.
    """
    enriched_df = df.copy()
    
    if crop_mapping_df.empty:
        return enriched_df

    # 1. Assign realistic crops
    valid_crop_list = crop_mapping_df['crop'].dropna().unique()
    if len(valid_crop_list) > 0:
        enriched_df['crop'] = np.random.choice(valid_crop_list, size=len(enriched_df))
    
    # 2. Create crop-disease dictionary for faster lookup
    crop_disease_dict = {
        crop: crop_mapping_df[crop_mapping_df['crop'] == crop]['disease'].dropna().unique()
        for crop in valid_crop_list
    }
    
    # 3. Assign diseases based on the selected crop
    def assign_realistic_disease(crop):
        available_diseases = crop_disease_dict.get(crop)
        if available_diseases is not None and len(available_diseases) > 0:
            return np.random.choice(available_diseases)
        return np.random.choice(crop_mapping_df['disease'].unique())
    
    enriched_df['disease'] = enriched_df['crop'].apply(assign_realistic_disease)
    
    # 4. Assign growth stages based on crop and disease
    def assign_realistic_growth_stage(row):
        stages = crop_mapping_df[
            (crop_mapping_df['crop'] == row['crop']) &
            (crop_mapping_df['disease'] == row['disease'])
        ]['growth_stage'].unique()
        return np.random.choice(stages) if (stages is not None and len(stages) > 0) else "Vegetative"
    
    enriched_df['Stage Name'] = enriched_df.apply(assign_realistic_growth_stage, axis=1)
    
    return enriched_df
