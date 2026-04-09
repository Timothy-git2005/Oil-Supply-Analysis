"""
plots.py

VISUALIZATION MODULE FOR OIL SUPPLY RISK ANALYSIS

Generates publication-ready plots for:
- Production time series
- Supply composition
- Risk index trends
- Scenario heatmaps
- Disruption analysis

Author: Oil Risk Analysis Team
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from pathlib import Path
import os

# Try to import seaborn for enhanced styling
try:
    import seaborn as sns
    HAS_SEABORN = True
except ImportError:
    HAS_SEABORN = False


class RiskVisualizer:
    """
    Visualization generator for oil supply risk analysis.
    
    Produces publication-quality plots for all aspects of the analysis.
    """
    
    def __init__(self, output_dir='outputs/plots', style='seaborn-v0_8-whitegrid'):
        """
        Initialize visualizer.
        
        Args:
            output_dir: Directory for saving plots
            style: Matplotlib style to use
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Set style
        try:
            plt.style.use(style)
        except:
            plt.style.use('ggplot')
        
        # Color palette
        self.colors = {
            'opec_core': '#2E86AB',       # Blue
            'non_opec_stable': '#A23B72',  # Purple
            'high_risk': '#F18F01',        # Orange
            'total': '#1a1a1a',            # Dark gray
            'disruption': '#C73E1D',       # Red
            'low_risk': '#4CAF50',         # Green
            'moderate_risk': '#FFC107',    # Amber
            'high_risk_zone': '#F44336',   # Red
        }
        
        # Figure settings
        self.figsize = (12, 6)
        self.dpi = 150
        
        print(f"RiskVisualizer initialized. Output: {self.output_dir}")
    
    def plot_production_timeseries(self, data, save=True):
        """
        Plot production time series by category.
        
        Args:
            data: DataFrame with production columns
            save: Whether to save the plot
        
        Returns:
            matplotlib Figure
        """
        fig, axes = plt.subplots(2, 1, figsize=(14, 10), sharex=True)
        
        # Top plot: Stacked area chart
        ax1 = axes[0]
        categories = ['opec_core', 'non_opec_stable', 'high_risk']
        
        ax1.stackplot(
            data.index,
            [data[cat] for cat in categories],
            labels=['OPEC Core', 'Non-OPEC Stable', 'High Risk'],
            colors=[self.colors[cat] for cat in categories],
            alpha=0.8
        )
        ax1.set_ylabel('Production (million bpd)')
        ax1.set_title('Global Oil Production by Supply Category', fontsize=14, fontweight='bold')
        ax1.legend(loc='upper left')
        ax1.grid(True, alpha=0.3)
        
        # Bottom plot: Supply shares
        ax2 = axes[1]
        for cat, label in zip(categories, ['OPEC Core', 'Non-OPEC Stable', 'High Risk']):
            ax2.plot(
                data.index, 
                data[f'{cat}_share'] * 100,
                label=label,
                color=self.colors[cat],
                linewidth=2
            )
        
        ax2.set_ylabel('Share of Global Production (%)')
        ax2.set_xlabel('Date')
        ax2.set_title('Supply Share Trends', fontsize=14, fontweight='bold')
        ax2.legend(loc='upper right')
        ax2.grid(True, alpha=0.3)
        
        # Format x-axis
        ax2.xaxis.set_major_locator(mdates.YearLocator(5))
        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
        
        plt.tight_layout()
        
        if save:
            filepath = self.output_dir / 'production_timeseries.png'
            fig.savefig(filepath, dpi=self.dpi, bbox_inches='tight')
            print(f"  ✓ Saved: {filepath}")
        
        return fig
    
    def plot_disruption_analysis(self, data, save=True):
        """
        Plot disruption events analysis.
        
        Args:
            data: DataFrame with disruption columns
            save: Whether to save the plot
        
        Returns:
            matplotlib Figure
        """
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        
        # 1. Disruption events over time
        ax1 = axes[0, 0]
        disruption_data = data[data['disruption_occurred'] == 1]
        
        ax1.scatter(
            disruption_data.index,
            disruption_data['disruption_severity'],
            c=self.colors['disruption'],
            alpha=0.6,
            s=50
        )
        ax1.set_ylabel('Severity (1-10)')
        ax1.set_title('Disruption Events Over Time', fontweight='bold')
        ax1.grid(True, alpha=0.3)
        ax1.set_ylim(0, 11)
        
        # 2. Severity distribution
        ax2 = axes[0, 1]
        severities = disruption_data['disruption_severity'].value_counts().sort_index()
        ax2.bar(severities.index, severities.values, color=self.colors['disruption'], alpha=0.7)
        ax2.set_xlabel('Severity')
        ax2.set_ylabel('Count')
        ax2.set_title('Disruption Severity Distribution', fontweight='bold')
        ax2.grid(True, alpha=0.3)
        
        # 3. Disruptions by year
        ax3 = axes[1, 0]
        yearly_disruptions = data.groupby('year')['disruption_occurred'].sum()
        ax3.bar(yearly_disruptions.index, yearly_disruptions.values, 
                color=self.colors['high_risk'], alpha=0.7)
        ax3.set_xlabel('Year')
        ax3.set_ylabel('Number of Disruption Months')
        ax3.set_title('Annual Disruption Frequency', fontweight='bold')
        ax3.grid(True, alpha=0.3)
        ax3.tick_params(axis='x', rotation=45)
        
        # 4. Production during disruptions vs normal
        ax4 = axes[1, 1]
        normal_prod = data[data['disruption_occurred'] == 0]['total_production']
        disruption_prod = data[data['disruption_occurred'] == 1]['total_production']
        
        bp = ax4.boxplot(
            [normal_prod, disruption_prod],
            labels=['Normal', 'During Disruption'],
            patch_artist=True
        )
        bp['boxes'][0].set_facecolor(self.colors['opec_core'])
        bp['boxes'][1].set_facecolor(self.colors['disruption'])
        ax4.set_ylabel('Total Production (million bpd)')
        ax4.set_title('Production: Normal vs Disruption Periods', fontweight='bold')
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save:
            filepath = self.output_dir / 'disruption_analysis.png'
            fig.savefig(filepath, dpi=self.dpi, bbox_inches='tight')
            print(f"  ✓ Saved: {filepath}")
        
        return fig
    
    def plot_risk_index(self, data, composite_risk, save=True):
        """
        Plot composite risk index over time.
        
        Args:
            data: DataFrame with production data
            composite_risk: Series or array of risk values
            save: Whether to save the plot
        
        Returns:
            matplotlib Figure
        """
        fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)
        
        # Ensure composite_risk has same index as data
        if isinstance(composite_risk, pd.Series):
            risk_series = composite_risk
        else:
            risk_series = pd.Series(composite_risk, index=data.index)
        
        # Top: Risk index
        ax1 = axes[0]
        ax1.plot(data.index, risk_series, color=self.colors['disruption'], linewidth=1.5)
        
        # Add risk zones
        ax1.axhspan(0, 30, alpha=0.2, color=self.colors['low_risk'], label='Low Risk')
        ax1.axhspan(30, 60, alpha=0.2, color=self.colors['moderate_risk'], label='Moderate Risk')
        ax1.axhspan(60, 100, alpha=0.2, color=self.colors['high_risk_zone'], label='High Risk')
        
        ax1.set_ylabel('Composite Risk Index (0-100)')
        ax1.set_title('Oil Supply Risk Index Over Time', fontsize=14, fontweight='bold')
        ax1.legend(loc='upper right')
        ax1.set_ylim(0, 100)
        ax1.grid(True, alpha=0.3)
        
        # Bottom: High-risk share
        ax2 = axes[1]
        ax2.plot(data.index, data['high_risk_share'] * 100, 
                color=self.colors['high_risk'], linewidth=1.5)
        ax2.fill_between(data.index, data['high_risk_share'] * 100, alpha=0.3, 
                        color=self.colors['high_risk'])
        ax2.set_ylabel('High-Risk Share (%)')
        ax2.set_xlabel('Date')
        ax2.set_title('High-Risk Supply Share', fontweight='bold')
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save:
            filepath = self.output_dir / 'risk_index.png'
            fig.savefig(filepath, dpi=self.dpi, bbox_inches='tight')
            print(f"  ✓ Saved: {filepath}")
        
        return fig
    
    def plot_scenario_heatmap(self, scenario_results, save=True):
        """
        Plot scenario analysis heatmap.
        
        Args:
            scenario_results: DataFrame with scenario results
            save: Whether to save the plot
        
        Returns:
            matplotlib Figure
        """
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Create pivot table for heatmap
        # Group by disruption level and OPEC response
        if 'disruption_level' in scenario_results.columns and 'opec_response' in scenario_results.columns:
            pivot = scenario_results.pivot_table(
                values='mean_risk',
                index='disruption_level',
                columns='opec_response',
                aggfunc='mean'
            )
            
            # Create heatmap
            im = ax.imshow(pivot.values, cmap='RdYlGn_r', aspect='auto')
            
            # Add colorbar
            cbar = plt.colorbar(im, ax=ax)
            cbar.set_label('Mean Risk Index', fontsize=12)
            
            # Set ticks
            ax.set_xticks(np.arange(len(pivot.columns)))
            ax.set_yticks(np.arange(len(pivot.index)))
            ax.set_xticklabels(pivot.columns)
            ax.set_yticklabels(pivot.index)
            
            # Add labels
            ax.set_xlabel('OPEC Response', fontsize=12)
            ax.set_ylabel('Disruption Level', fontsize=12)
            ax.set_title('Scenario Risk Matrix', fontsize=14, fontweight='bold')
            
            # Add value annotations
            for i in range(len(pivot.index)):
                for j in range(len(pivot.columns)):
                    value = pivot.values[i, j]
                    ax.text(j, i, f'{value:.1f}', ha='center', va='center', 
                           fontsize=11, fontweight='bold',
                           color='white' if value > 50 else 'black')
        else:
            # Simple bar chart if columns don't exist
            if 'mean_risk' in scenario_results.columns:
                top_scenarios = scenario_results.nlargest(15, 'mean_risk')
                ax.barh(range(len(top_scenarios)), top_scenarios['mean_risk'], 
                       color=self.colors['disruption'])
                ax.set_xlabel('Mean Risk Index')
                ax.set_title('Top 15 Highest Risk Scenarios', fontweight='bold')
                ax.invert_yaxis()
        
        plt.tight_layout()
        
        if save:
            filepath = self.output_dir / 'scenario_heatmap.png'
            fig.savefig(filepath, dpi=self.dpi, bbox_inches='tight')
            print(f"  ✓ Saved: {filepath}")
        
        return fig
    
    def plot_summary_dashboard(self, data, composite_risk=None, save=True):
        """
        Generate a summary dashboard with key metrics.
        
        Args:
            data: DataFrame with all data
            composite_risk: Optional risk index series
            save: Whether to save the plot
        
        Returns:
            matplotlib Figure
        """
        fig = plt.figure(figsize=(16, 12))
        
        # Create grid
        gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
        
        # 1. Production trend (top left, spans 2 cols)
        ax1 = fig.add_subplot(gs[0, :2])
        ax1.plot(data.index, data['total_production'], color=self.colors['total'], linewidth=2)
        ax1.fill_between(data.index, data['total_production'], alpha=0.3, color=self.colors['total'])
        ax1.set_ylabel('Total Production (mbpd)')
        ax1.set_title('Global Oil Production', fontweight='bold')
        ax1.grid(True, alpha=0.3)
        
        # 2. Current production breakdown (top right)
        ax2 = fig.add_subplot(gs[0, 2])
        latest = data.iloc[-1]
        sizes = [latest['opec_core'], latest['non_opec_stable'], latest['high_risk']]
        labels = ['OPEC Core', 'Non-OPEC', 'High Risk']
        colors = [self.colors['opec_core'], self.colors['non_opec_stable'], self.colors['high_risk']]
        ax2.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
        ax2.set_title(f'Current Supply Mix\n({latest.name.strftime("%Y-%m")})', fontweight='bold')
        
        # 3. High-risk share trend (middle left)
        ax3 = fig.add_subplot(gs[1, 0])
        ax3.plot(data.index, data['high_risk_share'] * 100, color=self.colors['high_risk'], linewidth=2)
        ax3.axhline(y=20, color='red', linestyle='--', alpha=0.5, label='20% threshold')
        ax3.set_ylabel('High-Risk Share (%)')
        ax3.set_title('High-Risk Share Trend', fontweight='bold')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # 4. Disruption frequency (middle center)
        ax4 = fig.add_subplot(gs[1, 1])
        yearly = data.groupby('year')['disruption_occurred'].sum()
        ax4.bar(yearly.index, yearly.values, color=self.colors['disruption'], alpha=0.7)
        ax4.set_ylabel('Disruption Months')
        ax4.set_title('Annual Disruptions', fontweight='bold')
        ax4.tick_params(axis='x', rotation=45)
        ax4.grid(True, alpha=0.3)
        
        # 5. Key statistics (middle right)
        ax5 = fig.add_subplot(gs[1, 2])
        ax5.axis('off')
        
        stats_text = f"""
KEY STATISTICS
══════════════════════════
Time Period:
  {data.index[0].strftime('%Y-%m')} to {data.index[-1].strftime('%Y-%m')}
  ({len(data)} months)

Production:
  Average: {data['total_production'].mean():.1f} mbpd
  Latest: {data['total_production'].iloc[-1]:.1f} mbpd

Disruptions:
  Total Events: {int(data['disruption_occurred'].sum())}
  Rate: {data['disruption_occurred'].mean()*100:.1f}%

High-Risk Share:
  Average: {data['high_risk_share'].mean()*100:.1f}%
  Current: {data['high_risk_share'].iloc[-1]*100:.1f}%
"""
        ax5.text(0.1, 0.9, stats_text, transform=ax5.transAxes, 
                fontfamily='monospace', fontsize=10, verticalalignment='top')
        
        # 6. Risk index (bottom, spans all cols) if provided
        if composite_risk is not None:
            ax6 = fig.add_subplot(gs[2, :])
            if isinstance(composite_risk, pd.Series):
                risk_series = composite_risk
            else:
                risk_series = pd.Series(composite_risk, index=data.index)
            
            ax6.plot(data.index, risk_series, color=self.colors['disruption'], linewidth=2)
            ax6.axhspan(0, 30, alpha=0.15, color='green')
            ax6.axhspan(30, 60, alpha=0.15, color='yellow')
            ax6.axhspan(60, 100, alpha=0.15, color='red')
            ax6.set_ylabel('Risk Index (0-100)')
            ax6.set_xlabel('Date')
            ax6.set_title('Composite Risk Index', fontweight='bold')
            ax6.set_ylim(0, 100)
            ax6.grid(True, alpha=0.3)
        
        plt.suptitle('Oil Supply Risk Analysis Dashboard', fontsize=16, fontweight='bold', y=1.02)
        
        if save:
            filepath = self.output_dir / 'summary_dashboard.png'
            fig.savefig(filepath, dpi=self.dpi, bbox_inches='tight')
            print(f"  ✓ Saved: {filepath}")
        
        return fig
    
    def generate_all_plots(self, data, composite_risk=None, scenario_results=None):
        """
        Generate all standard plots.
        
        Args:
            data: DataFrame with production/disruption data
            composite_risk: Optional risk index series
            scenario_results: Optional scenario analysis results
        """
        print("\n" + "=" * 70)
        print("GENERATING VISUALIZATIONS")
        print("=" * 70)
        
        # 1. Production time series
        print("\n1. Production time series...")
        self.plot_production_timeseries(data)
        
        # 2. Disruption analysis
        print("2. Disruption analysis...")
        self.plot_disruption_analysis(data)
        
        # 3. Risk index (if provided)
        if composite_risk is not None:
            print("3. Risk index...")
            self.plot_risk_index(data, composite_risk)
        
        # 4. Scenario heatmap (if provided)
        if scenario_results is not None:
            print("4. Scenario heatmap...")
            self.plot_scenario_heatmap(scenario_results)
        
        # 5. Summary dashboard
        print("5. Summary dashboard...")
        self.plot_summary_dashboard(data, composite_risk)
        
        print(f"\n✅ All plots saved to: {self.output_dir}")
        plt.close('all')


# =============================================================================
# STANDALONE EXECUTION
# =============================================================================

if __name__ == "__main__":
    print("Visualization module loaded.")
    print("Use RiskVisualizer class to generate plots.")
    print("\nExample:")
    print("  viz = RiskVisualizer()")
    print("  viz.generate_all_plots(data, composite_risk, scenario_results)")
