"""
Storage Module - Ingot Scanner (Industrial Standard)
--------------------------------------------------
Handles the persistence of scan session data to the local filesystem using 
standardized JSON files. 

Naming Convention: "YYYY-MM-DD_HH-MM-SS - [CONTAINER].json"
Purpose: To ensure every batch is auditable and uniquely identified by both 
time and the physical asset being scanned.
"""

import json
import uuid
import logging
from datetime import datetime
from config import TIMESTAMP_FORMAT
from notifier import send_csv_email

logger = logging.getLogger("IngotServer")

def save_scan_results(container, barcodes, start_time, end_time):
    """
    Serializes a completed scan batch to a local JSON file.
    
    Args:
        container (str): The validated ISO 6346 container number.
        barcodes (list): The list of uniquely scanned barcodes.
        start_time (datetime): When the batch physically began scanning.
        end_time (datetime): When the batch was completed.
        
    Returns:
        None
    """
    if not barcodes:
        # Prevent cluttering the disk with empty sessions
        return
        
    # Generate the standardized filename with a unique UUID suffix
    timestamp_str = datetime.now().strftime(TIMESTAMP_FORMAT)
    # Sanitize container ID for use in filesystem paths
    safe_container = "".join(c for c in container if c.isalnum() or c in " -_")
    unique_suffix = str(uuid.uuid4())[:8]  # Short 8-char UUID is sufficient for local uniqueness
    json_filename = f"{timestamp_str} - {safe_container} - {unique_suffix}.json"
    
    # Structure the payload for the business data layer
    data = {
        "timestamp": datetime.now().isoformat(),  # Time the file was actually saved
        "scan_start": start_time.isoformat() if start_time else None,
        "scan_end": end_time.isoformat() if end_time else None,
        "container": container.upper(),
        "total_barcodes": len(barcodes),
        "barcodes": barcodes
    }
    
    try:
        # Write to disk with indentation for human readability (future-proofing)
        with open(json_filename, mode='w', encoding='utf-8') as json_file:
            json.dump(data, json_file, indent=4)
        # Log success
        logger.info(f"DATA PERSISTED: {json_filename}")
        
        # Immediately generate the CSV attachment and email it to the configured recipient
        send_csv_email(data)
        
    except Exception as e:
        # Critical failure: session data must be manually recovered from logs if this fails
        logger.error(f"DATA PERSISTENCE FAILURE: {e}")
