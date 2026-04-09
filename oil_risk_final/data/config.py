"""

CENTRALIZED CONFIGURATION FOR OIL SUPPLY RISK ANALYSIS

All interpretable parameters, assumptions, and constants.

"""

import numpy as np

# ==================== REPRODUCIBILITY ====================
RANDOM_SEED = 42
"""Random seed for all stochastic processes."""

# ==================== PROJECT METADATA ====================
PROJECT_NAME = "Oil Supply Risk Analysis"
VERSION = "1.0.0"
KNOWLEDGE_CUTOFF = "2023-12"
"""Model assumptions based on data through December 2023"""

# ==================== SUPPLY CATEGORIES ====================
SUPPLY_CATEGORIES = [
    'opec_core',        # Saudi Arabia, UAE, Kuwait - Geopolitically stable OPEC
    'non_opec_stable',  # US, Canada, Brazil, Norway - Market-driven, stable
    'high_risk'         # Libya, Nigeria, Venezuela, Iraq - Political/operational volatility
]

# Initial production levels (million barrels per day)
# Source: IEA Oil Market Report 2023, simplified
BASE_PRODUCTION = {
    'opec_core': 40.0,          # ~40 million bpd
    'non_opec_stable': 42.0,    # ~42 million bpd  
    'high_risk': 18.0           # ~18 million bpd
}
# Total global production: ~100 million bpd

# ==================== TREND ASSUMPTIONS ====================
# Monthly growth rates (barrels per day per month)
# Positive values = increasing production capacity
TREND_COEFFICIENTS = {
    'opec_core': 0.06,          # Slow strategic growth (OPEC quotas)
    'non_opec_stable': 0.02,    # Faster market-driven growth (US shale boom)
    'high_risk': 0.005          # Volatile, constrained growth (sanctions, conflict)
}

# ==================== SEASONALITY ====================
SEASONAL_AMPLITUDE = 2.0
"""
Peak-to-trough variation in global demand (million bpd).
Oil demand peaks in summer and winter (heating).
Source: EIA seasonal patterns 2010-2023
"""

# ==================== DISRUPTION MODELING ====================
BASE_DISRUPTION_PROB_MONTHLY = 0.05
"""
Base monthly probability of a supply disruption.
Equivalent to ~46% annual probability (1 - (1-0.05)^12)
"""

HIGH_RISK_DISRUPTION_MULTIPLIER = 0.3
"""
Multiplier for high-risk share impact on disruption probability.
Every 1% increase in high-risk share adds 0.3% to monthly disruption probability.

Example: If high_risk_share = 20%, monthly prob = 5% + (20 * 0.3%) = 11%
"""

# Disruption severity distribution
DISRUPTION_SEVERITY_PARAMS = {
    'min': 3,           # Minimum severity (1-10 scale)
    'max': 7,           # Maximum base severity
    'high_risk_boost': 3  # Additional severity points if high-risk share is high
}

# ==================== INFRASTRUCTURE (CHOKEPOINTS) ====================
# Annual probability of closure/disruption for major oil transit chokepoints
# Source: Historical closure frequency 2010-2023 (EIA, maritime insurance data)
CHOKEPOINT_PROBS = {
    'hormuz': 0.12,         # Strait of Hormuz - 21 mbpd (~21% of global supply)
    'suez': 0.08,           # Suez Canal + SUMED Pipeline - 9 mbpd
    'malacca': 0.05,        # Strait of Malacca - 16 mbpd
    'bab_el_mandeb': 0.07   # Bab el-Mandeb Strait - 6 mbpd
}

# Convert to monthly probabilities
# Formula: p_monthly = 1 - (1 - p_annual)^(1/12)
CHOKEPOINT_PROBS_MONTHLY = {
    name: 1 - (1 - p_annual) ** (1/12)
    for name, p_annual in CHOKEPOINT_PROBS.items()
}

# ==================== RISK INDEX WEIGHTS ====================
# Composite risk index = weighted sum of three components
# THESE MUST SUM TO 1.0
RISK_WEIGHTS = {
    'structural_risk': 0.40,         # Weight for supply composition risk
    'historical_probability': 0.40,   # Weight for empirical disruption likelihood
    'infrastructure_risk': 0.20       # Weight for chokepoint vulnerability
}

# Validate weights sum to 1.0
assert abs(sum(RISK_WEIGHTS.values()) - 1.0) < 0.001, \
    f"Risk weights must sum to 1.0, got {sum(RISK_WEIGHTS.values())}"

# ==================== RISK REGIME THRESHOLDS ====================
# Thresholds for categorizing structural risk regimes
STRUCTURAL_RISK_THRESHOLDS = {
    'low': 15.0,        # <15% from high-risk regions = LOW risk
    'moderate': 20.0    # 15-20% = MODERATE, >20% = HIGH risk
}

