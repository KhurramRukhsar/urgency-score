# Technical Walkthrough: Agricultural Urgency Advisory System

This document provides a detailed technical breakdown of the logic and implementation details of the modularized agricultural diagnostic advisory system, synchronized with the logic of legacy `app_v17.py`.

## 1. Modular Architecture (The 11-Step Pipeline)

The application implements a full-cycle pipeline, logically separated for maintainability:

1.  **DB Connection**: Initializes secure pool-based connections to PostgreSQL.
2.  **MSISDN Fetching**: Validates and retrieves active user numbers with random fallback logic.
3.  **Case Metadata**: Fetches top-limit unique cases using `DISTINCT ON` to ensure data freshness.
4.  **MSISDN Assignment**: Randomly maps cases to valid users for targeted messaging.
5.  **Weather Synchronization**: Retrieves 30-day historical weather stats (percentiles) from the weather store.
6.  **Location Mapping**: Assigns weather sites to cases based on geographic availability.
7.  **Data Loading**: Imports reference CSVs for diseases, growth stages, and mappings.
8.  **Agronomy Enrichment**: Uses `src.agronomy` to assign realistic crops/diseases/stages where missing.
9.  **Urgency Scoring**: Executes the decision engine to calculate U-Scores.
10. **SMS Generation**: Queries the LLM with strict character and tone constraints.
11. **Results Display**: Visualizes scoring distribution, SMS content, and performance metrics.

## 2. Decision Engine Logic

### The Urgency Formula
The system remains 100% synchronized with the original weighting:
- **V_Severity (40%)**: Disease-specific severity from reference tables.
- **V_Growth (25%)**: Sensitivity based on the crop's current growth stage.
- **V_Disease_Type (15%)**: Mapped criticality in the specific crop context.
- **V_Time (10%)**: Temporal urgency based on the creation date of the case.
- **V_Contextual (10%)**: Dynamic weather anomaly score.

### Dynamic Weather Context (The "Brain")
Instead of static triggers, the system uses **Relative Anomaly Detection**:
- **Percentile Thresholds**: Calculates 95th (extreme heat/rain) and 5th (extreme cold) percentiles per location.
- **Micro-Climate Sensitivity**: A temperature of 30°C in a cold region triggers a higher urgency spike than in a tropical region.
- **Composite Scoring**: Includes variability swings, cloud cover, and anomaly gaps from 30-day medians.

## 3. Communication Layer (LLM)
The `src.llm` module uses **Hard Rule Enforcement** in prompt engineering:
- **Constraints**: 150-character limit, English-only, mandatory Product URL.
- **Adaptive Tone**: Automatically prepends "URGENT!" for the **CRITICAL** urgency band.
- **Data Privacy**: Strips internal U-Scores and technical IDs from the final SMS output.

## 4. Security & Sustainability
- **Credential Protection**: All sensitive host/pass info is moved to `.env` (excluded from Git).
- **Service Isolation**: Each logic layer (Database, LLM, Scoring) is decoupled, allowing updates to one without breaking others.
- **Performance Profiling**: Built-in timers track per-step execution, facilitating future bottleneck identification.
