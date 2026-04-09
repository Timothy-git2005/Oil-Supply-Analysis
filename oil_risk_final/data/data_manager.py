"""
data/data_manager.py

DATA PERSISTENCE AND MANAGEMENT

Handles saving/loading datasets with rich metadata tracking.
All datasets saved to outputs/ directory with JSON metadata.

Key Features:
- Versioned dataset storage
- Automatic metadata generation
- Quick sample files for data inspection
- List all available datasets
- Load latest or by name

Author: Oil Risk Analysis Team
"""

import pandas as pd
import numpy as np
import os
import json
from datetime import datetime
import sys

# Add parent directory to path for config import

from . import config


class DataManager:
    """
    Manages dataset persistence with metadata tracking.
    
    This class handles:
    1. Saving datasets to CSV with metadata
    2. Loading datasets by name or latest
    3. Listing available datasets
    4. Creating sample files for quick inspection
    
    All paths defined in config.py for consistency.
    """
    
    def __init__(self, base_dir=None):
        """
        Initialize data manager.
        
        Args:
            base_dir: Override base directory (defaults to config.OUTPUT_DIR)
            
        WHY CUSTOM base_dir:
        Useful for testing or different project structures.
        Most users will just use default (config.OUTPUT_DIR).
        """
        # Determine project root
        # WHY: Need to know where we are to create outputs/ folder
        self.project_root = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
        
        # Set base directory
        if base_dir is None:
            self.base_dir = os.path.join(self.project_root, config.OUTPUT_DIR)
        else:
            self.base_dir = base_dir
        
        # Create subdirectories from config
        # WHY: Keep datasets and metadata separate for organization
        self.datasets_dir = os.path.join(self.base_dir, 'datasets')
        self.metadata_dir = os.path.join(self.base_dir, 'metadata')
        
        # Create directories if they don't exist
        # WHY: Python won't create nested folders automatically
        os.makedirs(self.datasets_dir, exist_ok=True)
        os.makedirs(self.metadata_dir, exist_ok=True)
        
        print("=" * 70)
        print("DATA MANAGER INITIALIZED")
        print("=" * 70)
        print(f"Project Root: {self.project_root}")
        print(f"Output Directory: {self.base_dir}")
        print(f"Datasets: {self.datasets_dir}")
        print(f"Metadata: {self.metadata_dir}")
        print("=" * 70)
    
    def save_dataset(self, data, name, description="", version=1, config_snapshot=None):
        """
        Save dataset with comprehensive metadata.
        
        Args:
            data: pandas DataFrame to save
            name: Dataset name (without .csv extension)
            description: Human-readable description
            version: Version number (for tracking iterations)
            config_snapshot: Optional dict of config values used
            
        Returns:
            dict with file paths and metadata
            
        WHY METADATA:
        Months from now, you'll want to know:
        - When was this dataset created?
        - What parameters were used?
        - What are the key statistics?
        Metadata answers these questions.
        
        EXAMPLE:
        ```python
        manager = DataManager()
        data = generator.generate_full_dataset()
        result = manager.save_dataset(
            data=data,
            name="baseline_2010_2025",
            description="Standard simulation with default parameters",
            version=1
        )
        # Creates:
        # - outputs/datasets/baseline_2010_2025.csv
        # - outputs/metadata/baseline_2010_2025_metadata.json
        # - outputs/datasets/baseline_2010_2025_sample.csv
        ```
        """
        print(f"\n💾 SAVING DATASET: {name}")
        print("-" * 70)
        
        # Define file paths
        csv_path = os.path.join(self.datasets_dir, f"{name}.csv")
        metadata_path = os.path.join(self.metadata_dir, f"{name}_metadata.json")
        sample_path = os.path.join(self.datasets_dir, f"{name}_sample.csv")
        
        # STEP 1: Create metadata dictionary
        # WHY: Store important information about the dataset
        metadata = {
            "dataset_info": {
                "name": name,
                "description": description,
                "version": version,
                "created": datetime.now().isoformat(),
                "created_by": "SyntheticDataGenerator",
                "rows": len(data),
                "columns": len(data.columns),
                "column_names": list(data.columns)
            },
            "data_summary": self._calculate_summary_stats(data),
            "file_paths": {
                "csv": os.path.abspath(csv_path),
                "metadata": os.path.abspath(metadata_path),
                "sample": os.path.abspath(sample_path)
            }
        }
        
        # Add config snapshot if provided
        # WHY: Record exact parameters used to generate this dataset
        if config_snapshot:
            metadata["config_snapshot"] = config_snapshot
        else:
            # Capture key config values automatically
            metadata["config_snapshot"] = {
                "RANDOM_SEED": config.RANDOM_SEED,
                "BASE_PRODUCTION": config.BASE_PRODUCTION,
                "BASE_DISRUPTION_PROB_MONTHLY": config.BASE_DISRUPTION_PROB_MONTHLY,
                "RISK_WEIGHTS": config.RISK_WEIGHTS
            }
        
        # STEP 2: Save CSV file
        print(f"Saving main CSV...")
        data.to_csv(csv_path)
        file_size = os.path.getsize(csv_path) / 1024  # Convert to KB
        print(f"  ✅ CSV saved: {csv_path}")
        print(f"     Size: {file_size:.1f} KB")
        print(f"     Rows: {len(data)}, Columns: {len(data.columns)}")
        
        # STEP 3: Save metadata
        print(f"Saving metadata...")
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        print(f"  ✅ Metadata saved: {metadata_path}")
        
        # STEP 4: Save sample (first 10 rows for quick inspection)
        # WHY: CSV files can be huge - sample lets you peek without opening full file
        print(f"Saving sample (first 10 rows)...")
        data.head(10).to_csv(sample_path)
        print(f"  ✅ Sample saved: {sample_path}")
        
        print(f"\n🎉 Dataset '{name}' saved successfully!")
        print(f"   Quick inspection: Open {sample_path} in Excel")
        
        return {
            "csv_path": csv_path,
            "metadata_path": metadata_path,
            "sample_path": sample_path,
            "metadata": metadata
        }
    
    def _calculate_summary_stats(self, data):
        """
        Calculate summary statistics for metadata.
        
        Args:
            data: pandas DataFrame
            
        Returns:
            dict with summary statistics
            
        WHY THIS METHOD:
        Extract key metrics without storing entire dataset in metadata.
        Lets you quickly understand dataset without loading it.
        """
        summary = {}
        
        # Time range (if index is datetime)
        if hasattr(data.index, 'strftime'):
            summary["date_range"] = {
                "start": str(data.index[0]),
                "end": str(data.index[-1]),
                "n_periods": len(data)
            }
        
        # Production statistics (if columns exist)
        if 'total_production' in data.columns:
            summary["production"] = {
                "mean": float(data['total_production'].mean()),
                "min": float(data['total_production'].min()),
                "max": float(data['total_production'].max()),
                "std": float(data['total_production'].std())
            }
        
        # High-risk share statistics (key metric!)
        if 'high_risk_share' in data.columns:
            summary["high_risk_share"] = {
                "mean": float(data['high_risk_share'].mean()),
                "min": float(data['high_risk_share'].min()),
                "max": float(data['high_risk_share'].max()),
                "std": float(data['high_risk_share'].std())
            }
        
        # Disruption statistics
        if 'disruption_occurred' in data.columns:
            n_disruptions = int(data['disruption_occurred'].sum())
            summary["disruptions"] = {
                "count": n_disruptions,
                "rate": float(data['disruption_occurred'].mean()),
                "affected_periods": n_disruptions
            }
            
            # Severity statistics (only for disrupted periods)
            if 'disruption_severity' in data.columns and n_disruptions > 0:
                disrupted_mask = data['disruption_occurred'] == 1
                summary["disruptions"]["mean_severity"] = float(
                    data.loc[disrupted_mask, 'disruption_severity'].mean()
                )
        
        # Infrastructure statistics
        if 'any_infrastructure_disruption' in data.columns:
            summary["infrastructure"] = {
                "count": int(data['any_infrastructure_disruption'].sum()),
                "rate": float(data['any_infrastructure_disruption'].mean())
            }
        
        return summary
    
    def load_dataset(self, name=None):
        """
        Load a dataset by name or get the latest.
        
        Args:
            name: Dataset name (without .csv) or None for latest
            
        Returns:
            tuple: (data_df, metadata_dict)
            
        WHY RETURN BOTH:
        - data_df: The actual data for analysis
        - metadata_dict: Context about how it was created
        
        EXAMPLES:
        ```python
        # Load specific dataset
        data, meta = manager.load_dataset("baseline_2010_2025")
        
        # Load latest dataset (useful after crashes)
        data, meta = manager.load_dataset()
        print(f"Loaded: {meta['dataset_info']['name']}")
        ```
        """
        print(f"\n📂 LOADING DATASET")
        print("-" * 70)
        
        # STEP 1: Determine which dataset to load
        if name is None:
            name = self._find_latest_dataset()
            print(f"No name provided, loading latest: {name}")
        else:
            print(f"Loading: {name}")
        
        # STEP 2: Define file paths
        csv_path = os.path.join(self.datasets_dir, f"{name}.csv")
        metadata_path = os.path.join(self.metadata_dir, f"{name}_metadata.json")
        
        # STEP 3: Check if files exist
        if not os.path.exists(csv_path):
            available = self.list_dataset_names()
            raise FileNotFoundError(
                f"Dataset '{name}' not found in {self.datasets_dir}\n"
                f"Available datasets: {available}"
            )
        
        # STEP 4: Load metadata (if exists)
        metadata = None
        if os.path.exists(metadata_path):
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
            print(f"  ✅ Metadata loaded")
        else:
            print(f"  ⚠️  No metadata found for {name}")
        
        # STEP 5: Load CSV data
        print(f"Loading data from: {csv_path}")
        data = pd.read_csv(csv_path, index_col=0)
        
        # STEP 6: Try to parse dates in index
        # WHY: CSV loses datetime info, need to restore it
        try:
            data.index = pd.to_datetime(data.index)
            print(f"  ✅ Index parsed as datetime")
        except:
            print(f"  ℹ️  Index kept as string (not datetime)")
        
        file_size = os.path.getsize(csv_path) / 1024
        print(f"  ✅ Data loaded successfully")
        print(f"     Rows: {len(data)}, Columns: {len(data.columns)}")
        print(f"     Size: {file_size:.1f} KB")
        
        # STEP 7: Print metadata summary if available
        if metadata:
            print(f"\n📋 Dataset Info:")
            info = metadata['dataset_info']
            print(f"  Name: {info['name']}")
            print(f"  Description: {info.get('description', 'N/A')}")
            print(f"  Created: {info['created']}")
            print(f"  Version: {info.get('version', 'N/A')}")
        
        return data, metadata
    
    def _find_latest_dataset(self):
        """
        Find the most recently created dataset.
        
        Returns:
            str: Name of latest dataset (without .csv)
            
        WHY THIS METHOD:
        After generating data, you often want to just load "whatever I just made"
        without remembering the exact name.
        """
        csv_files = [
            f for f in os.listdir(self.datasets_dir)
            if f.endswith('.csv') and not f.endswith('_sample.csv')
        ]
        
        if not csv_files:
            raise FileNotFoundError(f"No datasets found in {self.datasets_dir}")
        
        # Sort by modification time (newest first)
        # WHY: Modification time = when file was created/last saved
        csv_files.sort(
            key=lambda x: os.path.getmtime(os.path.join(self.datasets_dir, x)),
            reverse=True
        )
        
        # Return name without .csv extension
        return csv_files[0].replace('.csv', '')
    
    def list_datasets(self, verbose=True):
        """
        List all available datasets with details.
        
        Args:
            verbose: If True, print details; if False, just return list
            
        Returns:
            list of dicts with dataset information
            
        WHY THIS METHOD:
        After generating many datasets, you need to know what's available.
        """
        if verbose:
            print(f"\n📋 AVAILABLE DATASETS")
            print("=" * 70)
        
        if not os.path.exists(self.datasets_dir):
            if verbose:
                print(f"No datasets directory found: {self.datasets_dir}")
            return []
        
        # Get all CSV files (excluding samples)
        csv_files = [
            f for f in os.listdir(self.datasets_dir)
            if f.endswith('.csv') and not f.endswith('_sample.csv')
        ]
        
        if not csv_files:
            if verbose:
                print("No datasets found.")
            return []
        
        datasets = []
        
        for csv_file in sorted(csv_files):
            name = csv_file.replace('.csv', '')
            csv_path = os.path.join(self.datasets_dir, csv_file)
            metadata_path = os.path.join(self.metadata_dir, f"{name}_metadata.json")
            
            # Get file info
            file_size = os.path.getsize(csv_path) / 1024  # KB
            created = datetime.fromtimestamp(os.path.getctime(csv_path))
            
            dataset_info = {
                "name": name,
                "csv_file": csv_file,
                "size_kb": file_size,
                "created": created.strftime("%Y-%m-%d %H:%M"),
                "has_metadata": os.path.exists(metadata_path)
            }
            
            # Load metadata for richer info
            if dataset_info["has_metadata"]:
                try:
                    with open(metadata_path, 'r') as f:
                        metadata = json.load(f)
                    dataset_info.update({
                        "description": metadata["dataset_info"].get("description", ""),
                        "rows": metadata["dataset_info"].get("rows", "?"),
                        "version": metadata["dataset_info"].get("version", 1)
                    })
                except:
                    pass
            
            datasets.append(dataset_info)
            
            # Print info if verbose
            if verbose:
                print(f"\n{len(datasets)}. {name}")
                print(f"   Created: {dataset_info['created']}")
                print(f"   Size: {file_size:.1f} KB")
                if "description" in dataset_info and dataset_info["description"]:
                    print(f"   Description: {dataset_info['description']}")
                if "rows" in dataset_info:
                    print(f"   Rows: {dataset_info['rows']}")
        
        if verbose:
            print(f"\n📁 Location: {self.datasets_dir}")
            print(f"Total: {len(datasets)} dataset(s)")
        
        return datasets
    
    def list_dataset_names(self):
        """
        Get list of dataset names (simple version).
        
        Returns:
            list of str: Dataset names without .csv extension
            
        WHY THIS METHOD:
        Sometimes you just need the names, not all the details.
        """
        datasets = self.list_datasets(verbose=False)
        return [d["name"] for d in datasets]
    
    def get_dataset_info(self, name):
        """
        Get information about a specific dataset without loading it.
        
        Args:
            name: Dataset name (without .csv)
            
        Returns:
            dict with dataset metadata
            
        WHY THIS METHOD:
        Check what's in a dataset before loading it (might be huge!).
        """
        metadata_path = os.path.join(self.metadata_dir, f"{name}_metadata.json")
        
        if not os.path.exists(metadata_path):
            raise FileNotFoundError(f"No metadata found for dataset '{name}'")
        
        with open(metadata_path, 'r') as f:
            metadata = json.load(f)
        
        return metadata
    
    def delete_dataset(self, name, confirm=True):
        """
        Delete a dataset and its metadata.
        
        Args:
            name: Dataset name (without .csv)
            confirm: If True, require user confirmation
            
        WHY THIS METHOD:
        Clean up failed experiments or outdated datasets.
        
        SAFETY: Requires confirmation by default to prevent accidents.
        """
        csv_path = os.path.join(self.datasets_dir, f"{name}.csv")
        metadata_path = os.path.join(self.metadata_dir, f"{name}_metadata.json")
        sample_path = os.path.join(self.datasets_dir, f"{name}_sample.csv")
        
        # Check if dataset exists
        if not os.path.exists(csv_path):
            print(f"Dataset '{name}' not found.")
            return False
        
        # Confirm deletion
        if confirm:
            response = input(f"Delete dataset '{name}'? (yes/no): ")
            if response.lower() != 'yes':
                print("Deletion cancelled.")
                return False
        
        # Delete files
        if os.path.exists(csv_path):
            os.remove(csv_path)
            print(f"  ✅ Deleted: {csv_path}")
        
        if os.path.exists(metadata_path):
            os.remove(metadata_path)
            print(f"  ✅ Deleted: {metadata_path}")
        
        if os.path.exists(sample_path):
            os.remove(sample_path)
            print(f"  ✅ Deleted: {sample_path}")
        
        print(f"🗑️  Dataset '{name}' deleted successfully.")
        return True


