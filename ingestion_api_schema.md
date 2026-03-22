# Data Ingestion Schema: Ingot Scanner

This document serves as the formal specification for the downstream software team responsible for ingesting, parsing, and persisting the scanned ingot data into the master database (e.g., SAP, Oracle ERP, or a custom RDBMS).

## File Generation Protocol

- **Drop Location**: Files are saved directly to the root directory where `ingotscanner.py` is executed.
- **Format**: `.json`
- **Naming Convention**: `YYYY-MM-DD_HH-MM-SS - [CONTAINER_ID] - [8-CHAR-UUID].json`
  - *Example*: `2026-03-22_16-24-07 - TCLU5437820 - 12d0481a.json`
- **Immutability**: Once a file is written to the disk, the scanner application will *never* attempt to open, edit, or append to it again. The ingestion service can cleanly `mv` (move) or delete the file once processed without locking fears.

---

## JSON Payload Specification

Below is an example of a simulated 5-ingot batch payload, alongside the explicit data typing rules for each key.

```json
{
    "timestamp": "2026-03-22T17:03:41.285810",
    "scan_start": "2026-03-22T17:03:41.050682",
    "scan_end": "2026-03-22T17:03:41.285810",
    "container": "TCLU5437820",
    "total_barcodes": 5,
    "barcodes": [
        "INGOT_SWARM_2_0",
        "INGOT_SWARM_2_1",
        "INGOT_SWARM_2_2",
        "INGOT_SWARM_2_3",
        "INGOT_SWARM_2_4"
    ]
}
```

### Key Dictionary

| Key | Type | Description |
| :--- | :--- | :--- |
| `timestamp` | `string(ISO-8601)` | The exact microsecond the payload was converted to JSON and written to the hard drive. Acts as the `created_at` formal record. |
| `scan_start` | `string(ISO-8601)`| The exact microsecond the operator first validated the container ID and the system authorized them to begin scanning ingots. |
| `scan_end` | `string(ISO-8601)` | The exact microsecond the operator pressed "1. YES" on the Summary confirmation screen, concluding the batch. |
| `container` | `string` | The ISO 6346 compliant shipping identifier. Will *always* be exactly 11 characters (4 letters, 6 serial digits, 1 checksum digit) and mathematically verified. |
| `total_barcodes` | `integer` | Pre-calculated length of the `barcodes` array. Useful for rapid validation checks upon ingestion. |
| `barcodes` | `array[string]` | A one-dimensional array containing all successfully recorded items. **Guaranteed to contain zero duplicates**, as the Python proxy hashes and explicitly rejects identical barcodes during the physical scan phase. |

---

## Ingestion Best Practices

1. **Watchdog / Polling**: The downstream ingest script should implement a directory watchdog (e.g., Python's `watchdog` library) or a 60-second CRON job to sweep the directory for `*.json`.
2. **Move, Don't Read in Place**: To prevent parsing half-written files, the ingestor should attempt to lock/move the JSON file to a `/processing/` sub-folder before parsing it. 
3. **Handle Duplicates**: Because scanners operate offline and physical errors occur, the ingestor should gracefully handle the scenario where the same barcode exists across two *different* JSON files (e.g., an operator scanned a block, canceled out violently, and scanned it again 5 minutes later under a new session).
