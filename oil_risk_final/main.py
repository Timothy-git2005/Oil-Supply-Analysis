"""
main.py

OIL SUPPLY RISK ANALYSIS - COMMAND LINE INTERFACE

Entry point for running analyses, generating data, and creating visualizations.

Usage:
    python main.py                              # Interactive menu
    python main.py --generate-synthetic         # Generate synthetic data
    python main.py --generate-real EIA.csv      # Generate from real EIA data
    python main.py --full-pipeline              # Run complete analysis
    python main.py --analyze                    # Run analysis on existing data
    python main.py --list                       # List available datasets

Author: Oil Risk Analysis Team
"""

import argparse
import sys
import os

# Add project root to path for imports
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import modules
from data.config import PROJECT_NAME, VERSION
from data.synthetic_generator import SyntheticDataGenerator
from data.real_data_generator import RealDataGenerator
from data.data_manager import DataManager
from core.structural_analysis import StructuralAnalyzer
from core.probability_models import ProbabilityModeler
from core.risk_index import RiskIndexCalculator
from core.scenario_builder import ScenarioBuilder

# Import visualization (optional - may not be needed for headless operation)
try:
    from visualization.plots import RiskVisualizer
    HAS_VISUALIZER = True
except ImportError:
    HAS_VISUALIZER = False


