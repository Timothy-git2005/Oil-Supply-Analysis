"""
real_data_generator.py

DATA-DRIVEN OIL SUPPLY RISK ANALYSIS

This module does NOT use hardcoded disruption events.
Instead, it DETECTS disruptions automatically by analyzing actual production data:
- Month-over-month production drops
- Deviations from rolling averages
- Percentage declines from recent peaks

All numbers come directly from EIA data - nothing invented.

Author: Oil Risk Analysis Team
"""

import pandas as pd
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')


# =============================================================================
# COUNTRY CLASSIFICATION
# =============================================================================

COUNTRY_CLASSIFICATIONS = {
    # OPEC Core (historically stable, strategic spare capacity)
    'SAU': {'category': 'opec_core', 'name': 'Saudi Arabia'},
    'ARE': {'category': 'opec_core', 'name': 'United Arab Emirates'},
    'KWT': {'category': 'opec_core', 'name': 'Kuwait'},
    'QAT': {'category': 'opec_core', 'name': 'Qatar'},
    
    # High Risk (conflict zones, sanctions targets, unstable)
    'LBY': {'category': 'high_risk', 'name': 'Libya'},
    'VEN': {'category': 'high_risk', 'name': 'Venezuela'},
    'NGA': {'category': 'high_risk', 'name': 'Nigeria'},
    'IRQ': {'category': 'high_risk', 'name': 'Iraq'},
    'IRN': {'category': 'high_risk', 'name': 'Iran'},
    'AGO': {'category': 'high_risk', 'name': 'Angola'},
    
    # Non-OPEC Stable (market-driven, reliable infrastructure)
    'USA': {'category': 'non_opec_stable', 'name': 'United States'},
    'CAN': {'category': 'non_opec_stable', 'name': 'Canada'},
    'BRA': {'category': 'non_opec_stable', 'name': 'Brazil'},
    'NOR': {'category': 'non_opec_stable', 'name': 'Norway'},
    'GBR': {'category': 'non_opec_stable', 'name': 'United Kingdom'},
    'CHN': {'category': 'non_opec_stable', 'name': 'China'},
    'MEX': {'category': 'non_opec_stable', 'name': 'Mexico'},
    'RUS': {'category': 'non_opec_stable', 'name': 'Russia'},
}

CATEGORIES = ['opec_core', 'non_opec_stable', 'high_risk']


# =============================================================================
# DISRUPTION DETECTION PARAMETERS
# =============================================================================

DISRUPTION_PARAMS = {
    # A disruption is detected when BOTH conditions are met:
    # 1. Month-over-month drop exceeds this threshold
    'mom_drop_threshold': 0.10,  # 10% month-over-month drop
    
    # 2. AND drop from 6-month rolling average exceeds this
    'rolling_avg_deviation': 0.15,  # 15% below 6-month average
    
    # OR: Severe drop from peak (regardless of other conditions)
    'severe_peak_drop': 0.30,  # 30% below recent peak = automatic disruption
    
    # Rolling window size for average calculation
    'rolling_window': 6,  # 6 months
    
    # Severity calculation (1-10 scale based on % drop)
    'severity_thresholds': [
        (0.10, 3),   # 10% drop = severity 3
        (0.15, 4),   # 15% drop = severity 4
        (0.20, 5),   # 20% drop = severity 5
        (0.30, 6),   # 30% drop = severity 6
        (0.40, 7),   # 40% drop = severity 7
        (0.50, 8),   # 50% drop = severity 8
        (0.70, 9),   # 70% drop = severity 9
        (0.85, 10),  # 85%+ drop = severity 10
    ],
    
    # Minimum production to consider (filter out noise from tiny producers)
    'min_production_mbpd': 0.3,  # 300,000 bpd minimum
    
    # Require disruption to persist for at least N months to count
    'min_duration_months': 1,
}


# =============================================================================
# EIA DATA PARSER (MONTHLY FORMAT)
# =============================================================================

