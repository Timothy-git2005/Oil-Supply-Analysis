"""
Data module for Oil Supply Risk Analysis.

Provides:
- config: Centralized configuration parameters
- synthetic_generator: Generate synthetic oil supply data
- real_data_generator: Process real EIA data with auto-detected disruptions
- data_manager: Save/load datasets with metadata
"""

from .config import *
from .synthetic_generator import SyntheticDataGenerator
from .real_data_generator import RealDataGenerator
from .data_manager import DataManager

__all__ = [
    'SyntheticDataGenerator',
    'RealDataGenerator', 
    'DataManager',
]