# Test function
def test_data_manager():
    """
    Test data manager functionality.
    Run: python data/data_manager.py
    """
    print("=" * 70)
    print("TESTING DATA MANAGER")
    print("=" * 70)
    
    # Import generator
    from synthetic_generator import SyntheticDataGenerator
    
    # STEP 1: Generate some test data
    print("\n1. Generating test data...")
    generator = SyntheticDataGenerator(start_date='2020-01-01', end_date='2022-12-31')
    data = generator.generate_full_dataset()
    
    # STEP 2: Initialize data manager
    print("\n2. Initializing data manager...")
    manager = DataManager()
    
    # STEP 3: Save dataset
    print("\n3. Saving dataset...")
    result = manager.save_dataset(
        data=data,
        name="test_dataset",
        description="Test dataset for data manager validation",
        version=1
    )
    
    # STEP 4: List datasets
    print("\n4. Listing datasets...")
    datasets = manager.list_datasets()
    
    # STEP 5: Load dataset back
    print("\n5. Loading dataset back...")
    loaded_data, loaded_metadata = manager.load_dataset("test_dataset")
    
    # STEP 6: Verify data matches
    print("\n6. Verifying data integrity...")
    if len(data) == len(loaded_data):
        print("  ✅ Row count matches")
    else:
        print(f"  ❌ Row count mismatch: {len(data)} vs {len(loaded_data)}")
    
    if list(data.columns) == list(loaded_data.columns):
        print("  ✅ Column names match")
    else:
        print("  ❌ Column names don't match")
    
    # STEP 7: Show file paths
    print(f"\n📁 Files created:")
    print(f"  CSV: {result['csv_path']}")
    print(f"  Metadata: {result['metadata_path']}")
    print(f"  Sample: {result['sample_path']}")
    
    print("\n✅ Data Manager Test Complete!")
    
    return manager, data, loaded_data


if __name__ == "__main__":
    # Run test when executed directly
    manager, original_data, loaded_data = test_data_manager()