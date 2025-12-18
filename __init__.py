"""
Quantum Doge Trader - Sistema de trading quantitativo para DOGE/USDT
"""
__version__ = "1.0.0"
__author__ = "Quantum Trading Team"

# Exportar pacotes principais
from core import *
from data import *
from interface import *
from utils import *

# Exportar classes principais para importação fácil
from core.config import TradingConfig
from core.binance_client import BinanceClient
from core.trading_engine import TradingEngine
from data.data_fetcher import DataFetcher
from data.technical_analysis import TechnicalAnalyzer
from interface.modern_interface import QuantumTradingInterface

__all__ = [
    # Core
    'TradingConfig',
    'BinanceClient',
    'TradingEngine',
    
    # Data
    'DataFetcher',
    'TechnicalAnalyzer',
    
    # Interface
    'QuantumTradingInterface',
]

print(f"""
╔══════════════════════════════════════════════════════════╗
║               QUANTUM DOGE TRADER v{__version__}                ║
║         Sistema de Trading Quantitativo para DOGE        ║
╚══════════════════════════════════════════════════════════╝
""")