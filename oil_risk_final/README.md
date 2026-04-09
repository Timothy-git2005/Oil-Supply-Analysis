# Oil Supply Risk Analysis

A comprehensive framework for analyzing global oil supply disruption risk.

## Features

- **Real Data Processing**: Automatically parses EIA monthly production data
- **Data-Driven Disruptions**: Detects disruptions from actual production drops (no hardcoded events)
- **Synthetic Data Generation**: Create realistic test data for model development
- **Structural Analysis**: Supply composition and concentration risk metrics
- **Probability Modeling**: Disruption probability estimation using Poisson/MLE
- **Composite Risk Index**: Weighted combination of structural, probability, and infrastructure risk
- **Scenario Analysis**: 27 combinatorial scenarios exploring different conditions
- **Publication-Ready Visualizations**: Dashboard, time series, heatmaps

## Project Structure

```
oil_risk_analysis/
├── main.py                    # Entry point - CLI and interactive menu
├── requirements.txt           # Python dependencies
├── README.md                  # This file
│
├── data/                      # Data module
│   ├── __init__.py
│   ├── config.py              # Centralized configuration
│   ├── synthetic_generator.py # Generate synthetic test data
│   ├── real_data_generator.py # Process real EIA data
│   └── data_manager.py        # Save/load datasets with metadata
│
├── core/                      # Analysis module
│   ├── __init__.py
│   ├── structural_analysis.py # Supply composition analysis
│   ├── probability_models.py  # Disruption probability estimation
│   ├── risk_index.py          # Composite risk index calculation
│   └── scenario_builder.py    # Combinatorial scenario analysis
│
├── visualization/             # Visualization module
│   ├── __init__.py
│   └── plots.py               # RiskVisualizer class
│
├── outputs/                   # Generated outputs
│   ├── datasets/              # Saved datasets (CSV)
│   ├── metadata/              # Dataset metadata (JSON)
│   ├── scenarios/             # Scenario analysis results
│   └── plots/                 # Generated visualizations
│
└── tests/                     # Unit tests
    └── __init__.py
```

## Installation

```bash
# Clone or download the project
cd oil_risk_analysis

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Interactive Menu (Recommended)

```bash
python main.py
```

This opens an interactive menu with all options.

### Command Line

```bash
# Generate synthetic data
python main.py --generate-synthetic

# Generate from real EIA data (auto-detects disruptions)
python main.py --generate-real data/eia_monthly.csv

# Run full analysis pipeline
python main.py --full-pipeline

# Run with real data
python main.py --full-pipeline --eia-file data/eia_monthly.csv

# List available datasets
python main.py --list

# Analyze specific dataset
python main.py --analyze --dataset my_dataset
```

## Data Sources

### Real EIA Data

Download from [EIA International Energy Statistics](https://www.eia.gov/international/data/world):

1. Select: Petroleum → Production → Crude oil including lease condensate
2. Choose: Monthly data, All countries
3. Download as CSV

The generator automatically:
- Parses the EIA format
- Extracts 18 key countries (OPEC Core, Non-OPEC Stable, High Risk)
- Aggregates by supply category
- **Detects disruptions from production drops** (no hardcoded events!)

### Synthetic Data

For testing and development, generate realistic synthetic data based on:
- Historical production trends
- Seasonal demand patterns
- Stochastic disruption events
- Configurable parameters (see `data/config.py`)

## Supply Categories

| Category | Countries | Characteristics |
|----------|-----------|-----------------|
| **OPEC Core** | Saudi Arabia, UAE, Kuwait, Qatar | Stable, strategic spare capacity |
| **Non-OPEC Stable** | USA, Canada, Brazil, Norway, UK, China, Mexico, Russia | Market-driven, reliable infrastructure |
| **High Risk** | Libya, Venezuela, Nigeria, Iraq, Iran, Angola | Conflict zones, sanctions, instability |

## Risk Index Components

The composite risk index (0-100) combines:

| Component | Weight | Description |
|-----------|--------|-------------|
| Structural Risk | 40% | Supply concentration in high-risk regions |
| Probability Risk | 40% | Empirical disruption likelihood |
| Infrastructure Risk | 20% | Chokepoint vulnerability |

## Key Outputs

- **oil_supply_data.csv**: Monthly production data with disruption indicators
- **detected_disruptions.csv**: All detected disruption events with severity
- **risk_index.png**: Risk index visualization over time
- **summary_dashboard.png**: Comprehensive analysis dashboard

## Disruption Detection

Disruptions are **automatically detected** from production data when:
- Month-over-month drop > 10% AND
- Deviation from 6-month average > 15%
- OR: Drop from 12-month peak > 30%

Severity (1-10) is calculated from the magnitude of the production drop.

## License

MIT License - See LICENSE file for details.

## Authors

Oil Risk Analysis Team
