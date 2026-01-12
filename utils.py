"""
utils.py - Data Loading & Geocoding Utilities
Supports CSV, Excel, Google Sheets, and OpenStreetMap geocoding.
"""

import pandas as pd
import os
import json
import time
import requests
import logging
from typing import Optional, Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# =============================================================================
# Google Sheets Loader
# =============================================================================

def load_gsheet(spreadsheet_id: str, range_name: str = "Sheet1", creds_path: Optional[str] = None) -> pd.DataFrame:
    """
    Load a Google Sheet using gspread and service account credentials.
    
    Args:
        spreadsheet_id: The Google Sheets spreadsheet ID
        range_name: The sheet/range to load (default: "Sheet1")
        creds_path: Path to service account JSON key file
    
    Returns:
        DataFrame with the sheet data
    """
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError:
        raise ImportError("Please install gspread and google-auth: pip install gspread google-auth")
    
    if creds_path is None:
        raise ValueError("Google Sheets requested but no --sheet-creds provided.")
    
    if not os.path.exists(creds_path):
        raise FileNotFoundError(f"Credentials file not found: {creds_path}")
    
    scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    creds = Credentials.from_service_account_file(creds_path, scopes=scopes)
    gc = gspread.authorize(creds)
    
    try:
        sh = gc.open_by_key(spreadsheet_id)
        worksheet = sh.worksheet(range_name)
        records = worksheet.get_all_records()
        logger.info(f"Loaded {len(records)} rows from Google Sheet")
        return pd.DataFrame(records)
    except gspread.WorksheetNotFound:
        logger.warning(f"Worksheet '{range_name}' not found, using first sheet")
        rows = sh.sheet1.get_all_records()
        return pd.DataFrame(rows)
    except Exception as e:
        logger.error(f"Error loading Google Sheet: {e}")
        raise


# =============================================================================
# Unified Table Loader
# =============================================================================

def load_table(source: str, creds_path: Optional[str] = None, max_rows: int = 200000) -> pd.DataFrame:
    """
    Unified data loader for CSV, Excel, and Google Sheets.
    
    Args:
        source: Path to CSV/Excel file OR "gsheet:<spreadsheet_id>:<range>"
        creds_path: Path to Google service account JSON (required for gsheet)
        max_rows: Maximum rows to load (safety limit)
    
    Returns:
        DataFrame with the loaded data
    """
    # Handle Google Sheets
    if source.startswith("gsheet:"):
        parts = source.split(":")
        if len(parts) < 2:
            raise ValueError("gsheet format: gsheet:<spreadsheet_id>:<range>")
        spreadsheet_id = parts[1]
        range_name = parts[2] if len(parts) >= 3 else "Sheet1"
        df = load_gsheet(spreadsheet_id, range_name, creds_path=creds_path)
        if df.shape[0] > max_rows:
            logger.warning(f"Truncating to {max_rows} rows")
            df = df.head(max_rows)
        return df
    
    # Handle local files
    if not os.path.exists(source):
        raise FileNotFoundError(f"File not found: {source}")
    
    ext = os.path.splitext(source)[1].lower()
    
    if ext in [".csv", ".txt", ".tsv"]:
        sep = "\t" if ext == ".tsv" else ","
        df = pd.read_csv(source, low_memory=False, sep=sep)
        logger.info(f"Loaded CSV: {df.shape[0]} rows, {df.shape[1]} columns")
    elif ext in [".xls", ".xlsx"]:
        df = pd.read_excel(source, engine="openpyxl")
        logger.info(f"Loaded Excel: {df.shape[0]} rows, {df.shape[1]} columns")
    else:
        raise ValueError(f"Unsupported file type: {ext}. Supported: CSV, TSV, XLS, XLSX, or gsheet:<id>:<range>")
    
    if df.shape[0] > max_rows:
        logger.warning(f"Truncating to {max_rows} rows")
        df = df.head(max_rows)
    
    return df


# =============================================================================
# OpenStreetMap Nominatim Geocoding
# =============================================================================

