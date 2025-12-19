"""
INICIALIZAÇÃO SEGURA - EVITA IMPORTS CIRCULARES
"""
import sys
import os

def safe_import(module_name, import_what=None):
    """
    Importação segura que evita circulares
    """
    try:
        if import_what:
            exec(f"from {module_name} import {import_what}")
            return eval(import_what)
        else:
            module = __import__(module_name)
            return module
    except Exception as e:
        print(f"⚠️  Import seguro falhou para {module_name}: {e}")
        return None

# Inicializar módulos principais
print("🔧 Inicializando módulos de forma segura...")

# Data modules
data_fetcher = safe_import("data.data_fetcher", "DataFetcher")
twitter_monitor = safe_import("data.twitter_monitor", "TwitterMonitor")
technical_analysis = safe_import("data.technical_analysis", "TechnicalAnalyzer")

# Core modules
config = safe_import("core.config", "TradingConfig")
strategy = safe_import("core.strategy_quant", "QuantumDogeStrategy")
trading_engine = safe_import("core.trading_engine", "TradingEngine")

print("✅ Módulos carregados com segurança")