class EIAMonthlyParser:
    """
    Parses EIA monthly data exports.
    
    Expected format:
    - Row 1: Report timestamp
    - Row 2: Headers (API, Country, Jan 1973, Feb 1973, ...)
    - Row 3+: Data with API codes like INTL.57-1-SAU-TBPD.M
    """
    
    def __init__(self, filepath):
        self.filepath = filepath
        self.raw_data = None
        self.monthly_columns = []
        self.date_index = None
        
    def parse(self):
        """Parse the EIA file and return country-level monthly production."""
        print("=" * 70)
        print("PARSING EIA MONTHLY DATA")
        print("=" * 70)
        
        # Read CSV, skip report header
        self.raw_data = pd.read_csv(self.filepath, skiprows=1)
        
        print(f"Raw data shape: {self.raw_data.shape}")
        
        # Find monthly columns (format: "Mon YYYY")
        self.monthly_columns = []
        for col in self.raw_data.columns:
            if isinstance(col, str) and len(col.split()) == 2:
                parts = col.split()
                if len(parts[0]) == 3 and parts[1].isdigit():
                    self.monthly_columns.append(col)
        
        print(f"Monthly columns found: {len(self.monthly_columns)}")
        if self.monthly_columns:
            print(f"Date range: {self.monthly_columns[0]} to {self.monthly_columns[-1]}")
        
        # Create date index
        self.date_index = pd.to_datetime(
            [col for col in self.monthly_columns], 
            format='%b %Y'
        )
        
        # Extract crude oil production by country
        # API code pattern: INTL.57-1-XXX-TBPD.M (monthly crude oil)
        country_data = {}
        
        for _, row in self.raw_data.iterrows():
            api_code = str(row.get('API', ''))
            
            # Match crude oil production (57-1) monthly (M)
            if 'INTL.57-1-' in api_code and '-TBPD.M' in api_code:
                try:
                    country_code = api_code.split('-')[2]
                    
                    if country_code in COUNTRY_CLASSIFICATIONS:
                        # Extract monthly values
                        values = []
                        for col in self.monthly_columns:
                            try:
                                val = float(row[col])
                                if np.isnan(val):
                                    val = None
                                else:
                                    val = val / 1000  # Convert to million bpd
                            except (ValueError, TypeError):
                                val = None
                            values.append(val)
                        
                        country_data[country_code] = pd.Series(
                            values, 
                            index=self.date_index,
                            name=country_code
                        )
                        
                        # Count valid data points
                        valid_count = sum(1 for v in values if v is not None)
                        print(f"  ✓ {country_code} ({COUNTRY_CLASSIFICATIONS[country_code]['name']}): "
                              f"{valid_count} months of data")
                
                except (IndexError, ValueError) as e:
                    pass
        
        # Check for missing countries
        found = set(country_data.keys())
        needed = set(COUNTRY_CLASSIFICATIONS.keys())
        missing = needed - found
        
        if missing:
            print(f"\n  ⚠ Missing countries: {missing}")
        else:
            print(f"\n  ✓ All {len(needed)} countries found!")
        
        return country_data


# =============================================================================
# DISRUPTION DETECTOR
# =============================================================================

