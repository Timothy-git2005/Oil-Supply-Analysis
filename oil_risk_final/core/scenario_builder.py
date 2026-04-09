"""
core/scenario_builder.py

COMBINATORIAL SCENARIO ANALYSIS MODULE

Generates and analyzes all possible "what-if" scenarios using combinatorics.

Mathematical Foundation:
- Cartesian Product: A × B × C (all combinations)
- Scenario Space Size: |A| × |B| × |C|
- Sensitivity Analysis: Impact of each factor on risk

Purpose:
Answer questions like:
- "What's the worst-case scenario?"
- "How much does OPEC response matter?"
- "What if everything goes wrong simultaneously?"

Author: Oil Risk Analysis Team
"""

import pandas as pd
import numpy as np
import itertools
from typing import Dict, List, Tuple
import sys
import os

# Add parent directory for imports

from data import config
from core.risk_index import RiskIndexCalculator


class ScenarioBuilder:
    """
    Generate and analyze combinatorial scenario space.
    
    This module implements:
    1. Cartesian product generation (all factor combinations)
    2. Scenario impact modeling (how factors affect risk)
    3. Sensitivity analysis (which factors matter most)
    4. Extreme scenario identification (best/worst cases)
    
    Mathematical Approach:
    - Generate all combinations: itertools.product()
    - Model impacts: Modify data based on scenario parameters
    - Rank scenarios: Sort by resulting risk index
    """
    
    def __init__(self, baseline_data):
        """
        Initialize scenario builder with baseline data.
        
        Args:
            baseline_data: DataFrame with current/historical oil data
                          (This becomes our "baseline" scenario)
        """
        self.baseline_data = baseline_data
        self.scenarios = []
        
        print("=" * 70)
        print("SCENARIO BUILDER INITIALIZED")
        print("=" * 70)
        print(f"Baseline data: {len(baseline_data)} periods")
        print(f"\nScenario Factors (from config):")
        for factor, options in config.SCENARIO_FACTORS.items():
            print(f"  {factor}: {options} ({len(options)} options)")
        
        # Calculate total scenario space
        n_scenarios = self._calculate_scenario_space_size()
        print(f"\nTotal Scenario Space: {n_scenarios} combinations")
        print("=" * 70)
    
    def _calculate_scenario_space_size(self):
        """
        Calculate total number of scenarios.
        
        Returns:
            int: Number of unique scenario combinations
        
        MATHEMATICAL FORMULA:
        Total Scenarios = |Factor1| × |Factor2| × ... × |FactorN|
        
        EXAMPLE:
        disruption_level: 3 options
        opec_response: 3 options
        seasonal_demand: 3 options
        Total = 3 × 3 × 3 = 27
        
        This is the CARTESIAN PRODUCT: A × B × C
        """
        size = 1
        for options in config.SCENARIO_FACTORS.values():
            size *= len(options)
        return size
    
    def generate_all_scenarios(self):
        """
        Generate all possible scenario combinations.
        
        Returns:
            list of dict: All scenario combinations
        
        COMBINATORICS: Cartesian Product
        
        Given factors:
        A = {a1, a2, a3}
        B = {b1, b2, b3}
        C = {c1, c2, c3}
        
        Cartesian Product A × B × C:
        {(a1,b1,c1), (a1,b1,c2), (a1,b1,c3),
         (a1,b2,c1), (a1,b2,c2), ...
         (a3,b3,c3)}
        
        Total: 3 × 3 × 3 = 27 tuples
        
        IMPLEMENTATION:
        Use itertools.product() which efficiently generates all combinations
        """
        print("\n🎲 GENERATING ALL SCENARIOS (CARTESIAN PRODUCT)")
        print("-" * 70)
        
        # Extract factor names and their option lists
        factor_names = list(config.SCENARIO_FACTORS.keys())
        factor_options = list(config.SCENARIO_FACTORS.values())
        
        print(f"Factors: {factor_names}")
        print(f"Computing Cartesian Product...")
        
        # Generate Cartesian product
        # itertools.product(*lists) creates all combinations
        # Example: product([1,2], [3,4]) → (1,3), (1,4), (2,3), (2,4)
        scenario_tuples = list(itertools.product(*factor_options))
        
        # Convert tuples to labeled dictionaries
        scenarios = []
        for i, scenario_tuple in enumerate(scenario_tuples, 1):
            scenario = {
                'scenario_id': i,
                **dict(zip(factor_names, scenario_tuple))
            }
            scenarios.append(scenario)
        
        self.scenarios = scenarios
        
        print(f"\n✅ Generated {len(scenarios)} scenarios")
        
        # Show first few examples
        print(f"\nExample Scenarios:")
        for scenario in scenarios[:5]:
            print(f"  {scenario['scenario_id']}: {scenario}")
        print(f"  ...")
        
        return scenarios
    
    def create_scenario_state(self, scenario):
        """
        Create steady-state supply conditions for a scenario.
        
        Args:
            scenario: dict with factor values (e.g., {'disruption_level': 'severe', ...})
        
        Returns:
            dict: Steady-state supply parameters
        
        NEW APPROACH (State-Based):
        Instead of modifying historical data, we define what the world 
        looks like under scenario conditions.
        
        This is a single "snapshot" - not 180 months of timeseries.
        
        FACTORS:
        1. disruption_level → Affects high-risk production capacity & disruption rate
        2. opec_response → Affects OPEC production (others compensate)
        3. seasonal_demand → Affects total demand/production
        
        MATHEMATICAL FOUNDATION:
        Supply must balance: OPEC + Non-OPEC + High-Risk = Total Demand
        If one changes, others adjust to maintain balance.
        """
        # Start with baseline production levels
        state = {
            'opec_core': float(config.BASE_PRODUCTION['opec_core']),
            'non_opec_stable': float(config.BASE_PRODUCTION['non_opec_stable']),
            'high_risk': float(config.BASE_PRODUCTION['high_risk']),
            'disruption_lambda': float(config.BASE_DISRUPTION_PROB_MONTHLY),
            'infrastructure_risk': 0.0  # Base case: no chokepoint issues
        }
        
        # FACTOR 1: Disruption Level
        # Affects both production capacity AND disruption probability
        if scenario['disruption_level'] == 'none':
            # Ideal world: no disruptions
            # High-risk producers operate at full capacity
            state['disruption_lambda'] = 0.0
            # No production loss
            
        elif scenario['disruption_level'] == 'moderate':
            # Baseline conditions (no change)
            pass
            
        elif scenario['disruption_level'] == 'severe':
            # Crisis: High disruption rate + reduced capacity
            # DISRUPTION RATE: Triple the baseline
            state['disruption_lambda'] = config.BASE_DISRUPTION_PROB_MONTHLY * 3.0
            
            # CAPACITY LOSS: High-risk production drops 20%
            # (Libya conflict, Venezuela sanctions, Nigeria attacks)
            state['high_risk'] *= 0.80
            
            # INFRASTRUCTURE: Chokepoint disruptions more likely
            state['infrastructure_risk'] = 30.0  # 30/100 risk score
        
        # FACTOR 2: OPEC Response
        # Affects supply balance: OPEC changes, others compensate
        if scenario['opec_response'] == 'cut':
            # OPEC reduces production (quotas, strategic reserves)
            opec_cut = state['opec_core'] * 0.10  # 10% cut
            state['opec_core'] -= opec_cut
            
            # WHO FILLS THE GAP?
            # Reality: High-risk producers try to capture market share
            # Non-OPEC stable producers also increase slightly
            state['high_risk'] += opec_cut * 0.60  # 60% from high-risk
            state['non_opec_stable'] += opec_cut * 0.40  # 40% from stable
            
            # RESULT: High-risk share INCREASES (more risk!)
            
        elif scenario['opec_response'] == 'maintain':
            # Status quo (no change)
            pass
            
        elif scenario['opec_response'] == 'increase':
            # OPEC floods market (price war, spare capacity activation)
            opec_increase = state['opec_core'] * 0.10  # 10% increase
            state['opec_core'] += opec_increase
            
            # WHO GETS SQUEEZED OUT?
            # Reality: High-risk producers (less competitive) lose share
            state['high_risk'] -= opec_increase * 0.60
            state['non_opec_stable'] -= opec_increase * 0.40
            
            # RESULT: High-risk share DECREASES (less risk!)
        
        # FACTOR 3: Seasonal Demand
        # Affects total market size (all producers scale proportionally)
        demand_multiplier = 1.0
        
        if scenario['seasonal_demand'] == 'low':
            # Winter doldrums, low travel
            demand_multiplier = 0.95  # 5% below normal
            
        elif scenario['seasonal_demand'] == 'normal':
            # Average demand
            demand_multiplier = 1.0
            
        elif scenario['seasonal_demand'] == 'high':
            # Summer driving season, economic boom
            demand_multiplier = 1.05  # 5% above normal
        
        # Apply demand scaling to all producers
        state['opec_core'] *= demand_multiplier
        state['non_opec_stable'] *= demand_multiplier
        state['high_risk'] *= demand_multiplier
        
        # CALCULATE DERIVED METRICS
        state['total_production'] = (
            state['opec_core'] + 
            state['non_opec_stable'] + 
            state['high_risk']
        )
        
        # Supply shares
        state['opec_core_share'] = state['opec_core'] / state['total_production']
        state['non_opec_stable_share'] = state['non_opec_stable'] / state['total_production']
        state['high_risk_share'] = state['high_risk'] / state['total_production']
        
        return state
    
    def calculate_risk_from_state(self, state):
        """
        Calculate composite risk index from steady-state conditions.
        
        Args:
            state: dict with supply parameters (from create_scenario_state)
        
        Returns:
            float: Composite risk score (0-100)
        
        NEW APPROACH:
        Calculate risk directly from state parameters, no timeseries needed.
        
        COMPONENTS (matching risk_index.py logic):
        1. Structural Risk = high_risk_share × 100
        2. Probability Risk = λ(state) normalized to 0-100
        3. Infrastructure Risk = from state
        
        Then weighted combination using config.RISK_WEIGHTS
        """
        # COMPONENT 1: Structural Risk
        # Simply the high-risk share as percentage
        structural_risk = state['high_risk_share'] * 100
        
        # COMPONENT 2: Probability Risk
        # Calculate time-varying λ based on supply structure
        lambda_scenario = (
            state['disruption_lambda'] +
            config.HIGH_RISK_DISRUPTION_MULTIPLIER * state['high_risk_share']
        )
        
        # Normalize to 0-100 scale
        max_lambda = (
            config.BASE_DISRUPTION_PROB_MONTHLY * 3.0 +  # Max from severe disruptions
            config.HIGH_RISK_DISRUPTION_MULTIPLIER * 1.0  # Max if 100% high-risk
        )
        probability_risk = (lambda_scenario / max_lambda) * 100
        
        # COMPONENT 3: Infrastructure Risk
        # Already on 0-100 scale in state
        infrastructure_risk = state['infrastructure_risk']
        
        # COMPOSITE: Weighted average
        composite_risk = (
            config.RISK_WEIGHTS['structural_risk'] * structural_risk +
            config.RISK_WEIGHTS['historical_probability'] * probability_risk +
            config.RISK_WEIGHTS['infrastructure_risk'] * infrastructure_risk
        )
        
        return composite_risk
    
    def evaluate_scenario(self, scenario):
        """
        Evaluate risk for a given scenario.
        
        Args:
            scenario: dict with scenario parameters
        
        Returns:
            dict: Scenario evaluation with risk metrics
        
        NEW PROCESS:
        1. Create scenario state (supply conditions)
        2. Calculate risk from state (single calculation)
        3. Compare to baseline
        """
        # Create scenario state
        scenario_state = self.create_scenario_state(scenario)
        
        # Calculate risk for this scenario
        scenario_risk = self.calculate_risk_from_state(scenario_state)
        
        # Calculate baseline for comparison
        baseline_state = self.create_scenario_state({
            'disruption_level': 'moderate',
            'opec_response': 'maintain',
            'seasonal_demand': 'normal'
        })
        baseline_risk = self.calculate_risk_from_state(baseline_state)
        
        return {
            'scenario': scenario,
            'mean_risk': scenario_risk,
            'max_risk': scenario_risk,  # Single value (not timeseries)
            'baseline_mean': baseline_risk,
            'risk_change': scenario_risk - baseline_risk,
            'risk_multiplier': scenario_risk / baseline_risk if baseline_risk > 0 else 0,
            'state': scenario_state  # Include state for analysis
        }
    
    def analyze_all_scenarios(self):
        """
        Evaluate all scenarios and rank by risk.
        
        Returns:
            pandas DataFrame: Sorted scenarios with risk metrics
        
        PROCESS:
        1. Generate all scenarios (combinatorics)
        2. Evaluate each scenario (risk calculation)
        3. Sort by risk (highest to lowest)
        4. Identify extremes (best/worst cases)
        """
        print("\n🔬 ANALYZING ALL SCENARIOS")
        print("-" * 70)
        
        # Generate scenarios if not already done
        if not self.scenarios:
            self.generate_all_scenarios()
        
        print(f"Evaluating {len(self.scenarios)} scenarios...")
        print("(This may take a moment - calculating risk for each combination)")
        
        # Evaluate each scenario (suppress detailed output)
        results = []
        for i, scenario in enumerate(self.scenarios, 1):
            if i % 5 == 0:  # Progress indicator
                print(f"  Progress: {i}/{len(self.scenarios)} scenarios evaluated...")
            
            result = self.evaluate_scenario(scenario)
            results.append(result)
        
        # Convert to DataFrame for easy analysis
        results_df = pd.DataFrame([
            {
                'scenario_id': r['scenario']['scenario_id'],
                'disruption_level': r['scenario']['disruption_level'],
                'opec_response': r['scenario']['opec_response'],
                'seasonal_demand': r['scenario']['seasonal_demand'],
                'mean_risk': r['mean_risk'],
                'max_risk': r['max_risk'],
                'risk_change': r['risk_change'],
                'risk_multiplier': r['risk_multiplier']
            }
            for r in results
        ])
        
        # Sort by mean risk (descending - worst first)
        results_df = results_df.sort_values('mean_risk', ascending=False)
        
        print(f"\n✅ All scenarios evaluated!")
        
        # Summary statistics
        print(f"\nScenario Risk Statistics:")
        print(f"  Minimum risk: {results_df['mean_risk'].min():.1f}")
        print(f"  Maximum risk: {results_df['mean_risk'].max():.1f}")
        print(f"  Range: {results_df['mean_risk'].max() - results_df['mean_risk'].min():.1f} points")
        print(f"  Baseline: {results_df['mean_risk'].iloc[0]:.1f}")
        
        return results_df
    
    def identify_extreme_scenarios(self, results_df):
        """
        Identify best-case and worst-case scenarios.
        
        Args:
            results_df: DataFrame from analyze_all_scenarios()
        
        Returns:
            dict: Best and worst scenarios with analysis
        """
        print("\n⚠️  EXTREME SCENARIO IDENTIFICATION")
        print("-" * 70)
        
        # Worst case (highest risk)
        worst = results_df.iloc[0]
        
        print(f"WORST-CASE SCENARIO (Scenario #{worst['scenario_id']}):")
        print(f"  Disruption Level: {worst['disruption_level']}")
        print(f"  OPEC Response: {worst['opec_response']}")
        print(f"  Seasonal Demand: {worst['seasonal_demand']}")
        print(f"  Mean Risk: {worst['mean_risk']:.1f}/100")
        print(f"  Risk Change: {worst['risk_change']:+.1f} points from baseline")
        
        # Show why it's worst
        print(f"\n  Why This is Worst Case:")
        if worst['disruption_level'] == 'severe':
            print(f"    • Severe disruptions → High-risk capacity down 20%")
        if worst['opec_response'] == 'cut':
            print(f"    • OPEC cuts → High-risk fills gap → Share increases")
        if worst['seasonal_demand'] == 'high':
            print(f"    • High demand → Market stress → Limited flexibility")
        
        # Best case (lowest risk)
        best = results_df.iloc[-1]
        
        print(f"\nBEST-CASE SCENARIO (Scenario #{best['scenario_id']}):")
        print(f"  Disruption Level: {best['disruption_level']}")
        print(f"  OPEC Response: {best['opec_response']}")
        print(f"  Seasonal Demand: {best['seasonal_demand']}")
        print(f"  Mean Risk: {best['mean_risk']:.1f}/100")
        print(f"  Risk Change: {best['risk_change']:+.1f} points from baseline")
        
        # Show why it's best
        print(f"\n  Why This is Best Case:")
        if best['disruption_level'] == 'none':
            print(f"    • No disruptions → All producers at full capacity")
        if best['opec_response'] == 'increase':
            print(f"    • OPEC increases → High-risk share diluted")
        if best['seasonal_demand'] == 'low':
            print(f"    • Low demand → Ample spare capacity → Flexibility")
        
        print(f"\nRisk Spread (Worst - Best): {worst['mean_risk'] - best['mean_risk']:.1f} points")
        
        return {
            'worst_case': worst.to_dict(),
            'best_case': best.to_dict(),
            'risk_spread': worst['mean_risk'] - best['mean_risk']
        }
    
    def analyze_factor_sensitivity(self, results_df):
        """
        Determine which factors have biggest impact on risk.
        
        Args:
            results_df: DataFrame from analyze_all_scenarios()
        
        Returns:
            dict: Sensitivity analysis by factor
        
        APPROACH:
        For each factor, calculate average risk across its levels.
        Factor with largest spread has biggest impact.
        
        EXAMPLE:
        disruption_level:
          - none: avg risk = 10
          - moderate: avg risk = 15
          - severe: avg risk = 25
          Spread = 25 - 10 = 15 (high sensitivity!)
        """
        print("\n📊 FACTOR SENSITIVITY ANALYSIS")
        print("-" * 70)
        print("Question: Which factors affect risk the most?")
        
        sensitivity = {}
        
        for factor in config.SCENARIO_FACTORS.keys():
            # Group by factor level, calculate mean risk
            factor_analysis = results_df.groupby(factor)['mean_risk'].agg(['mean', 'min', 'max'])
            
            # Spread = range of risk across factor levels
            spread = factor_analysis['max'].max() - factor_analysis['min'].min()
            
            sensitivity[factor] = {
                'by_level': factor_analysis.to_dict(),
                'spread': spread
            }
            
            print(f"\n{factor.upper()}:")
            for level in factor_analysis.index:
                mean_risk = factor_analysis.loc[level, 'mean']
                print(f"  {level:12} → Risk: {mean_risk:.1f}")
            print(f"  Spread: {spread:.1f} points")
        
        # Rank factors by sensitivity
        ranked = sorted(sensitivity.items(), key=lambda x: x[1]['spread'], reverse=True)
        
        print(f"\nFACTOR IMPORTANCE RANKING:")
        for i, (factor, data) in enumerate(ranked, 1):
            print(f"  {i}. {factor}: {data['spread']:.1f} point spread")
        
        most_important = ranked[0][0]
        print(f"\n🎯 MOST IMPORTANT FACTOR: {most_important.upper()}")
        print(f"   (Largest impact on risk)")
        
        return sensitivity
    
    def generate_report(self):
        """
        Generate comprehensive scenario analysis report.
        
        Returns:
            dict: Complete scenario analysis results
        """
        print("\n" + "=" * 70)
        print("SCENARIO ANALYSIS REPORT")
        print("=" * 70)
        
        # Generate and analyze all scenarios
        results_df = self.analyze_all_scenarios()
        
        # Identify extremes
        extremes = self.identify_extreme_scenarios(results_df)
        
        # Sensitivity analysis
        sensitivity = self.analyze_factor_sensitivity(results_df)
        
        # Compile report
        report = {
            'scenario_space_size': len(self.scenarios),
            'results': results_df,
            'extreme_scenarios': extremes,
            'factor_sensitivity': sensitivity,
            'baseline_risk': results_df[results_df['disruption_level'] == 'moderate'][
                results_df['opec_response'] == 'maintain'][
                results_df['seasonal_demand'] == 'normal'
            ]['mean_risk'].iloc[0] if len(results_df) > 0 else None
        }
        
        # SAVE SCENARIOS TO FILE
        self.save_scenarios_to_file(results_df)
        
        print("\n" + "=" * 70)
        print("SCENARIO ANALYSIS COMPLETE")
        print("=" * 70)
        
        return report
    
    def save_scenarios_to_file(self, results_df, filename=None):
        """
        Save all scenario results to CSV file.
        
        Args:
            results_df: DataFrame with scenario results
            filename: Optional custom filename (default: auto-generated)
        
        Saves to: outputs/scenarios/scenario_analysis_YYYYMMDD_HHMMSS.csv
        """
        import os
        from datetime import datetime
        
        # Create scenarios directory if it doesn't exist
        scenarios_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'outputs',
            'scenarios'
        )
        os.makedirs(scenarios_dir, exist_ok=True)
        
        # Generate filename with timestamp
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'scenario_analysis_{timestamp}.csv'
        
        filepath = os.path.join(scenarios_dir, filename)
        
        # Prepare data for export (add rank column)
        export_df = results_df.copy()
        export_df.insert(0, 'risk_rank', range(1, len(export_df) + 1))
        
        # Round numeric columns for readability
        numeric_cols = ['mean_risk', 'max_risk', 'risk_change', 'risk_multiplier']
        for col in numeric_cols:
            if col in export_df.columns:
                export_df[col] = export_df[col].round(2)
        
        # Save to CSV
        export_df.to_csv(filepath, index=False)
        
        print(f"\n💾 SCENARIOS SAVED TO FILE")
        print(f"   Location: {filepath}")
        print(f"   Rows: {len(export_df)}")
        print(f"   Columns: {len(export_df.columns)}")
        
        return filepath
    
    def display_all_scenarios(self, results_df=None, top_n=None):
        """
        Display all scenarios in a formatted table.
        
        Args:
            results_df: DataFrame with scenario results (optional, will generate if None)
            top_n: Show only top N scenarios (None = show all)
        
        Prints formatted table of all scenarios sorted by risk.
        """
        if results_df is None:
            results_df = self.analyze_all_scenarios()
        
        print("\n" + "=" * 70)
        print("ALL SCENARIO RESULTS (Sorted by Risk - Highest to Lowest)")
        print("=" * 70)
        
        # Determine how many to show
        n_show = top_n if top_n is not None else len(results_df)
        display_df = results_df.head(n_show)
        
        # Format for display
        print(f"\n{'Rank':<5} {'ID':<4} {'Disruption':<12} {'OPEC':<12} "
              f"{'Demand':<10} {'Risk':<8} {'Change':<8}")
        print("-" * 70)
        
        for rank, (idx, row) in enumerate(display_df.iterrows(), 1):
            print(f"{rank:<5} "
                  f"{row['scenario_id']:<4} "
                  f"{row['disruption_level']:<12} "
                  f"{row['opec_response']:<12} "
                  f"{row['seasonal_demand']:<10} "
                  f"{row['mean_risk']:<8.1f} "
                  f"{row['risk_change']:+8.1f}")
        
        if top_n is not None and len(results_df) > top_n:
            remaining = len(results_df) - top_n
            print(f"... and {remaining} more scenarios")
        
        print("-" * 70)
        print(f"Total: {len(results_df)} scenarios")
        
        # Summary statistics
        print(f"\nSummary:")
        print(f"  Highest Risk: {results_df['mean_risk'].max():.1f}")
        print(f"  Lowest Risk: {results_df['mean_risk'].min():.1f}")
        print(f"  Mean Risk: {results_df['mean_risk'].mean():.1f}")
        print(f"  Std Dev: {results_df['mean_risk'].std():.1f}")
        
        return display_df
    
    def display_scenarios_by_factor(self, results_df=None, factor='disruption_level'):
        """
        Display scenarios grouped by a specific factor.
        
        Args:
            results_df: DataFrame with scenario results
            factor: Factor to group by ('disruption_level', 'opec_response', 'seasonal_demand')
        
        Shows average risk for each level of the factor.
        """
        if results_df is None:
            results_df = self.analyze_all_scenarios()
        
        print(f"\n" + "=" * 70)
        print(f"SCENARIOS GROUPED BY: {factor.upper()}")
        print("=" * 70)
        
        # Group by factor
        grouped = results_df.groupby(factor).agg({
            'mean_risk': ['mean', 'min', 'max', 'count']
        }).round(1)
        
        print(f"\n{factor.replace('_', ' ').title():<20} {'Avg Risk':<12} "
              f"{'Min Risk':<12} {'Max Risk':<12} {'Count':<8}")
        print("-" * 70)
        
        for level in grouped.index:
            avg = grouped.loc[level, ('mean_risk', 'mean')]
            min_val = grouped.loc[level, ('mean_risk', 'min')]
            max_val = grouped.loc[level, ('mean_risk', 'max')]
            count = grouped.loc[level, ('mean_risk', 'count')]
            
            print(f"{level:<20} {avg:<12.1f} {min_val:<12.1f} {max_val:<12.1f} {int(count):<8}")
        
        # Show spread
        spread = grouped[('mean_risk', 'mean')].max() - grouped[('mean_risk', 'mean')].min()
        print(f"\nSpread (Max - Min): {spread:.1f} points")
        
        return grouped


