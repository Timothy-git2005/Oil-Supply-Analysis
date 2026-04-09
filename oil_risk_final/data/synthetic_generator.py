"""

SYNTHETIC OIL SUPPLY DATA GENERATOR

Creates realistic fake data for model development and testing.
All parameters pulled from config.py for transparency and reproducibility.

Mathematical Model:
    Production(t) = Base + Trend*t + Seasonal*sin(2πt/12) + Noise
    
    Where:
    - Base: Starting production level (config.BASE_PRODUCTION)
    - Trend: Linear growth rate (config.TREND_COEFFICIENTS)
    - Seasonal: Annual demand cycle (config.SEASONAL_AMPLITUDE)
    - Noise: Random variation (category-specific volatility)

"""

import pandas as pd
import numpy as np
from datetime import datetime
import sys
import os

# Add parent directory to path for config import

from . import config


class SyntheticDataGenerator:
    """
    Generates synthetic oil supply data with realistic patterns.
    
    This class creates fake data that mimics real-world oil markets:
    - Production trends (growth/decline)
    - Seasonal patterns (summer/winter peaks)
    - Random disruptions (Libya unrest, hurricanes)
    - Infrastructure failures (Suez Canal blockage)
    
    All parameters come from config.py for reproducibility.
    """
    
    def __init__(self, start_date='2010-01-01', end_date='2025-01-01'):
        """
        Initialize the synthetic data generator.
        
        Args:
            start_date: Start of time series (YYYY-MM-DD)
            end_date: End of time series (YYYY-MM-DD)
            
        WHY THESE DATES:
        - 2010: Post-financial crisis, stable baseline
        - 2025: Current date, gives us 15 years of data
        - Monthly frequency: Standard for oil market analysis
        """
        # Set random seed for reproducibility
        # WHY: Same seed = same "random" data every time = debuggable
        np.random.seed(config.RANDOM_SEED)
        
        # Create date range
        self.start = pd.to_datetime(start_date)
        self.end = pd.to_datetime(end_date)
        self.date_range = pd.date_range(self.start, self.end, freq='ME')
        # 'ME' = Month End frequency (last day of each month)
        
        print("=" * 70)
        print("SYNTHETIC DATA GENERATOR INITIALIZED")
        print("=" * 70)
        print(f"Period: {self.start.date()} to {self.end.date()}")
        print(f"Observations: {len(self.date_range)} months")
        print(f"Random Seed: {config.RANDOM_SEED} (reproducible)")
        print(f"Supply Categories: {', '.join(config.SUPPLY_CATEGORIES)}")
        print("=" * 70)
    
    def generate_production_series(self):
        """
        Generate production time series for all supply categories.
        
        MATHEMATICAL MODEL:
        For each category (OPEC, Non-OPEC, High-Risk):
            Production(t) = Base + Trend*t + Seasonal*sin(2πt/12) + Noise
        
        Returns:
            DataFrame with columns:
            - opec_core, non_opec_stable, high_risk (production in mbpd)
            - total_production (sum of all categories)
            - *_share columns (percentage of total)
        
        CONFIG PARAMETERS USED:
        - config.SUPPLY_CATEGORIES (which categories to generate)
        - config.BASE_PRODUCTION (starting levels)
        - config.TREND_COEFFICIENTS (growth rates)
        - config.SEASONAL_AMPLITUDE (demand swing)
        """
        n_periods = len(self.date_range)
        
        print("\n📊 GENERATING PRODUCTION TIME SERIES")
        print("-" * 70)
        print(f"Base Production (million bpd): {config.BASE_PRODUCTION}")
        print(f"Trend Coefficients (growth per month): {config.TREND_COEFFICIENTS}")
        print(f"Seasonal Amplitude: ±{config.SEASONAL_AMPLITUDE} mbpd")
        
        production_data = {}
        
        for category in config.SUPPLY_CATEGORIES:
            print(f"\n  Generating {category}...")
            
            # STEP 1: Get base production from config
            # WHY: This is our starting point (e.g., OPEC starts at 40 mbpd)
            base = config.BASE_PRODUCTION[category]
            
            # STEP 2: Get trend coefficient from config
            # WHY: Different categories grow at different rates
            # Example: US shale (non_opec_stable) grows faster than OPEC
            trend = config.TREND_COEFFICIENTS[category]
            
            # STEP 3: Create time index (0, 1, 2, ..., n_periods-1)
            # WHY: Used for linear trend calculation
            time_index = np.arange(n_periods)
            
            # STEP 4: Calculate linear trend
            # FORMULA: y = mx + b, where m=trend, x=time, b=base
            trend_component = base + trend * time_index
            
            # STEP 5: Calculate seasonal component
            # FORMULA: A * sin(2πt/12)
            # WHY: Oil demand peaks in summer (driving) and winter (heating)
            # Period = 12 months (annual cycle)
            seasonal_component = config.SEASONAL_AMPLITUDE * np.sin(
                2 * np.pi * time_index / 12
            )
            
            # STEP 6: Combine trend + seasonal
            series = trend_component + seasonal_component
            
            # STEP 7: Add realistic noise (random variation)
            # WHY: Real production isn't perfectly smooth - weather, maintenance, etc.
            noise_std_map = {
                'high_risk': 1.0,        # High volatility (conflicts, sanctions)
                'opec_core': 0.3,        # Low volatility (strategic, stable)
                'non_opec_stable': 0.5   # Moderate volatility (market-driven)
            }
            noise_std = noise_std_map.get(category, 0.5)
            noise = np.random.normal(0, noise_std, n_periods)
            series += noise
            
            # STEP 8: Ensure non-negative production
            # WHY: Can't produce negative oil!
            series = np.maximum(series, 0)
            
            production_data[category] = series
            
            print(f"    Mean: {series.mean():.2f} mbpd")
            print(f"    Min: {series.min():.2f} mbpd")
            print(f"    Max: {series.max():.2f} mbpd")
        
        # STEP 9: Create DataFrame
        df = pd.DataFrame(production_data, index=self.date_range)
        
        # STEP 10: Calculate total production
        df['total_production'] = df[config.SUPPLY_CATEGORIES].sum(axis=1)
        
        # STEP 11: Calculate supply shares (percentage of total)
        # WHY: Risk models care about SHARES, not absolute levels
        # Example: 18 mbpd from high-risk is scarier at 90 mbpd total (20%) 
        #          than at 120 mbpd total (15%)
        for category in config.SUPPLY_CATEGORIES:
            share_col = f'{category}_share'
            df[share_col] = df[category] / df['total_production']
        
        # STEP 12: Validate shares sum to 1.0
        # WHY: Catch calculation errors (should always sum to 100%)
        share_cols = [f'{cat}_share' for cat in config.SUPPLY_CATEGORIES]
        share_sum = df[share_cols].sum(axis=1)
        validation_error = (share_sum - 1.0).abs().max()
        
        if validation_error < config.SHARE_SUM_TOLERANCE:
            print(f"\n  ✅ Share validation passed (max error: {validation_error:.4f})")
        else:
            print(f"\n  ⚠️  Warning: Share error {validation_error:.4f} exceeds tolerance")
        
        print(f"\n  Generated {len(df)} monthly production records")
        print(f"  Average total production: {df['total_production'].mean():.1f} mbpd")
        
        return df
    
    def generate_disruption_events(self, production_df):
        """
        Generate supply disruption events (Libya unrest, hurricanes, etc.).
        
        MATHEMATICAL MODEL:
        P(disruption) = base_prob + multiplier * high_risk_share
        
        WHY THIS FORMULA:
        - More high-risk supply → higher disruption probability
        - Example: If 25% from high-risk regions:
          P = 5% + 0.3 * 25% = 12.5% monthly disruption chance
        
        Args:
            production_df: Output from generate_production_series()
            
        Returns:
            DataFrame with columns:
            - disruption_occurred (1 = disruption, 0 = no disruption)
            - disruption_severity (1-10 scale, only when disruption=1)
            
        CONFIG PARAMETERS USED:
        - config.BASE_DISRUPTION_PROB_MONTHLY (baseline 5%)
        - config.HIGH_RISK_DISRUPTION_MULTIPLIER (0.3 = +0.3% per 1% high-risk)
        - config.DISRUPTION_SEVERITY_PARAMS (severity distribution)
        """
        n_periods = len(production_df)
        
        print("\n⚡ GENERATING DISRUPTION EVENTS")
        print("-" * 70)
        print(f"Base Monthly Probability: {config.BASE_DISRUPTION_PROB_MONTHLY:.1%}")
        print(f"High-Risk Multiplier: {config.HIGH_RISK_DISRUPTION_MULTIPLIER}")
        
        # STEP 1: Get high-risk share from production data
        high_risk_share = production_df['high_risk_share']
        
        # STEP 2: Calculate time-varying disruption probability
        # FORMULA: P(t) = base + multiplier * high_risk_share(t)
        # WHY: Probability changes as supply composition changes
        disruption_probs = (
            config.BASE_DISRUPTION_PROB_MONTHLY + 
            config.HIGH_RISK_DISRUPTION_MULTIPLIER * high_risk_share
        )
        
        # STEP 3: Clip probabilities to valid range [0, 1]
        # WHY: Can't have 120% probability!
        disruption_probs = np.clip(disruption_probs, 0, 1)
        
        print(f"Disruption Probability Range: {disruption_probs.min():.1%} to {disruption_probs.max():.1%}")
        
        # STEP 4: Generate binary disruption events (0 or 1)
        # DISTRIBUTION: Binomial(n=1, p=disruption_prob)
        # WHY: Each month is an independent "coin flip" with P(heads) = disruption_prob
        events = pd.DataFrame(index=production_df.index)
        events['disruption_occurred'] = np.random.binomial(
            n=1,                        # Single trial per month
            p=disruption_probs.values,  # Time-varying probability
            size=n_periods
        )
        
        # STEP 5: Generate severity for disruptions (1-10 scale)
        # WHY: Not all disruptions are equal (Libya vs minor refinery fire)
        severity = np.zeros(n_periods)
        disruption_mask = events['disruption_occurred'] == 1
        
        if disruption_mask.any():
            n_disruptions = disruption_mask.sum()
            
            # FORMULA: Base severity + boost based on high-risk share
            # Example: If high_risk_share = 25%, add up to 3 extra severity points
            base_severity = np.random.randint(
                config.DISRUPTION_SEVERITY_PARAMS['min'],
                config.DISRUPTION_SEVERITY_PARAMS['max'] + 1,
                size=n_disruptions
            )
            
            high_risk_during_disruptions = high_risk_share[disruption_mask]
            additional_severity = (
                high_risk_during_disruptions * 
                config.DISRUPTION_SEVERITY_PARAMS['high_risk_boost'] * 10
            ).astype(int)
            
            # Total severity, capped at 10
            severity[disruption_mask] = np.clip(
                base_severity + additional_severity, 
                1, 10
            )
        
        events['disruption_severity'] = severity
        
        # STEP 6: Calculate statistics
        n_disruptions = events['disruption_occurred'].sum()
        disruption_rate = n_disruptions / n_periods
        
        print(f"\n  Generated {n_disruptions} disruption events")
        print(f"  Monthly Disruption Rate: {disruption_rate:.1%}")
        
        if n_disruptions > 0:
            avg_severity = events.loc[disruption_mask, 'disruption_severity'].mean()
            print(f"  Average Severity: {avg_severity:.1f}/10")
        
        return events
    
    def generate_infrastructure_status(self):
        """
        Generate chokepoint disruption events (Hormuz, Suez, etc.).
        
        MATHEMATICAL MODEL:
        For each chokepoint:
            P(monthly closure) = 1 - (1 - P_annual)^(1/12)
        
        WHY THIS FORMULA:
        Converts annual probability to monthly probability correctly.
        Example: 12% annual risk → 1.06% monthly risk
        
        Returns:
            DataFrame with columns:
            - hormuz_disruption, suez_disruption, etc. (binary)
            - any_infrastructure_disruption (1 if any chokepoint failed)
            
        CONFIG PARAMETERS USED:
        - config.CHOKEPOINT_PROBS_MONTHLY (already converted from annual)
        """
        n_periods = len(self.date_range)
        
        print("\n🌊 GENERATING INFRASTRUCTURE DISRUPTIONS")
        print("-" * 70)
        print(f"Chokepoints: {list(config.CHOKEPOINT_PROBS.keys())}")
        print(f"Annual Probabilities: {config.CHOKEPOINT_PROBS}")
        
        infrastructure_df = pd.DataFrame(index=self.date_range)
        
        # Generate disruptions for each chokepoint
        for chokepoint, monthly_prob in config.CHOKEPOINT_PROBS_MONTHLY.items():
            # STEP 1: Generate binary disruptions (0 or 1)
            disruptions = np.random.binomial(
                n=1,
                p=monthly_prob,
                size=n_periods
            )
            
            # STEP 2: Store in DataFrame
            col_name = f'{chokepoint}_disruption'
            infrastructure_df[col_name] = disruptions
            
            # STEP 3: Calculate statistics
            n_disruptions = disruptions.sum()
            simulated_rate = n_disruptions / n_periods
            
            print(f"  {chokepoint}: {n_disruptions} disruptions "
                  f"(target: {monthly_prob:.2%}, simulated: {simulated_rate:.2%})")
        
        # STEP 4: Create aggregate indicator (any chokepoint disrupted?)
        # WHY: Often care about "is anything broken?" rather than which specific one
        infrastructure_df['any_infrastructure_disruption'] = (
            infrastructure_df.drop(columns=[], errors='ignore').sum(axis=1) > 0
        )
        
        total_any = infrastructure_df['any_infrastructure_disruption'].sum()
        print(f"\n  Total periods with any infrastructure disruption: {total_any}")
        print(f"  ({total_any / n_periods:.1%} of all periods)")
        
        return infrastructure_df
    
    def generate_full_dataset(self):
        """
        Generate complete synthetic dataset with all components.
        
        PIPELINE:
        1. Production time series (trend + seasonality)
        2. Supply disruptions (Libya, Venezuela, etc.)
        3. Infrastructure failures (Hormuz, Suez, etc.)
        4. Combine into single DataFrame
        5. Add derived metrics
        
        Returns:
            DataFrame with ~30 columns:
            - Production levels (opec_core, non_opec_stable, high_risk)
            - Supply shares (*_share)
            - Disruption indicators
            - Infrastructure status
            - Time features (year, month)
        """
        print("\n" + "=" * 70)
        print("GENERATING FULL SYNTHETIC DATASET")
        print("=" * 70)
        
        # STEP 1: Generate production
        production = self.generate_production_series()
        
        # STEP 2: Generate disruptions
        disruptions = self.generate_disruption_events(production)
        
        # STEP 3: Generate infrastructure status
        infrastructure = self.generate_infrastructure_status()
        
        # STEP 4: Combine all components
        full_data = pd.concat([production, disruptions, infrastructure], axis=1)
        
        # STEP 5: Add aggregate disruption indicator
        # WHY: "Any supply problem?" is often the key question
        full_data['any_supply_disruption'] = (
            (full_data['disruption_occurred'] == 1) |
            (full_data['any_infrastructure_disruption'] == 1)
        )
        
        # STEP 6: Add time features for analysis
        # WHY: Useful for time-series modeling, regime detection
        full_data['year'] = full_data.index.year
        full_data['month'] = full_data.index.month
        full_data['period_index'] = np.arange(len(full_data))
        
        # STEP 7: Print summary
        print("\n" + "=" * 70)
        print("DATASET GENERATION COMPLETE")
        print("=" * 70)
        print(f"Total Observations: {len(full_data)}")
        print(f"Time Range: {full_data.index[0].date()} to {full_data.index[-1].date()}")
        print(f"Total Columns: {len(full_data.columns)}")
        print(f"\nDisruption Summary:")
        print(f"  Supply Disruptions: {full_data['disruption_occurred'].sum()}")
        print(f"  Infrastructure Disruptions: {full_data['any_infrastructure_disruption'].sum()}")
        print(f"  Any Disruption: {full_data['any_supply_disruption'].sum()}")
        print(f"  ({full_data['any_supply_disruption'].mean():.1%} of periods affected)")
        print("=" * 70)
        
        return full_data
    
    def get_data_summary(self, data):
        """
        Generate statistical summary of dataset.
        
        Args:
            data: Output from generate_full_dataset()
            
        Returns:
            dict with summary statistics (for metadata, reports)
        """
        return {
            'time_period': {
                'start': data.index[0].strftime('%Y-%m-%d'),
                'end': data.index[-1].strftime('%Y-%m-%d'),
                'n_periods': len(data)
            },
            'production_stats': {
                'mean_total': float(data['total_production'].mean()),
                'min_total': float(data['total_production'].min()),
                'max_total': float(data['total_production'].max()),
            },
            'share_stats': {
                'mean_high_risk': float(data['high_risk_share'].mean()),
                'max_high_risk': float(data['high_risk_share'].max()),
                'min_high_risk': float(data['high_risk_share'].min()),
            },
            'disruption_stats': {
                'n_disruptions': int(data['disruption_occurred'].sum()),
                'disruption_rate': float(data['disruption_occurred'].mean()),
                'mean_severity': float(
                    data.loc[data['disruption_occurred'] == 1, 'disruption_severity'].mean()
                ) if data['disruption_occurred'].sum() > 0 else 0
            },
            'infrastructure_stats': {
                'n_infrastructure_disruptions': int(data['any_infrastructure_disruption'].sum()),
                'infrastructure_disruption_rate': float(data['any_infrastructure_disruption'].mean())
            }
        }


