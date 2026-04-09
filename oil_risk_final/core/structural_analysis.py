"""
core/structural_analysis.py

STRUCTURAL RISK ANALYSIS MODULE

Analyzes the COMPOSITION of oil supply to understand inherent vulnerabilities.

Key Question: "What percentage of oil comes from high-risk regions?"

Mathematical Foundation:
- Supply shares: share_i = production_i / total_production
- Risk regimes: Classification based on config.STRUCTURAL_RISK_THRESHOLDS
- Trend analysis: Simple linear regression

This module uses BASIC STATISTICS only (means, percentages, linear trends).
Advanced probability models are in probability_models.py.

Author: Oil Risk Analysis Team
"""

import pandas as pd
import numpy as np
from datetime import datetime
import sys
import os


# Add parent directory for config import

from data import config


class StructuralAnalyzer:
    """
    Analyzes the structural composition of oil supply.
    
    This module focuses on WHERE oil comes from, not how likely disruptions are.
    
    Key Metrics:
    1. Supply shares (percentage from each category)
    2. Risk regimes (LOW/MODERATE/HIGH based on high-risk share)
    3. Composition trends (how shares change over time)
    4. Structural risk index (simple 0-100 scale)
    
    Mathematical Approach:
    - Descriptive statistics (no probability distributions yet)
    - Threshold-based classification (config.STRUCTURAL_RISK_THRESHOLDS)
    - Linear trend estimation (numpy polyfit)
    """
    
    def __init__(self, production_data):
        """
        Initialize analyzer with production data.
        
        Args:
            production_data: DataFrame with columns:
                - opec_core, non_opec_stable, high_risk (production in mbpd)
                - total_production (sum of categories)
                - *_share columns (percentage of total)
        
        WHY REQUIRE SHARES:
        We care about RELATIVE composition, not absolute levels.
        18 mbpd high-risk is 20% at 90 mbpd total (scary)
        vs 15% at 120 mbpd total (less scary).
        """
        self.data = production_data
        self.categories = config.SUPPLY_CATEGORIES
        
        print("=" * 70)
        print("STRUCTURAL ANALYSIS INITIALIZED")
        print("=" * 70)
        print(f"Purpose: Analyze supply composition by source category")
        print(f"Data period: {len(production_data)} observations")
        print(f"Categories: {', '.join(self.categories)}")
        print("=" * 70)
        
        # Validate required columns
        self._validate_data()
    
    def _validate_data(self):
        """
        Ensure required columns exist in data.
        
        Required:
        - Production columns (opec_core, non_opec_stable, high_risk)
        - Total production
        - Share columns (*_share)
        """
        # Check production columns
        missing_prod = [cat for cat in self.categories if cat not in self.data.columns]
        if missing_prod:
            raise ValueError(f"Missing production columns: {missing_prod}")
        
        # Check total production
        if 'total_production' not in self.data.columns:
            raise ValueError("Missing 'total_production' column")
        
        # Check share columns
        share_cols = [f'{cat}_share' for cat in self.categories]
        missing_shares = [col for col in share_cols if col not in self.data.columns]
        if missing_shares:
            raise ValueError(f"Missing share columns: {missing_shares}")
        
        print(f"✅ Data validated: {len(self.data)} periods, {len(self.data.columns)} columns")
    
    def calculate_average_composition(self):
        """
        Calculate average supply shares over entire period.
        
        Returns:
            dict with average percentage from each category
        
        MATHEMATICAL FORMULA:
        avg_share_i = (1/T) * Σ(share_i,t) for t=1 to T
        
        WHERE:
        - T = total time periods
        - share_i,t = share from category i at time t
        
        INTERPRETATION:
        If avg_share_high_risk = 0.18, then on average,
        18% of global supply came from high-risk regions.
        """
        print("\n📊 CALCULATING AVERAGE COMPOSITION")
        print("-" * 70)
        
        avg_composition = {}
        
        for category in self.categories:
            share_col = f'{category}_share'
            avg_share = self.data[share_col].mean()
            avg_composition[category] = avg_share
            
            print(f"  {category.replace('_', ' ').title()}: {avg_share:.1%}")
        
        # Validation: Should sum to 100%
        total = sum(avg_composition.values())
        if abs(total - 1.0) < config.SHARE_SUM_TOLERANCE:
            print(f"✅ Composition sums to {total:.1%} (valid)")
        else:
            print(f"⚠️  Warning: Composition sums to {total:.1%} (expected 100%)")
        
        return avg_composition
    
    def identify_risk_regimes(self):
        """
        Classify each period into risk regimes based on high-risk share.
        
        Returns:
            pandas Series with regime labels ('LOW', 'MODERATE', 'HIGH')
        
        CLASSIFICATION LOGIC (from config.STRUCTURAL_RISK_THRESHOLDS):
        - LOW:      high_risk_share < 15%
        - MODERATE: 15% ≤ high_risk_share < 20%
        - HIGH:     high_risk_share ≥ 20%
        
        WHY THESE THRESHOLDS:
        Based on historical analysis:
        - <15%: Diversified supply, low structural vulnerability
        - 15-20%: Moderate concentration in risky regions
        - >20%: High concentration, systemic risk
        
        CONFIG PARAMETERS USED:
        - config.STRUCTURAL_RISK_THRESHOLDS['low'] = 15.0
        - config.STRUCTURAL_RISK_THRESHOLDS['moderate'] = 20.0
        """
        print("\n🎯 IDENTIFYING RISK REGIMES")
        print("-" * 70)
        
        high_risk_share = self.data['high_risk_share']
        
        # Get thresholds from config
        low_threshold = config.STRUCTURAL_RISK_THRESHOLDS['low'] / 100  # Convert to decimal
        moderate_threshold = config.STRUCTURAL_RISK_THRESHOLDS['moderate'] / 100
        
        print(f"Thresholds:")
        print(f"  LOW:      < {low_threshold:.0%}")
        print(f"  MODERATE: {low_threshold:.0%} - {moderate_threshold:.0%}")
        print(f"  HIGH:     ≥ {moderate_threshold:.0%}")
        
        # Classify using pd.cut
        # MATHEMATICAL CONCEPT: Discretization (continuous → categorical)
        risk_regimes = pd.cut(
            high_risk_share,
            bins=[0, low_threshold, moderate_threshold, 1.0],
            labels=['LOW', 'MODERATE', 'HIGH'],
            include_lowest=True
        )
        
        # Count periods in each regime
        regime_counts = risk_regimes.value_counts()
        
        print(f"\nRegime Distribution:")
        for regime in ['LOW', 'MODERATE', 'HIGH']:
            count = regime_counts.get(regime, 0)
            percentage = count / len(risk_regimes) * 100
            print(f"  {regime:8}: {count:3} periods ({percentage:5.1f}%)")
        
        return risk_regimes
    
    def calculate_structural_risk_index(self):
        """
        Calculate simple structural risk index (0-100 scale).
        
        Returns:
            pandas Series with risk index for each period
        
        FORMULA:
        Structural Risk Index = high_risk_share × 100
        
        WHY SO SIMPLE:
        This is just ONE component of the composite risk index.
        It captures ONLY structural vulnerability (composition).
        
        Other components (from probability_models.py, risk_index.py):
        - Historical disruption probability
        - Infrastructure vulnerability
        
        INTERPRETATION:
        - 0-15:  Low structural risk
        - 15-20: Moderate structural risk
        - 20-100: High structural risk
        
        EXAMPLE:
        If high_risk_share = 0.187, structural_risk = 18.7
        Means: 18.7% of supply from risky regions
        """
        print("\n📈 CALCULATING STRUCTURAL RISK INDEX")
        print("-" * 70)
        
        # Simple rescaling: percentage → 0-100 scale
        # MATH: Just multiplication by 100
        structural_risk = self.data['high_risk_share'] * 100
        
        # Calculate statistics
        current_risk = structural_risk.iloc[-1]
        mean_risk = structural_risk.mean()
        min_risk = structural_risk.min()
        max_risk = structural_risk.max()
        std_risk = structural_risk.std()
        
        print(f"Structural Risk Index Statistics:")
        print(f"  Current:  {current_risk:.1f}")
        print(f"  Mean:     {mean_risk:.1f}")
        print(f"  Std Dev:  {std_risk:.1f}")
        print(f"  Range:    [{min_risk:.1f}, {max_risk:.1f}]")
        
        # Assess trend
        trend_direction = self._assess_trend(structural_risk)
        print(f"  Trend:    {trend_direction}")
        
        return structural_risk
    
    def _assess_trend(self, series):
        """
        Assess trend direction using simple linear regression.
        
        Args:
            series: pandas Series (e.g., structural_risk over time)
        
        Returns:
            str: Description of trend ('Increasing', 'Decreasing', 'Stable')
        
        MATHEMATICAL METHOD: Ordinary Least Squares (OLS)
        
        MODEL: y = β₀ + β₁*t + ε
        
        WHERE:
        - y = structural risk index
        - t = time (0, 1, 2, ..., T-1)
        - β₁ = slope (rate of change per period)
        - ε = error term
        
        INTERPRETATION OF SLOPE (β₁):
        - β₁ > 0.1:  Risk increasing by 0.1+ points per period
        - β₁ < -0.1: Risk decreasing by 0.1+ points per period
        - |β₁| < 0.1: Risk is relatively stable
        
        WHY 0.1 THRESHOLD:
        If risk changes by <0.1 per month, that's <1.2 per year.
        Given typical risk ranges (15-20), this is <5% relative change.
        """
        if len(series) < 2:
            return "Insufficient data for trend"
        
        # Create time index (0, 1, 2, ..., n-1)
        t = np.arange(len(series))
        y = series.values
        
        # Fit linear model: y = β₀ + β₁*t
        # numpy.polyfit returns [β₁, β₀] for degree=1
        coefficients = np.polyfit(t, y, deg=1)
        slope = coefficients[0]  # β₁
        intercept = coefficients[1]  # β₀
        
        # Classify trend
        if slope > 0.1:
            return f"Increasing (+{slope:.2f} per period)"
        elif slope < -0.1:
            return f"Decreasing ({slope:.2f} per period)"
        else:
            return f"Stable (slope: {slope:.2f})"
    
    def analyze_composition_trends(self):
        """
        Analyze how supply composition is changing over time.
        
        Returns:
            dict with trend analysis for each category
        
        ANALYSIS:
        For each supply category, calculate:
        1. Starting share (first period)
        2. Ending share (last period)
        3. Change in percentage points
        4. Trend direction
        
        PERCENTAGE POINTS vs PERCENT CHANGE:
        
        Example: high_risk_share goes from 15% to 18%
        - Change in percentage points: +3 ppt
        - Percent change: +20% (3/15 = 0.20)
        
        We report percentage points (easier to interpret for shares).
        """
        print("\n📊 ANALYZING COMPOSITION TRENDS")
        print("-" * 70)
        
        trends = {}
        
        for category in self.categories:
            share_col = f'{category}_share'
            shares = self.data[share_col]
            
            if len(shares) < 2:
                trends[category] = {'direction': 'Insufficient data'}
                continue
            
            # Calculate start and end values (as percentages)
            start_val = shares.iloc[0] * 100
            end_val = shares.iloc[-1] * 100
            change_ppt = end_val - start_val  # Percentage point change
            
            # Determine direction
            # THRESHOLD: ±1 ppt is considered "stable"
            if change_ppt > 1:
                direction = "INCREASING"
            elif change_ppt < -1:
                direction = "DECREASING"
            else:
                direction = "STABLE"
            
            trends[category] = {
                'start_percent': start_val,
                'end_percent': end_val,
                'change_ppt': change_ppt,
                'direction': direction
            }
            
            print(f"  {category.replace('_', ' ').title()}:")
            print(f"    {start_val:.1f}% → {end_val:.1f}% ({change_ppt:+.1f} ppt)")
            print(f"    Trend: {direction}")
        
        return trends
    
    def generate_report(self):
        """
        Generate comprehensive structural analysis report.
        
        Returns:
            dict with all structural metrics and key findings
        
        REPORT STRUCTURE:
        1. Metadata (when analyzed, data period)
        2. Current composition (latest values)
        3. Average composition (over entire period)
        4. Risk regime classification
        5. Structural risk index
        6. Composition trends
        7. Key findings (interpretive summary)
        """
        print("\n" + "=" * 70)
        print("STRUCTURAL ANALYSIS REPORT")
        print("=" * 70)
        
        # Run all analyses
        avg_composition = self.calculate_average_composition()
        risk_regimes = self.identify_risk_regimes()
        structural_risk = self.calculate_structural_risk_index()
        trends = self.analyze_composition_trends()
        
        # Compile report
        report = {
            'metadata': {
                'analysis_date': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'periods_analyzed': len(self.data),
                'date_range': {
                    'start': str(self.data.index[0]),
                    'end': str(self.data.index[-1])
                }
            },
            'current_composition': {
                category: self.data[f'{category}_share'].iloc[-1] * 100
                for category in self.categories
            },
            'average_composition': {
                category: value * 100
                for category, value in avg_composition.items()
            },
            'current_risk_regime': risk_regimes.iloc[-1],
            'risk_regime_distribution': risk_regimes.value_counts().to_dict(),
            'structural_risk_index': {
                'current': structural_risk.iloc[-1],
                'mean': structural_risk.mean(),
                'std': structural_risk.std(),
                'min': structural_risk.min(),
                'max': structural_risk.max()
            },
            'composition_trends': trends,
            'key_findings': self._generate_key_findings(
                avg_composition, risk_regimes, structural_risk
            )
        }
        
        # Print summary
        self._print_report_summary(report)
        
        return report
    
    def _generate_key_findings(self, avg_composition, risk_regimes, structural_risk):
        """
        Extract interpretive key findings from analysis.
        
        Returns:
            list of str: Human-readable insights
        """
        findings = []
        
        current_regime = risk_regimes.iloc[-1]
        current_risk = structural_risk.iloc[-1]
        avg_high_risk = avg_composition['high_risk'] * 100
        
        # Finding 1: Current risk level
        if current_risk < config.STRUCTURAL_RISK_THRESHOLDS['low']:
            findings.append(
                f"Current structural risk is LOW ({current_risk:.1f}%), "
                f"with <{config.STRUCTURAL_RISK_THRESHOLDS['low']:.0f}% from high-risk regions"
            )
        elif current_risk < config.STRUCTURAL_RISK_THRESHOLDS['moderate']:
            findings.append(
                f"Current structural risk is MODERATE ({current_risk:.1f}%), "
                f"with {config.STRUCTURAL_RISK_THRESHOLDS['low']:.0f}-"
                f"{config.STRUCTURAL_RISK_THRESHOLDS['moderate']:.0f}% from high-risk regions"
            )
        else:
            findings.append(
                f"Current structural risk is HIGH ({current_risk:.1f}%), "
                f"with >{config.STRUCTURAL_RISK_THRESHOLDS['moderate']:.0f}% from high-risk regions"
            )
        
        # Finding 2: Historical context
        if current_risk > avg_high_risk:
            findings.append(
                f"Current high-risk share is {current_risk - avg_high_risk:.1f} ppt "
                f"ABOVE historical average ({avg_high_risk:.1f}%)"
            )
        else:
            findings.append(
                f"Current high-risk share is {avg_high_risk - current_risk:.1f} ppt "
                f"BELOW historical average ({avg_high_risk:.1f}%)"
            )
        
        # Finding 3: Dominant regime
        regime_counts = risk_regimes.value_counts()
        dominant_regime = regime_counts.idxmax()
        dominant_pct = regime_counts.max() / len(risk_regimes) * 100
        
        findings.append(
            f"Supply has been in {dominant_regime} risk regime for "
            f"{dominant_pct:.0f}% of the analyzed period"
        )
        
        return findings
    
    def _print_report_summary(self, report):
        """Print human-readable summary of the report."""
        print("\n📋 SUMMARY")
        print("-" * 70)
        print(f"Analysis Date: {report['metadata']['analysis_date']}")
        print(f"Period: {report['metadata']['date_range']['start']} to "
              f"{report['metadata']['date_range']['end']}")
        print(f"Observations: {report['metadata']['periods_analyzed']}")
        
        print(f"\n📊 Current Composition:")
        for category, percent in report['current_composition'].items():
            print(f"  {category.replace('_', ' ').title():20}: {percent:5.1f}%")
        
        print(f"\n⚠️  Risk Assessment:")
        print(f"  Current Regime: {report['current_risk_regime']}")
        print(f"  Structural Risk Index: {report['structural_risk_index']['current']:.1f}/100")
        
        print(f"\n🔍 Key Findings:")
        for i, finding in enumerate(report['key_findings'], 1):
            print(f"  {i}. {finding}")
        
        print("\n" + "=" * 70)


