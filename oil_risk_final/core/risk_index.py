"""
core/risk_index.py

COMPOSITE RISK INDEX CALCULATOR

Combines multiple risk dimensions into a single interpretable score (0-100).

Risk Components (from config.RISK_WEIGHTS):
1. Structural Risk (40%): Supply composition vulnerability
2. Historical Probability (40%): Empirical disruption likelihood
3. Infrastructure Risk (20%): Chokepoint vulnerability

Mathematical Foundation:
Composite Risk = w₁×Structural + w₂×Probability + w₃×Infrastructure

Where weights sum to 1.0 and are defined in config.py

Author: Oil Risk Analysis Team
"""

import pandas as pd
import numpy as np
import sys
import os

# Add parent directory for imports

from data import config
from core.structural_analysis import StructuralAnalyzer
from core.probability_models import ProbabilityModeler


class RiskIndexCalculator:
    """
    Calculate composite risk index combining multiple risk dimensions.
    
    This module integrates:
    - Structural analysis (supply composition)
    - Probability models (disruption likelihood)
    - Infrastructure status (chokepoint vulnerabilities)
    
    Into a single, interpretable risk score (0-100 scale).
    
    Mathematical Approach:
    Risk Index = Σ(weight_i × normalized_component_i)
    
    Where normalization ensures all components are on 0-100 scale.
    """
    
    def __init__(self, data):
        """
        Initialize risk index calculator.
        
        Args:
            data: DataFrame with all required columns:
                - Production and shares (for structural analysis)
                - Disruption indicators (for probability models)
                - Infrastructure status (for chokepoint risk)
        """
        self.data = data
        
        # Initialize component analyzers
        self.structural_analyzer = StructuralAnalyzer(data)
        self.probability_modeler = ProbabilityModeler(data)
        
        print("=" * 70)
        print("RISK INDEX CALCULATOR INITIALIZED")
        print("=" * 70)
        print(f"Data period: {len(data)} observations")
        print(f"\nRisk Weights (from config):")
        for component, weight in config.RISK_WEIGHTS.items():
            print(f"  {component}: {weight:.0%}")
        print("=" * 70)
    
    def calculate_structural_risk_component(self):
        """
        Calculate structural risk component (0-100 scale).
        
        Returns:
            pandas Series: Structural risk scores for each period
        
        FORMULA:
        Structural Risk = high_risk_share × 100
        
        WHY:
        - 0%: No supply from high-risk regions (lowest risk)
        - 20%: 20% from high-risk regions (moderate risk)
        - 50%: 50% from high-risk regions (extreme risk)
        
        Already on 0-100 scale, no normalization needed.
        
        CONFIG PARAMETER:
        - Uses high_risk_share from data
        """
        print("\n📊 CALCULATING STRUCTURAL RISK COMPONENT")
        print("-" * 70)
        
        # FORMULA: Simply the high-risk share as percentage
        structural_risk = self.data['high_risk_share'] * 100
        
        # Statistics
        mean_risk = structural_risk.mean()
        current_risk = structural_risk.iloc[-1]
        
        print(f"Structural Risk Component:")
        print(f"  Current: {current_risk:.1f}")
        print(f"  Mean: {mean_risk:.1f}")
        print(f"  Range: [{structural_risk.min():.1f}, {structural_risk.max():.1f}]")
        print(f"  Weight in composite: {config.RISK_WEIGHTS['structural_risk']:.0%}")
        
        return structural_risk
    
    def calculate_probability_risk_component(self):
        """
        Calculate probability risk component (0-100 scale).
        
        Returns:
            pandas Series: Probability risk scores for each period
        
        APPROACH:
        Use time-varying disruption probability based on supply structure.
        
        FORMULA:
        λ(t) = BASE + MULTIPLIER × high_risk_share(t)
        Probability Risk = λ(t) × 100 / MAX_LAMBDA
        
        WHERE:
        - MAX_LAMBDA = BASE + MULTIPLIER × 1.0 (worst case: 100% from high-risk)
        - This normalizes to 0-100 scale
        
        CONFIG PARAMETERS:
        - config.BASE_DISRUPTION_PROB_MONTHLY
        - config.HIGH_RISK_DISRUPTION_MULTIPLIER
        """
        print("\n📈 CALCULATING PROBABILITY RISK COMPONENT")
        print("-" * 70)
        
        # Calculate time-varying λ
        # FORMULA: λ(t) = BASE + MULTIPLIER × high_risk_share(t)
        lambda_t = (
            config.BASE_DISRUPTION_PROB_MONTHLY +
            config.HIGH_RISK_DISRUPTION_MULTIPLIER * self.data['high_risk_share']
        )
        
        # Normalize to 0-100 scale
        # Maximum possible λ (if high_risk_share = 1.0)
        max_lambda = (
            config.BASE_DISRUPTION_PROB_MONTHLY +
            config.HIGH_RISK_DISRUPTION_MULTIPLIER * 1.0
        )
        
        # Scale to 0-100
        probability_risk = (lambda_t / max_lambda) * 100
        
        # Statistics
        mean_risk = probability_risk.mean()
        current_risk = probability_risk.iloc[-1]
        
        print(f"Probability Risk Component:")
        print(f"  Based on time-varying λ(t)")
        print(f"  Current λ: {lambda_t.iloc[-1]:.4f} per month")
        print(f"  Current risk score: {current_risk:.1f}/100")
        print(f"  Mean risk score: {mean_risk:.1f}/100")
        print(f"  Range: [{probability_risk.min():.1f}, {probability_risk.max():.1f}]")
        print(f"  Weight in composite: {config.RISK_WEIGHTS['historical_probability']:.0%}")
        
        return probability_risk
    
    def calculate_infrastructure_risk_component(self):
        """
        Calculate infrastructure risk component (0-100 scale).
        
        Returns:
            pandas Series: Infrastructure risk scores for each period
        
        APPROACH:
        Measure exposure to chokepoint disruptions.
        
        FORMULA:
        Infrastructure Risk = (Active disruptions / Total chokepoints) × 100
        
        INTERPRETATION:
        - 0: No chokepoints disrupted (lowest risk)
        - 50: Half of chokepoints disrupted (high risk)
        - 100: All chokepoints disrupted (extreme risk)
        
        DATA REQUIREMENTS:
        Columns like: hormuz_disruption, suez_disruption, etc.
        """
        print("\n🌊 CALCULATING INFRASTRUCTURE RISK COMPONENT")
        print("-" * 70)
        
        # Identify chokepoint columns
        chokepoint_cols = [
            f'{name}_disruption' 
            for name in config.CHOKEPOINT_PROBS.keys()
            if f'{name}_disruption' in self.data.columns
        ]
        
        if not chokepoint_cols:
            print("⚠️  No chokepoint disruption columns found in data")
            print("   Returning zero risk (no infrastructure vulnerability)")
            return pd.Series(0, index=self.data.index)
        
        print(f"Chokepoints monitored: {len(chokepoint_cols)}")
        for col in chokepoint_cols:
            n_disruptions = self.data[col].sum()
            print(f"  {col.replace('_disruption', '')}: {n_disruptions} disruptions")
        
        # Count simultaneous disruptions
        # FORMULA: Sum of active disruptions / Total chokepoints
        active_disruptions = self.data[chokepoint_cols].sum(axis=1)
        n_chokepoints = len(chokepoint_cols)
        
        # Normalize to 0-100 scale
        infrastructure_risk = (active_disruptions / n_chokepoints) * 100
        
        # Statistics
        mean_risk = infrastructure_risk.mean()
        current_risk = infrastructure_risk.iloc[-1]
        max_simultaneous = active_disruptions.max()
        
        print(f"\nInfrastructure Risk Component:")
        print(f"  Current: {current_risk:.1f}/100")
        print(f"  Mean: {mean_risk:.1f}/100")
        print(f"  Max simultaneous disruptions: {int(max_simultaneous)}")
        print(f"  Weight in composite: {config.RISK_WEIGHTS['infrastructure_risk']:.0%}")
        
        return infrastructure_risk
    
    def calculate_composite_risk_index(self):
        """
        Calculate composite risk index (0-100 scale).
        
        Returns:
            pandas Series: Composite risk index for each period
        
        MATHEMATICAL FORMULA:
        Composite Risk = w₁×S + w₂×P + w₃×I
        
        WHERE:
        - S = Structural risk component (0-100)
        - P = Probability risk component (0-100)
        - I = Infrastructure risk component (0-100)
        - w₁, w₂, w₃ = Weights from config.RISK_WEIGHTS (sum to 1.0)
        
        INTERPRETATION:
        - 0-20: Low risk (stable supply, few disruptions)
        - 20-40: Moderate risk (some vulnerabilities)
        - 40-60: Elevated risk (multiple risk factors)
        - 60-80: High risk (significant vulnerabilities)
        - 80-100: Extreme risk (critical vulnerabilities)
        
        CONFIG PARAMETERS:
        All weights from config.RISK_WEIGHTS
        """
        print("\n" + "=" * 70)
        print("CALCULATING COMPOSITE RISK INDEX")
        print("=" * 70)
        
        # Calculate individual components
        structural = self.calculate_structural_risk_component()
        probability = self.calculate_probability_risk_component()
        infrastructure = self.calculate_infrastructure_risk_component()
        
        # Apply weights from config
        # FORMULA: Weighted sum
        composite_risk = (
            config.RISK_WEIGHTS['structural_risk'] * structural +
            config.RISK_WEIGHTS['historical_probability'] * probability +
            config.RISK_WEIGHTS['infrastructure_risk'] * infrastructure
        )
        
        print("\n" + "=" * 70)
        print("COMPOSITE RISK INDEX RESULTS")
        print("=" * 70)
        
        # Overall statistics
        current = composite_risk.iloc[-1]
        mean = composite_risk.mean()
        std = composite_risk.std()
        min_val = composite_risk.min()
        max_val = composite_risk.max()
        
        print(f"\nComposite Risk Index Statistics:")
        print(f"  Current: {current:.1f}/100")
        print(f"  Mean: {mean:.1f}/100")
        print(f"  Std Dev: {std:.1f}")
        print(f"  Range: [{min_val:.1f}, {max_val:.1f}]")
        
        # Classify current risk
        risk_category = self._classify_risk_level(current)
        print(f"\nCurrent Risk Category: {risk_category}")
        
        # Component breakdown for current period
        print(f"\nCurrent Period Breakdown:")
        print(f"  Structural ({config.RISK_WEIGHTS['structural_risk']:.0%}): "
              f"{structural.iloc[-1]:.1f} → {structural.iloc[-1] * config.RISK_WEIGHTS['structural_risk']:.1f}")
        print(f"  Probability ({config.RISK_WEIGHTS['historical_probability']:.0%}): "
              f"{probability.iloc[-1]:.1f} → {probability.iloc[-1] * config.RISK_WEIGHTS['historical_probability']:.1f}")
        print(f"  Infrastructure ({config.RISK_WEIGHTS['infrastructure_risk']:.0%}): "
              f"{infrastructure.iloc[-1]:.1f} → {infrastructure.iloc[-1] * config.RISK_WEIGHTS['infrastructure_risk']:.1f}")
        print(f"  {'='*35}")
        print(f"  Composite: {current:.1f}")
        
        return composite_risk
    
    def _classify_risk_level(self, risk_score):
        """
        Classify risk score into categorical level.
        
        Args:
            risk_score: Numeric risk score (0-100)
        
        Returns:
            str: Risk category
        """
        if risk_score < 20:
            return "LOW (0-20)"
        elif risk_score < 40:
            return "MODERATE (20-40)"
        elif risk_score < 60:
            return "ELEVATED (40-60)"
        elif risk_score < 80:
            return "HIGH (60-80)"
        else:
            return "EXTREME (80-100)"
    
    def analyze_risk_drivers(self):
        """
        Identify which components are driving overall risk.
        
        Returns:
            dict: Analysis of risk drivers
        
        PURPOSE:
        Answer: "Why is risk high/low? Which component matters most?"
        
        APPROACH:
        Calculate contribution of each component to current risk.
        """
        print("\n🔍 ANALYZING RISK DRIVERS")
        print("-" * 70)
        
        # Calculate components
        structural = self.calculate_structural_risk_component()
        probability = self.calculate_probability_risk_component()
        infrastructure = self.calculate_infrastructure_risk_component()
        
        # Current values
        current_structural = structural.iloc[-1]
        current_probability = probability.iloc[-1]
        current_infrastructure = infrastructure.iloc[-1]
        
        # Weighted contributions
        contrib_structural = current_structural * config.RISK_WEIGHTS['structural_risk']
        contrib_probability = current_probability * config.RISK_WEIGHTS['historical_probability']
        contrib_infrastructure = current_infrastructure * config.RISK_WEIGHTS['infrastructure_risk']
        
        total = contrib_structural + contrib_probability + contrib_infrastructure
        
        # Calculate percentages of total risk
        pct_structural = contrib_structural / total * 100
        pct_probability = contrib_probability / total * 100
        pct_infrastructure = contrib_infrastructure / total * 100
        
        print(f"Risk Driver Analysis (Current Period):")
        print(f"\n{'Component':<20} {'Raw Score':<12} {'Weighted':<12} {'% of Total':<12}")
        print("-" * 70)
        print(f"{'Structural':<20} {current_structural:<12.1f} {contrib_structural:<12.1f} {pct_structural:<12.1f}%")
        print(f"{'Probability':<20} {current_probability:<12.1f} {contrib_probability:<12.1f} {pct_probability:<12.1f}%")
        print(f"{'Infrastructure':<20} {current_infrastructure:<12.1f} {contrib_infrastructure:<12.1f} {pct_infrastructure:<12.1f}%")
        print("-" * 70)
        print(f"{'TOTAL':<20} {'':<12} {total:<12.1f} {100:<12.1f}%")
        
        # Identify primary driver
        contributions = {
            'structural': pct_structural,
            'probability': pct_probability,
            'infrastructure': pct_infrastructure
        }
        primary_driver = max(contributions, key=contributions.get)
        
        print(f"\nPrimary Risk Driver: {primary_driver.upper()} ({contributions[primary_driver]:.1f}% of total)")
        
        return {
            'structural': {
                'raw_score': current_structural,
                'weighted': contrib_structural,
                'percent_of_total': pct_structural
            },
            'probability': {
                'raw_score': current_probability,
                'weighted': contrib_probability,
                'percent_of_total': pct_probability
            },
            'infrastructure': {
                'raw_score': current_infrastructure,
                'weighted': contrib_infrastructure,
                'percent_of_total': pct_infrastructure
            },
            'primary_driver': primary_driver,
            'total_risk': total
        }
    
    def generate_report(self):
        """
        Generate comprehensive risk index report.
        
        Returns:
            dict: Complete risk analysis
        """
        print("\n" + "=" * 70)
        print("COMPOSITE RISK INDEX REPORT")
        print("=" * 70)
        
        # Calculate composite index
        composite_risk = self.calculate_composite_risk_index()
        
        # Analyze drivers
        drivers = self.analyze_risk_drivers()
        
        # Compile report
        report = {
            'composite_risk_index': {
                'current': composite_risk.iloc[-1],
                'mean': composite_risk.mean(),
                'std': composite_risk.std(),
                'min': composite_risk.min(),
                'max': composite_risk.max(),
                'category': self._classify_risk_level(composite_risk.iloc[-1])
            },
            'risk_drivers': drivers,
            'time_series': composite_risk,
            'config_weights': config.RISK_WEIGHTS,
            'data_period': {
                'start': str(self.data.index[0]),
                'end': str(self.data.index[-1]),
                'n_periods': len(self.data)
            }
        }
        
        print("\n" + "=" * 70)
        print("REPORT COMPLETE")
        print("=" * 70)
        
        return report


def test_risk_index():
    """
    Test risk index calculator with loaded data.
    """
    print("=" * 70)
    print("TESTING RISK INDEX CALCULATOR")
    print("=" * 70)
    
    # Import data manager
    sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
    from data.data_manager import DataManager
    
    # Load data
    manager = DataManager()
    
    try:
        data, metadata = manager.load_dataset()
        print(f"✅ Loaded dataset: {metadata['dataset_info']['name']}")
    except:
        print("No existing dataset. Generating test data...")
        from data.synthetic_generator import SyntheticDataGenerator
        
        generator = SyntheticDataGenerator(start_date='2010-01-01', end_date='2025-01-01')
        data = generator.generate_full_dataset()
        manager.save_dataset(data, name="risk_index_test", description="Test for risk index")
    
    # Calculate risk index
    calculator = RiskIndexCalculator(data)
    report = calculator.generate_report()
    
    print("\n✅ Risk Index Test Complete!")
    print(f"Current Composite Risk: {report['composite_risk_index']['current']:.1f}/100")
    print(f"Risk Category: {report['composite_risk_index']['category']}")
    
    return calculator, report


if __name__ == "__main__":
    # Run test when executed directly
    calculator, report = test_risk_index()