import requests
from config import Config

def query_llm(prompt: str, logger=None) -> str:
    """Query LLM with timeout and detailed logging."""
    if logger:
        logger.info(f"Querying LLM with prompt length: {len(prompt)} chars")
    
    payload = {
        "model": Config.LLM_MODEL_NAME,
        "stream": False,
        "messages": [{"role": "user", "content": prompt}]
    }
    
    try:
        res = requests.post(Config.LLM_API_URL, json=payload, timeout=60)
        res.raise_for_status()
        return res.json().get("message", {}).get("content", "")
    except Exception as e:
        if logger:
            logger.error(f"LLM error: {type(e).__name__}: {str(e)}")
        return f"[LLM ERROR] {type(e).__name__}: {str(e)[:100]}"

def generate_sms_prompt(row):
    """Construct full prompt for SMS generation."""
    return f"""You are an urgent advisory system generating a crisis intervention SMS message. Follow EVERY rule below EXACTLY.

--- CASE AND URGENCY DATA ---
Crop: {row['crop']}
Identified Disease: {row['disease']}
Urgency Band: {row['Urgency Band']}

--- PRODUCT AND LINK (MUST INCLUDE IN SMS) ---
Recommended Product Name: {row['product_name']}
Recommended Product URL: {row['online_store_url']}

--- TONE AND HARD RULES (MUST FOLLOW) ---

1. The SMS MUST be **below 150 characters**.
2. **STRICTLY USE ENGLISH ONLY.** No Urdu.
3. **CRITICAL REQUIREMENT:** You MUST include the **Product Name** and the **COMPLETE, FULL URL** within the final SMS message body.
4. **RISK COMMUNICATION:** If Urgency Band is **CRITICAL**, start with "URGENT!".
5. DO NOT mention: U-Score, Case ID, Growth Stage.
6. END the SMS with exactly this signature:
   "Regards, Agri Advisory Team"

--- ONLY OUTPUT THE FINAL SMS ---
"""