class OilRiskAnalysisPipeline:
    """
    Master pipeline for oil supply risk analysis.
    
    Coordinates all modules to provide end-to-end analysis capability.
    Supports BOTH synthetic and real (EIA) data sources.
    """
    
    def __init__(self):
        """Initialize pipeline."""
        self.data_manager = DataManager()
        self.data = None
        self.metadata = None
        
        print("=" * 70)
        print(f"{PROJECT_NAME} v{VERSION}")
        print("=" * 70)
    
    # =========================================================================
    # DATA GENERATION METHODS
    # =========================================================================
    
    def generate_synthetic_data(self, start_date='2010-01-01', end_date='2025-01-01', 
                                save_name='synthetic_baseline'):
        """
        Generate synthetic oil supply data.
        
        Args:
            start_date: Start date for data generation
            end_date: End date for data generation
            save_name: Name for saved dataset
        
        Returns:
            DataFrame: Generated data
        """
        print("\n" + "=" * 70)
        print("GENERATING SYNTHETIC DATA")
        print("=" * 70)
        
        generator = SyntheticDataGenerator(start_date=start_date, end_date=end_date)
        data = generator.generate_full_dataset()
        
        # Save the data
        self.data_manager.save_dataset(
            data=data,
            name=save_name,
            description=f"Synthetic oil supply data from {start_date} to {end_date}",
            version=1
        )
        
        self.data = data
        _, self.metadata = self.data_manager.load_dataset(save_name)
        
        print(f"\n✅ Synthetic data generated and saved as '{save_name}'")
        return data
    
    def generate_real_data(self, eia_filepath, start_date=None, end_date=None,
                           save_name='eia_real_data'):
        """
        Generate analysis-ready data from real EIA data.
        
        Disruptions are AUTOMATICALLY DETECTED from production drops.
        
        Args:
            eia_filepath: Path to EIA CSV export file
            start_date: Optional start date filter
            end_date: Optional end date filter
            save_name: Name for saved dataset
        
        Returns:
            DataFrame: Processed real data
        """
        print("\n" + "=" * 70)
        print("GENERATING FROM REAL EIA DATA")
        print("=" * 70)
        
        if not os.path.exists(eia_filepath):
            raise FileNotFoundError(f"EIA file not found: {eia_filepath}")
        
        generator = RealDataGenerator(
            eia_filepath=eia_filepath,
            start_date=start_date,
            end_date=end_date
        )
        data = generator.generate_full_dataset()
        
        # Save the data
        self.data_manager.save_dataset(
            data=data,
            name=save_name,
            description=f"Real EIA data with auto-detected disruptions",
            version=1
        )
        
        self.data = data
        _, self.metadata = self.data_manager.load_dataset(save_name)
        
        print(f"\n✅ Real data processed and saved as '{save_name}'")
        return data
    
    # =========================================================================
    # DATA LOADING
    # =========================================================================
    
    def load_data(self, dataset_name=None):
        """
        Load existing dataset.
        
        Args:
            dataset_name: Name of dataset to load (None = load latest)
        
        Returns:
            DataFrame: Loaded data
        """
        print("\n" + "=" * 70)
        print("LOADING DATA")
        print("=" * 70)
        
        try:
            self.data, self.metadata = self.data_manager.load_dataset(dataset_name)
            print(f"\n✅ Loaded dataset: {self.metadata['dataset_info']['name']}")
            print(f"   Rows: {self.metadata['dataset_info']['rows']}")
            return self.data
        except FileNotFoundError:
            print("\n⚠️  No existing data found.")
            print("   Run with --generate-synthetic or --generate-real to create data")
            return None
    
    # =========================================================================
    # ANALYSIS METHODS
    # =========================================================================
    
    def run_structural_analysis(self):
        """Run structural analysis on loaded data."""
        if self.data is None:
            print("⚠️  No data loaded. Load or generate data first.")
            return None
        
        print("\n" + "=" * 70)
        print("STRUCTURAL ANALYSIS")
        print("=" * 70)
        
        analyzer = StructuralAnalyzer(self.data)
        report = analyzer.generate_report()
        
        print(f"\n✅ Structural analysis complete")
        return report
    
    def run_probability_analysis(self):
        """Run probability analysis on loaded data."""
        if self.data is None:
            print("⚠️  No data loaded. Load or generate data first.")
            return None
        
        print("\n" + "=" * 70)
        print("PROBABILITY ANALYSIS")
        print("=" * 70)
        
        modeler = ProbabilityModeler(self.data)
        report = modeler.generate_report()
        
        print(f"\n✅ Probability analysis complete")
        return report
    
    def calculate_risk_index(self):
        """Calculate composite risk index."""
        if self.data is None:
            print("⚠️  No data loaded. Load or generate data first.")
            return None
        
        print("\n" + "=" * 70)
        print("COMPOSITE RISK INDEX")
        print("=" * 70)
        
        calculator = RiskIndexCalculator(self.data)
        report = calculator.generate_report()
        
        print(f"\n✅ Risk index calculation complete")
        return report
    
    def run_scenario_analysis(self):
        """Run combinatorial scenario analysis."""
        if self.data is None:
            print("⚠️  No data loaded. Load or generate data first.")
            return None
        
        print("\n" + "=" * 70)
        print("SCENARIO ANALYSIS")
        print("=" * 70)
        
        builder = ScenarioBuilder(self.data)
        report = builder.generate_report()
        
        # Display top scenarios
        builder.display_all_scenarios(report['results'], top_n=10)
        
        print(f"\n✅ Scenario analysis complete")
        return report
    
    def generate_visualizations(self, risk_report=None, scenario_report=None):
        """Generate all visualizations."""
        if not HAS_VISUALIZER:
            print("⚠️  Visualization module not available. Skipping plots.")
            return
        
        if self.data is None:
            print("⚠️  No data loaded. Load or generate data first.")
            return
        
        print("\n" + "=" * 70)
        print("GENERATING VISUALIZATIONS")
        print("=" * 70)
        
        viz = RiskVisualizer()
        
        composite_risk = risk_report['time_series'] if risk_report else None
        scenario_results = scenario_report['results'] if scenario_report else None
        
        viz.generate_all_plots(
            data=self.data,
            composite_risk=composite_risk,
            scenario_results=scenario_results
        )
        
        print(f"\n✅ Visualizations complete")
    
    # =========================================================================
    # FULL PIPELINE
    # =========================================================================
    
    def run_full_pipeline(self, data_source='synthetic', eia_filepath=None,
                          use_existing_data=True):
        """
        Run complete end-to-end analysis pipeline.
        
        Args:
            data_source: 'synthetic' or 'real'
            eia_filepath: Path to EIA file (required if data_source='real')
            use_existing_data: If True, try to load existing data first
        
        Returns:
            dict: Complete analysis results
        """
        print("\n" + "=" * 70)
        print("FULL PIPELINE EXECUTION")
        print("=" * 70)
        
        # Step 1: Get data
        if use_existing_data:
            data = self.load_data()
            if data is None:
                print("\nNo existing data found. Generating new data...")
                if data_source == 'real' and eia_filepath:
                    data = self.generate_real_data(eia_filepath)
                else:
                    data = self.generate_synthetic_data()
        else:
            if data_source == 'real' and eia_filepath:
                data = self.generate_real_data(eia_filepath)
            else:
                data = self.generate_synthetic_data()
        
        # Step 2-4: Core analyses
        structural_report = self.run_structural_analysis()
        probability_report = self.run_probability_analysis()
        risk_report = self.calculate_risk_index()
        
        # Step 5: Scenario analysis
        scenario_report = self.run_scenario_analysis()
        
        # Step 6: Visualizations
        if HAS_VISUALIZER:
            self.generate_visualizations(risk_report, scenario_report)
        
        # Summary
        print("\n" + "=" * 70)
        print("PIPELINE COMPLETE - SUMMARY")
        print("=" * 70)
        print(f"Data Period: {len(self.data)} observations")
        print(f"Current Risk: {risk_report['composite_risk_index']['current']:.1f}/100 "
              f"({risk_report['composite_risk_index']['category']})")
        print(f"Scenarios Analyzed: {scenario_report['scenario_space_size']}")
        print(f"Risk Range: {scenario_report['results']['mean_risk'].min():.1f} to "
              f"{scenario_report['results']['mean_risk'].max():.1f}")
        print("=" * 70)
        
        return {
            'structural': structural_report,
            'probability': probability_report,
            'risk': risk_report,
            'scenarios': scenario_report
        }


