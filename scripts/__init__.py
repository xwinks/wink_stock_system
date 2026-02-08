"""
Scripts package for stock trading system

This package contains utility scripts for data initialization, maintenance,
legacy cleanup, and scheduled updates.
"""

__version__ = '1.0.0'

from .clean_legacy import LegacyCleaner
from .scheduler import (
    DataScheduler,
    create_scheduler_from_config,
    run_daily_update,
    start_scheduler
)

__all__ = [
    'LegacyCleaner',
    'DataScheduler',
    'create_scheduler_from_config',
    'run_daily_update',
    'start_scheduler'
]