class DisruptionDetector:
    """
    Detects supply disruptions from actual production data.
    
    A disruption is detected when production:
    1. Drops significantly month-over-month
    2. Falls well below its rolling average
    3. Declines significantly from recent peak
    
    Severity is calculated from the magnitude of the drop.
    """
    
    def __init__(self, params=None):
        self.params = params or DISRUPTION_PARAMS
        
    def detect_country_disruptions(self, production_series, country_code):
        """
        Detect disruptions for a single country.
        
        Detection logic:
        - Disruption if: (MoM drop > threshold AND below rolling average)
        - OR: Severe drop from peak (automatic disruption)
        
        Args:
            production_series: pd.Series of monthly production
            country_code: Country code (e.g., 'SAU')
        
        Returns:
            DataFrame with disruption events
        """
        if production_series is None or len(production_series) == 0:
            return pd.DataFrame()
        
        # Forward fill missing values for calculations
        prod = production_series.fillna(method='ffill')
        
        # Skip if production is too low
        avg_prod = prod.mean()
        if pd.isna(avg_prod) or avg_prod < self.params['min_production_mbpd']:
            return pd.DataFrame()
        
        # Calculate indicators
        window = self.params.get('rolling_window', 6)
        mom_change = prod.pct_change()  # Month-over-month change
        rolling_avg = prod.rolling(window=window, min_periods=3).mean()
        rolling_deviation = (prod - rolling_avg) / rolling_avg
        rolling_peak = prod.rolling(window=12, min_periods=3).max()
        peak_deviation = (prod - rolling_peak) / rolling_peak
        
        # Detect disruptions
        disruptions = []
        
        for date in prod.index:
            mom = mom_change.get(date)
            roll_dev = rolling_deviation.get(date)
            peak_dev = peak_deviation.get(date)
            current_prod = prod.get(date)
            avg = rolling_avg.get(date)
            
            if pd.isna(mom) or pd.isna(current_prod) or pd.isna(avg):
                continue
            
            # Skip very low production periods
            if current_prod < self.params['min_production_mbpd']:
                continue
            
            is_disruption = False
            drop_magnitude = 0
            trigger = None
            
            # Condition 1: Large MoM drop AND below rolling average
            has_mom_drop = mom < -self.params['mom_drop_threshold']
            has_avg_deviation = roll_dev is not None and roll_dev < -self.params['rolling_avg_deviation']
            
            if has_mom_drop and has_avg_deviation:
                is_disruption = True
                drop_magnitude = max(abs(mom), abs(roll_dev) if roll_dev else 0)
                trigger = 'mom_and_below_avg'
            
            # Condition 2: Severe drop from peak (automatic disruption)
            if peak_dev is not None and peak_dev < -self.params['severe_peak_drop']:
                is_disruption = True
                drop_magnitude = max(drop_magnitude, abs(peak_dev))
                trigger = trigger or 'severe_peak_drop'
            
            if is_disruption:
                # Calculate severity (1-10)
                severity = 1
                for threshold, sev in self.params['severity_thresholds']:
                    if drop_magnitude >= threshold:
                        severity = sev
                
                disruptions.append({
                    'date': date,
                    'country': country_code,
                    'country_name': COUNTRY_CLASSIFICATIONS[country_code]['name'],
                    'category': COUNTRY_CLASSIFICATIONS[country_code]['category'],
                    'production_mbpd': current_prod,
                    'mom_change_pct': mom * 100 if mom else 0,
                    'rolling_avg_mbpd': avg,
                    'deviation_from_avg_pct': roll_dev * 100 if roll_dev else 0,
                    'peak_12m_mbpd': rolling_peak.get(date),
                    'deviation_from_peak_pct': peak_dev * 100 if peak_dev else 0,
                    'drop_magnitude': drop_magnitude,
                    'severity': severity,
                    'trigger': trigger
                })
        
        return pd.DataFrame(disruptions)
    
    def detect_all_disruptions(self, country_data):
        """
        Detect disruptions for all countries.
        
        Args:
            country_data: Dict of {country_code: production_series}
        
        Returns:
            DataFrame with all disruption events
        """
        print("\n" + "=" * 70)
        print("DETECTING SUPPLY DISRUPTIONS FROM PRODUCTION DATA")
        print("=" * 70)
        print(f"\nDetection parameters:")
        print(f"  - Month-over-month drop threshold: {self.params['mom_drop_threshold']*100:.0f}%")
        print(f"  - Rolling average deviation threshold: {self.params['rolling_avg_deviation']*100:.0f}%")
        print(f"  - Severe peak drop (auto-trigger): {self.params['severe_peak_drop']*100:.0f}%")
        
        all_disruptions = []
        
        for country_code, series in country_data.items():
            disruptions = self.detect_country_disruptions(series, country_code)
            if len(disruptions) > 0:
                all_disruptions.append(disruptions)
                print(f"\n  {country_code} ({COUNTRY_CLASSIFICATIONS[country_code]['name']}): "
                      f"{len(disruptions)} disruption events detected")
                
                # Show top 3 most severe
                top_events = disruptions.nlargest(3, 'severity')
                for _, event in top_events.iterrows():
                    print(f"    - {event['date'].strftime('%Y-%m')}: "
                          f"severity {event['severity']}, "
                          f"{event['drop_magnitude']*100:.1f}% drop")
        
        if all_disruptions:
            result = pd.concat(all_disruptions, ignore_index=True)
            result = result.sort_values('date')
            
            print(f"\n{'='*70}")
            print(f"TOTAL DISRUPTIONS DETECTED: {len(result)}")
            print(f"{'='*70}")
            
            # Summary by severity
            print("\nBy Severity:")
            for sev in range(10, 0, -1):
                count = len(result[result['severity'] == sev])
                if count > 0:
                    print(f"  Severity {sev}: {count} events")
            
            return result
        else:
            return pd.DataFrame()