def nominatim_geocode_one(address: str, user_agent: str = "ai-business-analyst", timeout: int = 10) -> Optional[Dict[str, Any]]:
    """
    Geocode a single address using OpenStreetMap Nominatim API.
    
    Args:
        address: The address string to geocode
        user_agent: User-Agent header (required by Nominatim policy)
        timeout: Request timeout in seconds
    
    Returns:
        Dict with lat, lon, display_name or None if failed
    """
    base_url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": address,
        "format": "jsonv2",
        "limit": 1,
        "addressdetails": 0
    }
    headers = {"User-Agent": user_agent}
    
    try:
        response = requests.get(base_url, params=params, headers=headers, timeout=timeout)
        response.raise_for_status()
        results = response.json()
        
        if results:
            res = results[0]
            return {
                "lat": float(res["lat"]),
                "lon": float(res["lon"]),
                "display_name": res.get("display_name", "")
            }
    except requests.exceptions.Timeout:
        logger.warning(f"Geocoding timeout for: {address}")
    except requests.exceptions.RequestException as e:
        logger.warning(f"Geocoding error for '{address}': {e}")
    except (KeyError, ValueError, json.JSONDecodeError) as e:
        logger.warning(f"Geocoding parse error for '{address}': {e}")
    
    return None


def geocode_addresses_if_present(
    df: pd.DataFrame, 
    colname: str, 
    out_dir: str = ".", 
    sample_limit: int = 200,
    rate_limit_delay: float = 1.0
) -> pd.DataFrame:
    """
    Geocode addresses in a DataFrame column using OpenStreetMap Nominatim.
    
    Args:
        df: Input DataFrame
        colname: Name of the column containing addresses
        out_dir: Output directory for geocode cache
        sample_limit: Maximum unique addresses to geocode
        rate_limit_delay: Delay between API calls (Nominatim policy: 1 req/sec)
    
    Returns:
        DataFrame with added <colname>_lat and <colname>_lon columns
    """
    from tqdm import tqdm
    
    if colname not in df.columns:
        raise ValueError(f"Geo column '{colname}' not found in data. Available: {df.columns.tolist()}")
    
    # Get unique addresses
    addresses = df[colname].dropna().astype(str).unique()[:sample_limit]
    logger.info(f"Geocoding {len(addresses)} unique addresses (limit: {sample_limit})")
    
    # Check for existing cache
    cache_path = os.path.join(out_dir, "geocode_cache.json")
    cache = {}
    if os.path.exists(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                cache = json.load(f)
            logger.info(f"Loaded {len(cache)} cached geocode results")
        except Exception:
            cache = {}
    
    # Geocode with progress bar
    for addr in tqdm(addresses, desc="Geocoding", unit="addr"):
        if addr not in cache:
            result = nominatim_geocode_one(addr)
            cache[addr] = result
            time.sleep(rate_limit_delay)  # Respect Nominatim usage policy
    
    # Apply to DataFrame
    df = df.copy()
    lats = []
    lons = []
    for val in df[colname].astype(str).fillna(""):
        result = cache.get(val)
        lats.append(result["lat"] if result else None)
        lons.append(result["lon"] if result else None)
    
    df[f"{colname}_lat"] = lats
    df[f"{colname}_lon"] = lons
    
    # Save cache
    try:
        os.makedirs(out_dir, exist_ok=True)
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved geocode cache to {cache_path}")
    except Exception as e:
        logger.warning(f"Could not save geocode cache: {e}")
    
    geocoded_count = df[f"{colname}_lat"].notna().sum()
    logger.info(f"Successfully geocoded {geocoded_count}/{len(df)} rows")
    
    return df


# =============================================================================
# Data Inspection Helpers
# =============================================================================

def get_data_overview(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Get a quick overview of the DataFrame structure.
    
    Returns:
        Dict with shape, dtypes, missing counts, memory usage
    """
    return {
        "rows": df.shape[0],
        "columns": df.shape[1],
        "column_names": df.columns.tolist(),
        "dtypes": df.dtypes.astype(str).to_dict(),
        "missing_counts": df.isna().sum().to_dict(),
        "missing_pct": (df.isna().mean() * 100).round(2).to_dict(),
        "memory_mb": round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2)
    }


def detect_column_types(df: pd.DataFrame) -> Dict[str, list]:
    """
    Categorize columns by their data type.
    
    Returns:
        Dict with lists of column names by category
    """
    import numpy as np
    
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    datetime_cols = df.select_dtypes(include=["datetime", "datetime64"]).columns.tolist()
    categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    boolean_cols = df.select_dtypes(include=["bool"]).columns.tolist()
    
    # Try to detect datetime columns that are stored as strings
    potential_datetime = []
    for col in categorical_cols:
        try:
            sample = df[col].dropna().head(100)
            pd.to_datetime(sample)
            potential_datetime.append(col)
        except Exception:
            pass
    
    return {
        "numeric": numeric_cols,
        "datetime": datetime_cols,
        "categorical": categorical_cols,
        "boolean": boolean_cols,
        "potential_datetime": potential_datetime
    }