# Quick test function
def test_generator():
    """
    Standalone test of synthetic data generator.
    Run this file directly to test: python synthetic_generator.py
    """
    print("\n" + "=" * 70)
    print("TESTING SYNTHETIC DATA GENERATOR")
    print("=" * 70)
    
    # Create generator
    generator = SyntheticDataGenerator(
        start_date='2020-01-01',
        end_date='2023-12-31'
    )
    
    # Generate dataset
    data = generator.generate_full_dataset()
    
    # Get summary
    summary = generator.get_data_summary(data)
    
    # Print summary
    print("\n📊 DATASET SUMMARY:")
    print(f"  Period: {summary['time_period']['start']} to {summary['time_period']['end']}")
    print(f"  Observations: {summary['time_period']['n_periods']}")
    print(f"  Avg Production: {summary['production_stats']['mean_total']:.1f} mbpd")
    print(f"  Avg High-Risk Share: {summary['share_stats']['mean_high_risk']:.1%}")
    print(f"  Disruptions: {summary['disruption_stats']['n_disruptions']} "
          f"({summary['disruption_stats']['disruption_rate']:.1%} rate)")
    
    # Show sample
    print(f"\n📋 SAMPLE DATA (first 3 rows):")
    print(data.head(3))
    
    print("\n✅ Test Complete!")
    return data


if __name__ == "__main__":
    # Run test when executed directly
    test_data = test_generator()