# =============================================================================
# INTERACTIVE MENU
# =============================================================================

def interactive_menu():
    """Interactive menu for user-friendly operation."""
    pipeline = OilRiskAnalysisPipeline()
    
    while True:
        print("\n" + "=" * 70)
        print("OIL SUPPLY RISK ANALYSIS - INTERACTIVE MENU")
        print("=" * 70)
        print("\n--- Data Generation ---")
        print("1. Generate Synthetic Data")
        print("2. Generate from Real EIA Data (auto-detect disruptions)")
        print("3. Load Existing Dataset")
        print("4. List Available Datasets")
        print("\n--- Analysis ---")
        print("5. Run Structural Analysis")
        print("6. Run Probability Analysis")
        print("7. Calculate Risk Index")
        print("8. Run Scenario Analysis")
        print("9. Generate Visualizations")
        print("\n--- Full Pipeline ---")
        print("10. Run Full Pipeline (Synthetic)")
        print("11. Run Full Pipeline (Real EIA Data)")
        print("\n0. Exit")
        
        choice = input("\nEnter your choice (0-11): ").strip()
        
        try:
            if choice == '1':
                start = input("Start date (YYYY-MM-DD) [2010-01-01]: ").strip() or '2010-01-01'
                end = input("End date (YYYY-MM-DD) [2025-01-01]: ").strip() or '2025-01-01'
                name = input("Dataset name [synthetic_baseline]: ").strip() or 'synthetic_baseline'
                pipeline.generate_synthetic_data(start, end, name)
                
            elif choice == '2':
                eia_file = input("Path to EIA CSV file: ").strip()
                if not eia_file:
                    print("⚠️  EIA file path is required!")
                    continue
                if not os.path.exists(eia_file):
                    print(f"⚠️  File not found: {eia_file}")
                    continue
                name = input("Dataset name [eia_real_data]: ").strip() or 'eia_real_data'
                pipeline.generate_real_data(eia_file, save_name=name)
                
            elif choice == '3':
                name = input("Dataset name (leave blank for latest): ").strip() or None
                pipeline.load_data(name)
                
            elif choice == '4':
                pipeline.data_manager.list_datasets()
            
            elif choice == '5':
                pipeline.run_structural_analysis()
                
            elif choice == '6':
                pipeline.run_probability_analysis()
                
            elif choice == '7':
                pipeline.calculate_risk_index()
                
            elif choice == '8':
                pipeline.run_scenario_analysis()
                
            elif choice == '9':
                risk_report = pipeline.calculate_risk_index()
                scenario_report = pipeline.run_scenario_analysis()
                pipeline.generate_visualizations(risk_report, scenario_report)
            
            elif choice == '10':
                use_existing = input("Use existing data if available? (y/n) [y]: ").strip().lower()
                pipeline.run_full_pipeline(
                    data_source='synthetic',
                    use_existing_data=(use_existing != 'n')
                )
                
            elif choice == '11':
                eia_file = input("Path to EIA CSV file: ").strip()
                if not eia_file or not os.path.exists(eia_file):
                    print("⚠️  Valid EIA file path is required!")
                    continue
                pipeline.run_full_pipeline(
                    data_source='real',
                    eia_filepath=eia_file,
                    use_existing_data=False
                )
                
            elif choice == '0':
                print("\nExiting... Goodbye!")
                break
                
            else:
                print("\n⚠️  Invalid choice. Please enter 0-11.")
        
        except Exception as e:
            print(f"\n❌ Error: {e}")
        
        input("\nPress Enter to continue...")