def test_scenario_builder():
    """
    Test scenario builder with loaded data.
    """
    print("=" * 70)
    print("TESTING SCENARIO BUILDER")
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
        manager.save_dataset(data, name="scenario_test", description="Test for scenario builder")
    
    # Build scenarios
    builder = ScenarioBuilder(data)
    report = builder.generate_report()
    
    print("\n✅ Scenario Builder Test Complete!")
    print(f"Evaluated {report['scenario_space_size']} scenarios")
    print(f"Risk range: {report['results']['mean_risk'].min():.1f} to {report['results']['mean_risk'].max():.1f}")
    
    # DEMONSTRATE NEW FEATURES
    print("\n" + "=" * 70)
    print("ADDITIONAL DISPLAYS")
    print("=" * 70)
    
    # Display top 10 scenarios
    print("\n1. TOP 10 HIGHEST RISK SCENARIOS:")
    builder.display_all_scenarios(report['results'], top_n=10)
    
    # Display scenarios by disruption level
    print("\n2. SCENARIOS BY DISRUPTION LEVEL:")
    builder.display_scenarios_by_factor(report['results'], factor='disruption_level')
    
    # Display scenarios by OPEC response
    print("\n3. SCENARIOS BY OPEC RESPONSE:")
    builder.display_scenarios_by_factor(report['results'], factor='opec_response')
    
    return builder, report


if __name__ == "__main__":
    # Run test when executed directly
    builder, report = test_scenario_builder()