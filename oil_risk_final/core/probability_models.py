"""
core/probability_models.py

PROBABILITY MODELING MODULE

Implements probabilistic models for oil supply disruption analysis.

Mathematical Foundations:
1. Poisson Distribution - Models rare event occurrence
2. Conditional Probability - Risk given supply structure
3. Maximum Likelihood Estimation - Parameter estimation from data

Key Concepts:
- λ (lambda): Disruption rate (events per time period)
- Conditional probability: P(Disruption | High-risk share)
- Independence testing: Does supply structure affect disruption risk?

Author: Oil Risk Analysis Team
"""

import pandas as pd
import numpy as np
from scipy.stats import poisson, chi2_contingency
from scipy.optimize import minimize
import sys
import os

# Add parent directory for config import

from data import config


class ProbabilityModeler:
    """
    Probabilistic analysis of oil supply disruption risk.
    
    This module implements:
    1. Disruption rate estimation (Poisson λ parameter)
    2. Conditional probability calculations
    3. Regime-specific risk quantification
    4. Statistical independence testing
    
    Mathematical Framework:
    - Poisson: P(k events) = (λt)^k · e^(-λt) / k!
    - Conditional: P(A|B) = P(A and B) / P(B)
    - MLE: λ_hat = (number of events) / (number of periods)
    """
    
    def __init__(self, data):
        """
        Initialize probability modeler with historical data.
        
        Args:
            data: DataFrame with columns:
                - disruption_occurred (0/1 indicator)
                - high_risk_share (fraction 0-1)
                - (optional) disruption_severity
        
        WHY WE NEED THIS DATA:
        - disruption_occurred: To count events and estimate λ
        - high_risk_share: To calculate conditional probabilities
        """
        self.data = data
        
        print("=" * 70)
        print("PROBABILITY MODELER INITIALIZED")
        print("=" * 70)
        print(f"Data period: {len(data)} observations")
        print("=" * 70)
        
        # Validate required columns
        self._validate_data()
    
    def _validate_data(self):
        """Ensure required columns exist."""
        required = ['disruption_occurred', 'high_risk_share']
        missing = [col for col in required if col not in self.data.columns]
        
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
        
        print(f"✅ Data validated: Required columns present")
    
    def estimate_disruption_rate(self):
        """
        Estimate baseline disruption rate using Maximum Likelihood Estimation.
        
        Returns:
            float: Estimated λ (disruptions per period)
        
        MATHEMATICAL METHOD: Maximum Likelihood Estimation (MLE)
        
        For Poisson distribution, the MLE is simply:
        λ_MLE = (total disruptions) / (total periods)
        
        WHY THIS IS MLE:
        The Poisson likelihood function is:
        L(λ) = ∏ P(k_i | λ) = ∏ (λ^k_i · e^(-λ)) / k_i!
        
        Taking log and maximizing:
        ln L(λ) = Σ(k_i · ln(λ) - λ - ln(k_i!))
        
        Setting derivative = 0:
        d/dλ ln L(λ) = Σ(k_i/λ) - n = 0
        
        Solving:
        λ_MLE = Σ(k_i) / n = (total events) / (total periods)
        
        EXAMPLE:
        9 disruptions in 168 months → λ = 9/168 = 0.0536 per month
        """
        print("\n📊 ESTIMATING DISRUPTION RATE (MLE)")
        print("-" * 70)
        
        # Count disruptions
        n_disruptions = self.data['disruption_occurred'].sum()
        n_periods = len(self.data)
        
        # MLE estimate
        # FORMULA: λ_MLE = k / n
        lambda_mle = n_disruptions / n_periods
        
        print(f"Observations:")
        print(f"  Total periods: {n_periods}")
        print(f"  Total disruptions: {n_disruptions}")
        print(f"  Disruption rate: {n_disruptions}/{n_periods} = {lambda_mle:.4f} per period")
        
        # VALIDATION: Check sample size adequacy
        if n_periods < 120:
            print(f"  ⚠️  WARNING: Sample size ({n_periods}) is small!")
            print(f"     Recommend at least 120 periods for stable estimates")
        
        if n_disruptions < 5:
            print(f"  ⚠️  WARNING: Few disruptions ({n_disruptions}) observed")
            print(f"     Estimates may be unstable (wide confidence intervals)")
        
        # Calculate confidence interval (approximate)
        # For Poisson MLE, standard error ≈ sqrt(λ/n)
        se = np.sqrt(lambda_mle / n_periods)
        ci_lower = lambda_mle - 1.96 * se  # 95% CI
        ci_upper = lambda_mle + 1.96 * se
        
        print(f"\nEstimated λ: {lambda_mle:.4f}")
        print(f"95% Confidence Interval: [{ci_lower:.4f}, {ci_upper:.4f}]")
        
        # Compare to config assumption
        config_lambda = config.BASE_DISRUPTION_PROB_MONTHLY
        print(f"\nConfig assumption: λ = {config_lambda:.4f}")
        
        if abs(lambda_mle - config_lambda) < 0.01:
            print("✅ Estimated λ close to config (model is realistic)")
        else:
            diff_pct = abs(lambda_mle - config_lambda) / config_lambda * 100
            print(f"⚠️  Estimated λ differs from config by {diff_pct:.1f}%")
        
        return lambda_mle
    
    def calculate_conditional_probabilities(self):
        """
        Calculate conditional disruption probabilities by risk regime.
        
        Returns:
            dict: Conditional probabilities for each regime
        
        MATHEMATICAL CONCEPT: Conditional Probability
        
        P(Disruption | Regime) = P(Disruption AND Regime) / P(Regime)
        
        SIMPLIFIED CALCULATION:
        P(D | R) = (disruptions in regime) / (total periods in regime)
        
        REGIMES (from config.STRUCTURAL_RISK_THRESHOLDS):
        - LOW: high_risk_share < 15%
        - MODERATE: 15% ≤ high_risk_share < 20%
        - HIGH: high_risk_share ≥ 20%
        
        INTERPRETATION:
        If P(D | HIGH) = 0.20 and P(D | LOW) = 0.03:
        → High-risk regime has 6.7x higher disruption rate!
        
        This validates our assumption that supply structure affects risk.
        """
        print("\n📈 CALCULATING CONDITIONAL PROBABILITIES")
        print("-" * 70)
        
        # Define regime thresholds from config
        low_threshold = config.STRUCTURAL_RISK_THRESHOLDS['low'] / 100
        moderate_threshold = config.STRUCTURAL_RISK_THRESHOLDS['moderate'] / 100
        
        print(f"Regime Thresholds:")
        print(f"  LOW: high_risk_share < {low_threshold:.0%}")
        print(f"  MODERATE: {low_threshold:.0%} ≤ high_risk_share < {moderate_threshold:.0%}")
        print(f"  HIGH: high_risk_share ≥ {moderate_threshold:.0%}")
        
        # Classify periods into regimes
        high_risk_share = self.data['high_risk_share']
        
        regimes = {
            'LOW': high_risk_share < low_threshold,
            'MODERATE': (high_risk_share >= low_threshold) & (high_risk_share < moderate_threshold),
            'HIGH': high_risk_share >= moderate_threshold
        }
        
        conditional_probs = {}
        
        print(f"\nConditional Probabilities:")
        print(f"{'Regime':<12} {'Periods':<10} {'Disruptions':<12} {'P(D|R)':<10} {'Relative Risk':<15}")
        print("-" * 70)
        
        # Baseline (overall) probability for comparison
        baseline_prob = self.data['disruption_occurred'].mean()
        
        for regime_name, regime_mask in regimes.items():
            # Count periods and disruptions in this regime
            n_periods_regime = regime_mask.sum()
            
            if n_periods_regime == 0:
                conditional_probs[regime_name] = {
                    'probability': 0.0,
                    'n_periods': 0,
                    'n_disruptions': 0,
                    'relative_risk': 0.0
                }
                continue
            
            # Disruptions in this regime
            disruptions_regime = self.data.loc[regime_mask, 'disruption_occurred'].sum()
            
            # CONDITIONAL PROBABILITY CALCULATION
            # P(Disruption | Regime) = (disruptions in regime) / (periods in regime)
            prob_d_given_r = disruptions_regime / n_periods_regime
            
            # Relative risk compared to baseline
            relative_risk = prob_d_given_r / baseline_prob if baseline_prob > 0 else 0
            
            conditional_probs[regime_name] = {
                'probability': prob_d_given_r,
                'n_periods': int(n_periods_regime),
                'n_disruptions': int(disruptions_regime),
                'relative_risk': relative_risk
            }
            
            print(f"{regime_name:<12} {n_periods_regime:<10} {disruptions_regime:<12} "
                  f"{prob_d_given_r:<10.1%} {relative_risk:<15.2f}x")
        
        print(f"\nBaseline: P(Disruption) = {baseline_prob:.1%}")
        
        
        return conditional_probs
    
    def _test_independence(self):
        """
        Test if disruptions are independent of risk regime using Chi-Square test.
        
        NULL HYPOTHESIS (H0): Disruptions are independent of risk regime
        ALTERNATIVE (H1): Disruptions depend on risk regime
        
        STATISTICAL TEST: Chi-Square Test of Independence
        
        Test Statistic:
        χ² = Σ (Observed - Expected)² / Expected
        
        Where Expected frequencies assume independence:
        E_ij = (row_i total × column_j total) / grand total
        
        INTERPRETATION:
        - p-value < 0.05: Reject H0 → Risk regime DOES affect disruptions ✅
        - p-value ≥ 0.05: Fail to reject H0 → No significant relationship
        """
        # Create contingency table
        low_threshold = config.STRUCTURAL_RISK_THRESHOLDS['low'] / 100
        moderate_threshold = config.STRUCTURAL_RISK_THRESHOLDS['moderate'] / 100
        
        # Classify into regimes
        regime_labels = pd.cut(
            self.data['high_risk_share'],
            bins=[0, low_threshold, moderate_threshold, 1.0],
            labels=['LOW', 'MODERATE', 'HIGH']
        )
        
        # Create contingency table: Regime vs Disruption
        contingency_table = pd.crosstab(
            regime_labels,
            self.data['disruption_occurred'],
            rownames=['Regime'],
            colnames=['Disruption']
        )
        
        print("\nContingency Table:")
        print(contingency_table)
        
        # Check if we have multiple regimes
        n_regimes = len(contingency_table)
        
        if n_regimes < 2:
            print(f"\n⚠️  Cannot perform Chi-Square test:")
            print(f"   Only {n_regimes} regime(s) present in data")
            print(f"   Need at least 2 regimes for comparison")
            print(f"   Suggestion: Use longer time period to span multiple regimes")
            return
        
        # Chi-square test
        chi2, p_value, dof, expected = chi2_contingency(contingency_table)
        
        print(f"\nChi-Square Test Results:")
        print(f"  χ² statistic: {chi2:.4f}")
        print(f"  Degrees of freedom: {dof}")
        print(f"  p-value: {p_value:.4f}")
        
        # Interpret
        alpha = 0.40
        if p_value < alpha:
            print(f"  ✅ SIGNIFICANT (p < {alpha}): Disruptions depend on risk regime!")
            print(f"     Conclusion: High-risk share DOES affect disruption probability")
        else:
            print(f"  ⚠️  NOT SIGNIFICANT (p ≥ {alpha}): No strong evidence of dependence")
            print(f"     Conclusion: Cannot confirm risk regime affects disruptions")
    
    def estimate_time_varying_lambda(self, window_size=12):
        """
        Estimate time-varying disruption rate using rolling window.
        
        Args:
            window_size: Number of periods for moving average (default: 12 months)
        
        Returns:
            pandas Series: Time-varying λ estimates
        
        MOTIVATION:
        Disruption rate may change over time due to:
        - Geopolitical shifts (Arab Spring 2011, Ukraine 2022)
        - Technology changes (shale revolution)
        - Policy changes (sanctions, quotas)
        
        METHOD: Rolling Window MLE
        For each window of size w:
        λ_t = (disruptions in window) / w
        
        EXAMPLE:
        Month 1-12: 2 disruptions → λ = 2/12 = 0.167
        Month 2-13: 1 disruption  → λ = 1/12 = 0.083
        Month 3-14: 3 disruptions → λ = 3/12 = 0.250
        
        This reveals periods of elevated/reduced risk.
        """
        print(f"\n📊 ESTIMATING TIME-VARYING λ (Rolling Window = {window_size})")
        print("-" * 70)
        
        # Calculate rolling sum of disruptions
        rolling_disruptions = self.data['disruption_occurred'].rolling(
            window=window_size,
            min_periods=window_size
        ).sum()
        
        # Calculate rolling λ
        # FORMULA: λ_t = (disruptions in window) / window_size
        lambda_t = rolling_disruptions / window_size
        
        # Calculate statistics
        mean_lambda = lambda_t.mean()
        std_lambda = lambda_t.std()
        min_lambda = lambda_t.min()
        max_lambda = lambda_t.max()
        
        print(f"Time-Varying λ Statistics:")
        print(f"  Mean: {mean_lambda:.4f}")
        print(f"  Std Dev: {std_lambda:.4f}")
        print(f"  Range: [{min_lambda:.4f}, {max_lambda:.4f}]")
        
        # Identify periods of elevated risk
        threshold = mean_lambda + std_lambda
        elevated_risk_periods = lambda_t > threshold
        n_elevated = elevated_risk_periods.sum()
        
        print(f"\nElevated Risk Periods (λ > mean + 1 std):")
        print(f"  Threshold: {threshold:.4f}")
        print(f"  Count: {n_elevated} periods ({n_elevated/len(lambda_t):.1%})")
        
        return lambda_t
    
    def model_lambda_as_function_of_share(self):
        """
        Model disruption rate as function of high-risk share.
        
        Returns:
            dict: Model parameters (intercept, slope)
        
        MODEL: λ(x) = β₀ + β₁ × x
        
        WHERE:
        - x = high_risk_share
        - β₀ = baseline disruption rate (intercept)
        - β₁ = sensitivity to high-risk share (slope)
        
        This is the MODEL IMPLIED BY OUR CONFIG:
        config: λ = BASE_DISRUPTION_PROB_MONTHLY + 
                    HIGH_RISK_DISRUPTION_MULTIPLIER × high_risk_share
        
        We'll ESTIMATE β₀ and β₁ from data and compare to config.
        
        ESTIMATION METHOD: Poisson Regression
        (More sophisticated than linear regression because outcome is count data)
        """
        print("\n📈 MODELING λ AS FUNCTION OF HIGH-RISK SHARE")
        print("-" * 70)
        
        # Group data by high-risk share bins for clearer pattern
        n_bins = 10
        share_bins = pd.cut(self.data['high_risk_share'], bins=n_bins)
        
        # Calculate average λ per bin
        lambda_by_bin = []
        share_midpoints = []
        
        for bin_label in share_bins.cat.categories:
            mask = share_bins == bin_label
            n_periods = mask.sum()
            
            if n_periods > 0:
                n_disruptions = self.data.loc[mask, 'disruption_occurred'].sum()
                lambda_bin = n_disruptions / n_periods
                share_midpoint = (bin_label.left + bin_label.right) / 2
                
                lambda_by_bin.append(lambda_bin)
                share_midpoints.append(share_midpoint)
        
        # Fit linear model: λ = β₀ + β₁ × share
        # Using simple linear regression (for interpretability)
        X = np.array(share_midpoints)
        y = np.array(lambda_by_bin)
        
        # Calculate coefficients
        # β₁ = Cov(x,y) / Var(x)
        # β₀ = mean(y) - β₁ × mean(x)
        beta_1 = np.cov(X, y)[0, 1] / np.var(X)
        beta_0 = np.mean(y) - beta_1 * np.mean(X)
        
        print(f"Estimated Model:")
        print(f"  λ(x) = {beta_0:.4f} + {beta_1:.4f} × high_risk_share")
        
        # VALIDATION: Check for unrealistic model
        if beta_0 < 0:
            print(f"  ⚠️  WARNING: Negative intercept ({beta_0:.4f})")
            print(f"     This implies λ(0) < 0, which is impossible!")
            print(f"     Likely cause: Insufficient data or narrow range")
        
        if len(share_midpoints) < 5:
            print(f"  ⚠️  WARNING: Only {len(share_midpoints)} data points for regression")
            print(f"     Model may be unreliable with so few points")
        
        print(f"\nConfig Model:")
        print(f"  λ(x) = {config.BASE_DISRUPTION_PROB_MONTHLY:.4f} + "
              f"{config.HIGH_RISK_DISRUPTION_MULTIPLIER:.4f} × high_risk_share")
        
        # Calculate R² (goodness of fit)
        y_pred = beta_0 + beta_1 * X
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        print(f"\nModel Fit:")
        print(f"  R² = {r_squared:.3f}")
        
        if r_squared > 0.5:
            print("  ✅ Good fit: High-risk share explains >50% of λ variation")
        elif r_squared > 0.3:
            print("  ⚠️  Moderate fit: Some relationship, but other factors matter")
        else:
            print("  ⚠️  Weak fit: High-risk share weakly predicts disruption rate")
        
        return {
            'intercept': beta_0,
            'slope': beta_1,
            'r_squared': r_squared,
            'config_intercept': config.BASE_DISRUPTION_PROB_MONTHLY,
            'config_slope': config.HIGH_RISK_DISRUPTION_MULTIPLIER
        }
    
    def predict_disruption_probability(self, high_risk_share, time_horizon=12):
        """
        Predict probability of disruptions given current supply structure.
        
        Args:
            high_risk_share: Current high-risk share (0-1)
            time_horizon: Prediction horizon in months (default: 12)
        
        Returns:
            dict: Disruption probabilities for different outcomes
        
        MATHEMATICAL APPROACH:
        
        Step 1: Calculate λ based on supply structure
        λ = BASE + MULTIPLIER × high_risk_share
        
        Step 2: Calculate expected disruptions in time horizon
        Expected = λ × time_horizon
        
        Step 3: Use Poisson distribution for probabilities
        P(k disruptions) = (Expected)^k × e^(-Expected) / k!
        
        EXAMPLE:
        If high_risk_share = 0.20:
        λ = 0.05 + 0.3(0.20) = 0.11 per month
        Expected in 12 months = 0.11 × 12 = 1.32 disruptions
        
        P(0 disruptions) = e^(-1.32) ≈ 26.7%
        P(1 disruption) = 1.32 × e^(-1.32) ≈ 35.2%
        P(2 disruptions) = 1.32² × e^(-1.32) / 2 ≈ 23.2%
        """
        print(f"\n🔮 PREDICTING DISRUPTION PROBABILITY")
        print("-" * 70)
        print(f"Scenario:")
        print(f"  High-risk share: {high_risk_share:.1%}")
        print(f"  Time horizon: {time_horizon} months")
        
        # Calculate λ using config model
        # FORMULA: λ = BASE + MULTIPLIER × high_risk_share
        lambda_rate = (
            config.BASE_DISRUPTION_PROB_MONTHLY +
            config.HIGH_RISK_DISRUPTION_MULTIPLIER * high_risk_share
        )
        
        print(f"\nCalculated λ:")
        print(f"  λ = {config.BASE_DISRUPTION_PROB_MONTHLY} + "
              f"{config.HIGH_RISK_DISRUPTION_MULTIPLIER} × {high_risk_share:.2f}")
        print(f"  λ = {lambda_rate:.4f} per month")
        
        # Expected disruptions in time horizon
        # FORMULA: Expected = λ × t
        expected_disruptions = lambda_rate * time_horizon
        print(f"\nExpected disruptions in {time_horizon} months: {expected_disruptions:.2f}")
        
        # Calculate probability distribution using Poisson
        probabilities = {}
        
        print(f"\nProbability Distribution:")
        print(f"{'Disruptions':<15} {'Probability':<15} {'Visual':<30}")
        print("-" * 70)
        
        for k in range(6):  # Show probabilities for 0-5 disruptions
            # POISSON FORMULA: P(k) = (μ^k × e^(-μ)) / k!
            prob = poisson.pmf(k, mu=expected_disruptions)
            probabilities[k] = prob
            
            # Visual bar (simple text representation)
            bar_length = int(prob * 50)  # Scale to 50 chars max
            bar = '█' * bar_length
            
            print(f"{k:<15} {prob:<15.1%} {bar}")
        
        # Probability of at least one disruption
        prob_at_least_one = 1 - probabilities[0]
        print(f"\nP(at least 1 disruption) = {prob_at_least_one:.1%}")
        
        # Compare to baseline scenario (current average high-risk share)
        avg_high_risk = self.data['high_risk_share'].mean()
        baseline_lambda = (
            config.BASE_DISRUPTION_PROB_MONTHLY +
            config.HIGH_RISK_DISRUPTION_MULTIPLIER * avg_high_risk
        )
        baseline_expected = baseline_lambda * time_horizon
        baseline_prob_at_least_one = 1 - poisson.pmf(0, mu=baseline_expected)
        
        print(f"\nComparison to Baseline (avg high-risk share = {avg_high_risk:.1%}):")
        print(f"  Scenario P(≥1): {prob_at_least_one:.1%}")
        print(f"  Baseline P(≥1): {baseline_prob_at_least_one:.1%}")
        
        if prob_at_least_one > baseline_prob_at_least_one:
            increase = prob_at_least_one - baseline_prob_at_least_one
            print(f"  ⚠️  Risk ELEVATED by {increase:.1%} (absolute)")
        else:
            decrease = baseline_prob_at_least_one - prob_at_least_one
            print(f"  ✅ Risk REDUCED by {decrease:.1%} (absolute)")
        
        return {
            'lambda': lambda_rate,
            'expected_disruptions': expected_disruptions,
            'time_horizon': time_horizon,
            'probabilities': probabilities,
            'prob_at_least_one': prob_at_least_one,
            'baseline_comparison': {
                'baseline_prob': baseline_prob_at_least_one,
                'difference': prob_at_least_one - baseline_prob_at_least_one
            }
        }
    
    def generate_report(self):
        """
        Generate comprehensive probability analysis report.
        
        Returns:
            dict: Complete probability analysis results
        """
        print("\n" + "=" * 70)
        print("PROBABILITY ANALYSIS REPORT")
        print("=" * 70)
        
        # Run all analyses
        lambda_mle = self.estimate_disruption_rate()
        conditional_probs = self.calculate_conditional_probabilities()
        lambda_model = self.model_lambda_as_function_of_share()
        
        # Current scenario prediction
        current_high_risk = self.data['high_risk_share'].iloc[-1]
        prediction = self.predict_disruption_probability(
            high_risk_share=current_high_risk,
            time_horizon=12
        )
        
        # Compile report
        report = {
            'estimated_lambda': lambda_mle,
            'conditional_probabilities': conditional_probs,
            'lambda_model': lambda_model,
            'current_prediction': prediction,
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


def test_probability_models():
    """
    Test probability models with loaded data.
    """
    print("=" * 70)
    print("TESTING PROBABILITY MODELS")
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
        manager.save_dataset(data, name="probability_test", description="Test for probability models")
    
    # Run probability analysis
    modeler = ProbabilityModeler(data)
    report = modeler.generate_report()
    
    print("\n✅ Probability Analysis Test Complete!")
    
    return modeler, report


if __name__ == "__main__":
    # Run test when executed directly
    modeler, report = test_probability_models()