# =============================================================================
# COMMAND LINE INTERFACE
# =============================================================================

def main():
    """Main entry point with argument parsing."""
    parser = argparse.ArgumentParser(
        description='Oil Supply Risk Analysis Pipeline',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                                    Interactive menu (default)
  python main.py --generate-synthetic               Generate synthetic data
  python main.py --generate-real data/eia.csv       Generate from EIA data
  python main.py --full-pipeline                    Run full analysis (synthetic)
  python main.py --full-pipeline --eia-file X.csv   Run full analysis (real data)
  python main.py --analyze --dataset my_data        Analyze specific dataset
  python main.py --list                             List available datasets
        """
    )
    
    # Data generation
    parser.add_argument('--generate-synthetic', action='store_true',
                       help='Generate synthetic data')
    parser.add_argument('--generate-real', type=str, metavar='EIA_FILE',
                       help='Generate from real EIA CSV file')
    
    # Analysis
    parser.add_argument('--full-pipeline', action='store_true',
                       help='Run complete end-to-end pipeline')
    parser.add_argument('--analyze', action='store_true',
                       help='Run core analyses')
    parser.add_argument('--scenarios', action='store_true',
                       help='Run scenario analysis')
    parser.add_argument('--visualize', action='store_true',
                       help='Generate visualizations')
    
    # Options
    parser.add_argument('--dataset', type=str, default=None,
                       help='Dataset name to load')
    parser.add_argument('--eia-file', type=str, default=None,
                       help='EIA file for --full-pipeline with real data')
    parser.add_argument('--start-date', type=str, default='2010-01-01',
                       help='Start date (default: 2010-01-01)')
    parser.add_argument('--end-date', type=str, default='2024-12-31',
                       help='End date (default: 2024-12-31)')
    parser.add_argument('--save-name', type=str, default=None,
                       help='Name for saved dataset')
    
    # Utility
    parser.add_argument('--list', action='store_true',
                       help='List available datasets')
    parser.add_argument('--interactive', action='store_true',
                       help='Run interactive menu')
    
    args = parser.parse_args()
    
    # No arguments = interactive menu
    if len(sys.argv) == 1:
        interactive_menu()
        return
    
    pipeline = OilRiskAnalysisPipeline()
    
    # List datasets
    if args.list:
        pipeline.data_manager.list_datasets()
        return
    
    # Interactive
    if args.interactive:
        interactive_menu()
        return
    
    # Generate synthetic
    if args.generate_synthetic:
        name = args.save_name or 'synthetic_baseline'
        pipeline.generate_synthetic_data(args.start_date, args.end_date, name)
        return
    
    # Generate from real EIA data
    if args.generate_real:
        if not os.path.exists(args.generate_real):
            print(f"❌ Error: File not found: {args.generate_real}")
            sys.exit(1)
        name = args.save_name or 'eia_real_data'
        pipeline.generate_real_data(args.generate_real, save_name=name)
        return
    
    # Full pipeline
    if args.full_pipeline:
        if args.eia_file:
            if not os.path.exists(args.eia_file):
                print(f"❌ Error: File not found: {args.eia_file}")
                sys.exit(1)
            pipeline.run_full_pipeline(
                data_source='real',
                eia_filepath=args.eia_file,
                use_existing_data=False
            )
        else:
            pipeline.run_full_pipeline(
                data_source='synthetic',
                use_existing_data=True
            )
        return
    
    # Analyze
    if args.analyze:
        pipeline.load_data(args.dataset)
        if pipeline.data is not None:
            pipeline.run_structural_analysis()
            pipeline.run_probability_analysis()
            pipeline.calculate_risk_index()
        return
    
    # Scenarios
    if args.scenarios:
        pipeline.load_data(args.dataset)
        if pipeline.data is not None:
            pipeline.run_scenario_analysis()
        return
    
    # Visualize
    if args.visualize:
        pipeline.load_data(args.dataset)
        if pipeline.data is not None:
            risk_report = pipeline.calculate_risk_index()
            scenario_report = pipeline.run_scenario_analysis()
            pipeline.generate_visualizations(risk_report, scenario_report)
        return
    
    # Default
    parser.print_help()


if __name__ == "__main__":
    main()