# ==================== SCENARIO FRAMEWORK ====================
# Factors for combinatorial scenario analysis
SCENARIO_FACTORS = {
    'disruption_level': ['none', 'moderate', 'severe'],
    'opec_response': ['cut', 'maintain', 'increase'],
    'seasonal_demand': ['low', 'normal', 'high']
}

# Total scenarios = 3 × 3 × 3 = 27 combinations

# ==================== MACHINE LEARNING CONFIG ====================
# For unsupervised regime detection
REGIME_CLUSTERS = 3
"""Number of clusters for regime detection: Stable, Stressed, Crisis"""

# Bayesian prior for disruption probability calibration
BAYESIAN_PRIOR_ALPHA = 2
"""Prior 'successes' (disruptions) for Beta distribution"""

BAYESIAN_PRIOR_BETA = 8
"""Prior 'failures' (no disruptions) for Beta distribution"""
# Prior mean = alpha/(alpha+beta) = 2/10 = 20% disruption probability

# ==================== VISUALIZATION DEFAULTS ====================
PLOT_STYLE = 'seaborn-v0_8-darkgrid'
"""Matplotlib style for academic publications"""

FIGURE_DPI = 300
"""Resolution for saved figures (300 DPI for journals)"""

COLOR_PALETTE = {
    'opec_core': '#2E86AB',      # Blue
    'non_opec_stable': '#A23B72', # Purple
    'high_risk': '#F18F01',       # Orange
    'total': '#000000',           # Black
    'disruption': '#C73E1D'       # Red
}

# ==================== OUTPUT PATHS ====================
OUTPUT_DIR = 'outputs'
DATA_DIR = 'data'
SYNTHETIC_DATA_SUBDIR = 'synthetic'
REAL_DATA_SUBDIR = 'real'

# ==================== VALIDATION TOLERANCES ====================
SHARE_SUM_TOLERANCE = 0.01
"""Maximum allowed deviation from sum=1.0 for supply shares"""

MIN_PRODUCTION = 0.0
"""Minimum allowed production (million bpd)"""

MAX_PRODUCTION = 150.0
"""Maximum plausible total production (sanity check)"""


# ==================== HELPER FUNCTIONS ====================
def get_total_base_production():
    """Calculate total base production across all categories."""
    return sum(BASE_PRODUCTION.values())

def get_scenario_count():
    """Calculate total number of scenario combinations."""
    count = 1
    for factor_values in SCENARIO_FACTORS.values():
        count *= len(factor_values)
    return count

def print_config_summary():
    """Print a human-readable summary of key configuration parameters."""
    print("=" * 70)
    print(f"{PROJECT_NAME} v{VERSION}")
    print("=" * 70)
    print(f"\nSupply Categories: {', '.join(SUPPLY_CATEGORIES)}")
    print(f"Total Base Production: {get_total_base_production():.1f} million bpd")
    print(f"\nBase Disruption Probability: {BASE_DISRUPTION_PROB_MONTHLY:.1%} per month")
    print(f"Chokepoints Modeled: {', '.join(CHOKEPOINT_PROBS.keys())}")
    print(f"\nRisk Index Weights:")
    for component, weight in RISK_WEIGHTS.items():
        print(f"  - {component}: {weight:.0%}")
    print(f"\nScenario Space: {get_scenario_count()} combinations")
    print(f"Random Seed: {RANDOM_SEED} (reproducible)")
    print("=" * 70)


if __name__ == "__main__":
    # Test configuration validity when run directly
    print_config_summary()
    
    # Run validation checks
    print("\n🔍 Validation Checks:")
    
    # Check 1: Weights sum to 1.0
    weight_sum = sum(RISK_WEIGHTS.values())
    if abs(weight_sum - 1.0) < 0.001:
        print("  ✅ Risk weights sum to 1.0")
    else:
        print(f"  ❌ Risk weights sum to {weight_sum}, should be 1.0")
    
    # Check 2: Production values are positive
    if all(v > 0 for v in BASE_PRODUCTION.values()):
        print("  ✅ All base production values are positive")
    else:
        print("  ❌ Some base production values are non-positive")
    
    # Check 3: Probability values in [0, 1]
    all_probs_valid = (
        0 <= BASE_DISRUPTION_PROB_MONTHLY <= 1 and
        all(0 <= p <= 1 for p in CHOKEPOINT_PROBS.values())
    )
    if all_probs_valid:
        print("  ✅ All probability values in valid range [0, 1]")
    else:
        print("  ❌ Some probability values outside [0, 1]")
    
    print("\n✅ Configuration loaded successfully!")