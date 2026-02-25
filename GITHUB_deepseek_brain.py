"""
CHATP DeepSeek Brain — Post-call AI analysis
Analyzes completed calls for booking quality, sentiment, follow-up needs.
Conditional: only runs if DEEPSEEK_API_KEY is set.
"""

import os
import json
import logging
import requests
from datetime import datetime, timezone

logger = logging.getLogger("chatp.deepseek")

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_URL = "https://api.deepseek.com/v1/chat/completions"

class DeepSeekBrain:
    def __init__(self):
        self.enabled = bool(DEEPSEEK_API_KEY)
        if self.enabled:
            logger.info("✅ DeepSeek Brain active")
        else:
            logger.info("⚠️ DeepSeek Brain disabled (no API key)")

    def analyze_call(self, call_data: dict) -> dict:
        """Analyze a completed call for quality and insights."""
        if not self.enabled:
            return {"status": "disabled", "reason": "No DeepSeek API key"}

        prompt = f"""Analyze this CHATP airport transportation call:

Caller: {call_data.get('caller_name', 'Unknown')}
Phone: {call_data.get('caller_phone', 'Unknown')}
Duration: {call_data.get('duration_seconds', 0)} seconds
Outcome: {call_data.get('outcome', 'unknown')}
Reservation: {call_data.get('reservation_code', 'none')}
Transcript Summary: {call_data.get('summary', 'No summary available')}

Provide a brief JSON analysis with:
- sentiment (positive/neutral/negative)
- booking_quality (1-10)
- follow_up_needed (true/false)
- follow_up_reason (string or null)
- upsell_opportunity (string or null)
- key_insights (list of strings, max 3)

Respond ONLY with valid JSON."""

        try:
            response = requests.post(
                DEEPSEEK_URL,
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "deepseek-chat",
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 500,
                    "temperature": 0.3,
                },
                timeout=30,
            )
            response.raise_for_status()
            result = response.json()
            content = result["choices"][0]["message"]["content"]

            # Parse JSON from response
            analysis = json.loads(content)
            analysis["analyzed_at"] = datetime.now(timezone.utc).isoformat()
            analysis["status"] = "complete"

            logger.info(f"Call analysis complete: sentiment={analysis.get('sentiment')}, quality={analysis.get('booking_quality')}")
            return analysis

        except json.JSONDecodeError:
            logger.warning("DeepSeek returned non-JSON response")
            return {"status": "error", "reason": "Invalid response format"}
        except requests.RequestException as e:
            logger.error(f"DeepSeek API error: {e}")
            return {"status": "error", "reason": str(e)}
        except Exception as e:
            logger.error(f"DeepSeek analysis failed: {e}")
            return {"status": "error", "reason": str(e)}
