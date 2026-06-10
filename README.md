# MSL Classification

Electronics component Moisture Sensitivity Level (MSL) classifier per IPC/JEDEC J-STD-020.

## Overview

Tool for classifying SMD electronic components by MSL level based on package type patterns, with verified datasheet research results.

- **Classifier** - Assigns MSL 1/3/4 based on part number patterns
- **Active Component Filter** - Identifies real components vs. footprint patterns
- **Datasheet Scraper** - Fetches datasheet URLs from distributor sites
- **Verified Results** - 283 components verified against datasheets

## Quick Start

```bash
pip install pyodbc requests beautifulsoup4 cloudscraper

# Configure
export MSL_SERVER="localhost\SQLEXPRESS"
export MSL_DATABASE="YourDatabase"

# Run classifier
python python/msl_classifier.py

# Run active component filter
python python/msl_active_classifier.py
```

## MSL Rules (IPC/JEDEC J-STD-020)

| Package Type | Typical MSL | Examples |
|-------------|-------------|----------|
| Passives (R, C, L, ferrites) | MSL 1 | 0402, 0603, 0805, MLCC |
| Small discretes (diodes, transistors) | MSL 1 | SOT-23, SOD-323, SMA |
| ICs - plastic packages | MSL 3 | SOIC, TSSOP, QFP, QFN, BGA |
| Large BGAs, FPGAs | MSL 4 | >300 pin BGAs |
| Connectors, oscillators | MSL 1 | Hermetic packages |

## Files

| File | Description |
|------|-------------|
| `python/msl_classifier.py` | Main classifier - pattern-based MSL assignment |
| `python/msl_active_classifier.py` | Filters real components vs. footprints |
| `python/msl_verified_results.py` | Datasheet-verified MSL results |
| `python/msl_datasheet_scraper.py` | Scrapes datasheets from DigiKey/Mouser/LCSC |
| `python/msl_add_datasheet_urls.py` | Adds datasheet URLs to results |
| `python/sql/msl_deployment_template.sql` | SQL deployment template |

## Configuration

All via environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `MSL_SERVER` | `localhost\SQLEXPRESS` | SQL Server instance |
| `MSL_DATABASE` | `YourDatabase` | Database name |
| `MSL_OUTPUT_DIR` | `./output` | Output directory for reports |
