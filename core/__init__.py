"""
Core package do Quantum Doge Trader
Exporta as classes principais para importação fácil
"""
from .config import TradingConfig, config
from .binance_client import BinanceClient
from .trading_engine import TradingEngine
from .risk_manager import RiskManager

__version__ = "1.0.0"
__author__ = "Quantum Trading Team"

__all__ = [
    'TradingConfig',
    'config',
    'BinanceClient',
    'TradingEngine', 
    'RiskManager'
]

print(f"✅ Core package carregado (v{__version__})")