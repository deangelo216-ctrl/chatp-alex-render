"""
CHATP Supabase Client — Shared database wrapper
Used by alex_agent.py, dispatch_service.py, and dispatch_api.py
"""

import os
import logging
from supabase import create_client, Client

logger = logging.getLogger("chatp.supabase")

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")

_client: Client = None

def get_client() -> Client:
    """Get or create Supabase client singleton."""
    global _client
    if _client is None:
        if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
            logger.error("SUPABASE_URL and SUPABASE_SERVICE_KEY must be set")
            raise ValueError("Missing Supabase credentials")
        _client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
        logger.info(f"Supabase connected: {SUPABASE_URL[:40]}...")
    return _client

def query(table: str):
    """Shortcut: get_client().table(table)"""
    return get_client().table(table)

# Quick test on import
if SUPABASE_URL:
    try:
        get_client()
        logger.info("✅ Supabase client ready")
    except Exception as e:
        logger.warning(f"⚠️ Supabase not connected: {e}")
