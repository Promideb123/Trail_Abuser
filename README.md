# Abuser Detection Project

## Overview
Automated bandwidth abuse detection system for ISP client data.

## Tier Configuration

| Tier | BW Range | Package Value | Normal Threshold | FUP Threshold | Termination Threshold |
|------|----------|---------------|-----------------|---------------|---------------------|
| 1 | 1-20 Mb | 500-650 | 800 GB | 1 TB | 1 TB |
| 2 | 21-40 Mb | 651-1000 | 1.2 TB | 2 TB | 4 TB |
| 3 | 41-300 Mb | 1001-5000 | 2.5 TB | 3 TB | 5 TB |

## Structure
```
abuse_detector/
├── tier_config.py    # Tier definitions and thresholds
├── detector.py       # Abuse detection engine
├── data_loader.py    # Excel/CSV data loading
├── main.py          # Entry point
└── README.md
```

## Usage
```bash
pip install pandas openpyxl
python main.py
```

## Output
- Full abuse report with all client classifications
- Priority abuser list (immediate action required)