def test_structural_analysis():
    """
    Test structural analysis with loaded data.
    
    This test:
    1. Loads a saved dataset (from data_manager)
    2. Runs structural analysis
    3. Generates report
    """
    print("=" * 70)
    print("TESTING STRUCTURAL ANALYSIS")
    print("=" * 70)
    
    # Import data manager
    sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
    from data.data_manager import DataManager
    
    # Load data
    manager = DataManager()
    
    try:
        # Try to load existing dataset
        data, metadata = manager.load_dataset()
        print(f"✅ Loaded dataset: {metadata['dataset_info']['name']}")
    except:
        # If no dataset exists, generate one
        print("No existing dataset found. Generating test data...")
        from data.synthetic_generator import SyntheticDataGenerator
        
        generator = SyntheticDataGenerator(start_date='2020-01-01', end_date='2023-12-31')
        data = generator.generate_full_dataset()
        manager.save_dataset(data, name="structural_test", description="Test for structural analysis")
    
    # Run structural analysis
    analyzer = StructuralAnalyzer(data)
    report = analyzer.generate_report()
    
    print("\n✅ Structural Analysis Test Complete!")
    print(f"Report contains {len(report)} sections")
    
    return analyzer, report


if __name__ == "__main__":
    # Run test when executed directly
    analyzer, report = test_structural_analysis()