# =============================================================================
# MAIN GENERATOR CLASS
# =============================================================================

class RealDataGenerator:
    """
    Generates analysis-ready dataset from EIA monthly data.
    
    Key features:
    - Uses REAL monthly production data (no interpolation needed)
    - DETECTS disruptions from actual production drops
    - Calculates severity from magnitude of drops
    - No hardcoded events - everything from data
    """
    
    def __init__(self, eia_filepath, start_date=None, end_date=None):
        """
        Initialize generator.
        
        Args:
            eia_filepath: Path to EIA monthly CSV
            start_date: Optional start date filter (default: use all data)
            end_date: Optional end date filter (default: use all data)
        """
        self.eia_filepath = eia_filepath
        self.start_date = pd.to_datetime(start_date) if start_date else None
        self.end_date = pd.to_datetime(end_date) if end_date else None
        
        self.country_data = None
        self.disruptions = None
        self.category_data = None
        
        print("\n" + "=" * 70)
        print("REAL DATA GENERATOR - DATA-DRIVEN ANALYSIS")
        print("=" * 70)
        print(f"EIA File: {eia_filepath}")
        print(f"Date Filter: {start_date or 'earliest'} to {end_date or 'latest'}")
        print("Disruption Detection: CALCULATED from production drops")
        print("=" * 70)
    
    def _parse_eia_data(self):
        """Parse EIA file and extract country data."""
        parser = EIAMonthlyParser(self.eia_filepath)
        self.country_data = parser.parse()
        self.date_index = parser.date_index
        
        # Apply date filter if specified
        if self.start_date or self.end_date:
            for country in self.country_data:
                series = self.country_data[country]
                if self.start_date:
                    series = series[series.index >= self.start_date]
                if self.end_date:
                    series = series[series.index <= self.end_date]
                self.country_data[country] = series
            
            # Update date index
            if self.country_data:
                sample_series = list(self.country_data.values())[0]
                self.date_index = sample_series.index
        
        return self.country_data
    
    def _detect_disruptions(self):
        """Detect disruptions from production data."""
        detector = DisruptionDetector()
        self.disruptions = detector.detect_all_disruptions(self.country_data)
        return self.disruptions
    
    def _aggregate_by_category(self):
        """Aggregate production by supply category."""
        print("\n" + "=" * 70)
        print("AGGREGATING PRODUCTION BY CATEGORY")
        print("=" * 70)
        
        # Get common date range
        all_dates = set()
        for series in self.country_data.values():
            all_dates.update(series.index)
        dates = sorted(all_dates)
        
        # Aggregate by category
        category_production = {cat: pd.Series(index=dates, dtype=float) for cat in CATEGORIES}
        
        for country_code, series in self.country_data.items():
            category = COUNTRY_CLASSIFICATIONS[country_code]['category']
            
            for date in series.index:
                val = series.get(date)
                if val is not None and not np.isnan(val):
                    current = category_production[category].get(date)
                    if pd.isna(current):
                        category_production[category][date] = val
                    else:
                        category_production[category][date] = current + val
        
        # Create DataFrame
        self.category_data = pd.DataFrame(category_production)
        self.category_data = self.category_data.sort_index()
        
        # Forward fill any gaps
        self.category_data = self.category_data.fillna(method='ffill')
        
        # Print summary
        for cat in CATEGORIES:
            valid = self.category_data[cat].dropna()
            if len(valid) > 0:
                print(f"\n  {cat}:")
                print(f"    First data: {valid.index[0].strftime('%Y-%m')}")
                print(f"    Last data: {valid.index[-1].strftime('%Y-%m')}")
                print(f"    Avg production: {valid.mean():.2f} mbpd")
                print(f"    Latest: {valid.iloc[-1]:.2f} mbpd")
        
        return self.category_data
    
    def _build_analysis_dataset(self):
        """Build the final analysis dataset."""
        print("\n" + "=" * 70)
        print("BUILDING ANALYSIS DATASET")
        print("=" * 70)
        
        # Start with category production
        data = self.category_data.copy()
        
        # Add total production
        data['total_production'] = data[CATEGORIES].sum(axis=1)
        
        # Add shares
        for cat in CATEGORIES:
            data[f'{cat}_share'] = data[cat] / data['total_production']
        
        # Add disruption indicators (from detected disruptions)
        data['disruption_occurred'] = 0
        data['disruption_severity'] = 0.0
        data['disruption_countries'] = ''
        data['disruption_impact_mbpd'] = 0.0
        
        if self.disruptions is not None and len(self.disruptions) > 0:
            # Group disruptions by month
            self.disruptions['month'] = self.disruptions['date'].dt.to_period('M')
            
            for date in data.index:
                period = date.to_period('M')
                month_disruptions = self.disruptions[self.disruptions['month'] == period]
                
                if len(month_disruptions) > 0:
                    data.loc[date, 'disruption_occurred'] = 1
                    data.loc[date, 'disruption_severity'] = month_disruptions['severity'].max()
                    data.loc[date, 'disruption_countries'] = ','.join(month_disruptions['country'].unique())
                    
                    # Calculate total impact (sum of production during disruption)
                    data.loc[date, 'disruption_impact_mbpd'] = month_disruptions['production_mbpd'].sum()
        
        # Add chokepoint columns (set to 0 - would need separate data source)
        for cp in ['hormuz', 'suez', 'malacca', 'bab_el_mandeb']:
            data[f'{cp}_disruption'] = 0
        data['any_infrastructure_disruption'] = 0
        
        # Combined disruption indicator
        data['any_supply_disruption'] = data['disruption_occurred']
        
        # Time features
        data['year'] = data.index.year
        data['month'] = data.index.month
        data['period_index'] = np.arange(len(data))
        
        print(f"\nDataset shape: {data.shape}")
        print(f"Date range: {data.index[0].strftime('%Y-%m')} to {data.index[-1].strftime('%Y-%m')}")
        print(f"Total months: {len(data)}")
        print(f"Months with disruptions: {data['disruption_occurred'].sum()}")
        print(f"Disruption rate: {data['disruption_occurred'].mean()*100:.1f}%")
        
        return data
    
    def generate_full_dataset(self):
        """
        Generate complete dataset from EIA data.
        
        Returns:
            DataFrame ready for analysis
        """
        # Step 1: Parse EIA data
        self._parse_eia_data()
        
        # Step 2: Detect disruptions from production data
        self._detect_disruptions()
        
        # Step 3: Aggregate by category
        self._aggregate_by_category()
        
        # Step 4: Build analysis dataset
        data = self._build_analysis_dataset()
        
        # Final summary
        self._print_summary(data)
        
        return data
    
    def _print_summary(self, data):
        """Print comprehensive summary."""
        print("\n" + "=" * 70)
        print("DATASET GENERATION COMPLETE")
        print("=" * 70)
        
        print(f"\n📅 TIME PERIOD:")
        print(f"   {data.index[0].strftime('%B %Y')} to {data.index[-1].strftime('%B %Y')}")
        print(f"   {len(data)} months ({len(data)/12:.1f} years)")
        
        print(f"\n🛢️  PRODUCTION (million bpd):")
        print(f"   OPEC Core:      {data['opec_core'].mean():.2f} avg, "
              f"{data['opec_core'].iloc[-1]:.2f} latest")
        print(f"   Non-OPEC:       {data['non_opec_stable'].mean():.2f} avg, "
              f"{data['non_opec_stable'].iloc[-1]:.2f} latest")
        print(f"   High-Risk:      {data['high_risk'].mean():.2f} avg, "
              f"{data['high_risk'].iloc[-1]:.2f} latest")
        print(f"   Total:          {data['total_production'].mean():.2f} avg, "
              f"{data['total_production'].iloc[-1]:.2f} latest")
        
        print(f"\n📊 SUPPLY SHARES:")
        print(f"   OPEC Core:      {data['opec_core_share'].mean()*100:.1f}%")
        print(f"   Non-OPEC:       {data['non_opec_stable_share'].mean()*100:.1f}%")
        print(f"   High-Risk:      {data['high_risk_share'].mean()*100:.1f}%")
        
        print(f"\n⚡ DISRUPTIONS (detected from production drops):")
        print(f"   Total events:   {data['disruption_occurred'].sum()}")
        print(f"   Rate:           {data['disruption_occurred'].mean()*100:.1f}% of months")
        
        if data['disruption_occurred'].sum() > 0:
            avg_severity = data.loc[data['disruption_occurred']==1, 'disruption_severity'].mean()
            max_severity = data['disruption_severity'].max()
            print(f"   Avg severity:   {avg_severity:.1f}")
            print(f"   Max severity:   {max_severity:.0f}")
            
            # Top 5 most severe months
            print(f"\n   Top 5 most severe disruption months:")
            top_months = data.nlargest(5, 'disruption_severity')
            for idx, row in top_months.iterrows():
                if row['disruption_severity'] > 0:
                    print(f"     {idx.strftime('%Y-%m')}: severity {row['disruption_severity']:.0f}, "
                          f"countries: {row['disruption_countries']}")
        
        print(f"\n📋 COLUMNS: {len(data.columns)}")
        print(f"   {list(data.columns)}")
        print("=" * 70)
    
    def get_data_summary(self, data):
        """Generate metadata summary."""
        return {
            'data_source': 'EIA International Energy Statistics (Monthly)',
            'generation_method': 'Data-driven (disruptions detected from production drops)',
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
            'disruption_stats': {
                'n_disruptions': int(data['disruption_occurred'].sum()),
                'disruption_rate': float(data['disruption_occurred'].mean()),
                'detection_method': 'Automatic detection from production drops',
                'parameters': DISRUPTION_PARAMS
            }
        }
    
    def get_detected_disruptions(self):
        """Return the detected disruptions DataFrame."""
        return self.disruptions
    
    def export_disruptions(self, output_path):
        """Export detected disruptions to CSV."""
        if self.disruptions is not None:
            self.disruptions.to_csv(output_path, index=False)
            print(f"✓ Exported {len(self.disruptions)} disruptions to {output_path}")
        else:
            print("No disruptions to export. Run generate_full_dataset() first.")


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def process_eia_file(filepath, start_date=None, end_date=None, output_dir='.'):
    """
    Process EIA file and generate all outputs.
    
    Args:
        filepath: Path to EIA CSV
        start_date: Optional start date
        end_date: Optional end date
        output_dir: Directory for output files
    
    Returns:
        Tuple of (data DataFrame, disruptions DataFrame)
    """
    import os
    
    generator = RealDataGenerator(filepath, start_date, end_date)
    data = generator.generate_full_dataset()
    
    # Save outputs
    os.makedirs(output_dir, exist_ok=True)
    
    data.to_csv(os.path.join(output_dir, 'oil_supply_data.csv'))
    print(f"\n✓ Saved: {output_dir}/oil_supply_data.csv")
    
    disruptions = generator.get_detected_disruptions()
    if disruptions is not None and len(disruptions) > 0:
        disruptions.to_csv(os.path.join(output_dir, 'detected_disruptions.csv'), index=False)
        print(f"✓ Saved: {output_dir}/detected_disruptions.csv")
    
    # Save summary
    import json
    summary = generator.get_data_summary(data)
    with open(os.path.join(output_dir, 'data_summary.json'), 'w') as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"✓ Saved: {output_dir}/data_summary.json")
    
    return data, disruptions


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python real_data_generator.py <EIA_FILE.csv> [start_date] [end_date]")
        print("\nExamples:")
        print("  python real_data_generator.py eia_monthly.csv")
        print("  python real_data_generator.py eia_monthly.csv 1990-01-01 2024-12-31")
        sys.exit(1)
    
    filepath = sys.argv[1]
    start = sys.argv[2] if len(sys.argv) > 2 else None
    end = sys.argv[3] if len(sys.argv) > 3 else None
    
    data, disruptions = process_eia_file(filepath, start, end)
