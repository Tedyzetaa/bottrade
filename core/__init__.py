"""
Core package - Contém os módulos principais do trading system
"""
import sys
import os

# Adiciona o diretório pai ao path para que módulos na raiz sejam encontrados
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

# Exporta ambos para compatibilidade
from .config import TradingConfig, config
from .binance_client import BinanceClient
from .trading_engine import TradingEngine
from .risk_manager import RiskManager
from .strategy_quant import QuantumDogeStrategy
from .factor_optimizer import FactorOptimizer

# Alias para compatibilidade com código antigo
Config = config  # Agora 'Config' aponta para a instância 'config'

__version__ = "1.0.0"
__author__ = "Quantum Trading System"

print("✅ Core package carregado (v{})".format(__version__))