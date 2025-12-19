#!/usr/bin/env python3
"""
SCRIPT DE DIAGNÓSTICO DO QUANTUM DOGE TRADING BOT
Verifica todos os componentes do sistema
"""

import sys
import os
from pathlib import Path

# Configurar path
sys.path.insert(0, str(Path(__file__).parent))

def check_imports():
    """Verifica importações de todos os módulos"""
    print("🔍 Verificando importações...")
    
    modules = [
        ("core.config", "TradingConfig"),
        ("core.binance_client", "BinanceClient"),
        ("core.trading_engine", "TradingEngine"),
        ("core.risk_manager", "RiskManager"),
        ("core.strategy_quant", "QuantumDogeStrategy"),
        ("data.data_fetcher", "DataFetcher"),
        ("data.twitter_monitor", "TwitterMonitor"),
        ("interface.modern_interface", "QuantumTradingInterface")
    ]
    
    results = []
    for module_path, class_name in modules:
        try:
            module = __import__(module_path, fromlist=[class_name])
            cls = getattr(module, class_name, None)
            if cls:
                results.append((module_path, class_name, "✅ OK"))
            else:
                results.append((module_path, class_name, "❌ Classe não encontrada"))
        except Exception as e:
            results.append((module_path, class_name, f"❌ {e}"))
    
    for module, cls, status in results:
        print(f"   {status} - {module}.{cls}")
    
    return all("✅" in r[2] for r in results)

def check_config():
    """Verifica configuração"""
    print("
⚙️  Verificando configuração...")
    
    try:
        from core.config import TradingConfig
        config = TradingConfig()
        
        # Verificar atributos críticos
        critical_attrs = [
            'SYMBOL', 'INITIAL_CAPITAL', 'TESTNET_MODE',
            'FAST_TIMEFRAME', 'ENTRY_SCORE_THRESHOLD',
            'MAX_CONSECUTIVE_LOSSES', 'RISK_PER_TRADE_PERCENT',
            'CACHE_TTL', 'BINANCE_API_KEY', 'BINANCE_API_SECRET'
        ]
        
        for attr in critical_attrs:
            if hasattr(config, attr):
                value = getattr(config, attr)
                print(f"   ✅ {attr}: {value}")
            else:
                print(f"   ❌ {attr}: FALTANDO")
        
        return True
    except Exception as e:
        print(f"   ❌ Erro na configuração: {e}")
        return False

def check_binance_connection():
    """Verifica conexão com Binance"""
    print("
🔗 Verificando conexão com Binance...")
    
    try:
        from core.binance_client import BinanceClient
        
        client = BinanceClient()
        print(f"   ✅ Cliente Binance criado")
        print(f"   💰 Modo: {'PRODUÇÃO' if not client.testnet else 'TESTNET'}")
        print(f"   🔑 API Key: {'Configurada' if client.api_key else 'Não configurada'}")
        
        if not client.api_key or not client.api_secret:
            print("   ⚠️  API keys não configuradas - usando modo simulado")
        
        return True
    except Exception as e:
        print(f"   ❌ Erro no cliente Binance: {e}")
        return False

def check_data_fetcher():
    """Verifica DataFetcher"""
    print("
📊 Verificando DataFetcher...")
    
    try:
        from data.data_fetcher import DataFetcher
        from core.binance_client import BinanceClient
        
        client = BinanceClient()
        fetcher = DataFetcher(client)
        
        print(f"   ✅ DataFetcher criado")
        print(f"   📦 Cache: {'Ativado' if hasattr(fetcher, 'cache') else 'Desativado'}")
        
        return True
    except Exception as e:
        print(f"   ❌ Erro no DataFetcher: {e}")
        return False

def check_interface():
    """Verifica interface gráfica"""
    print("
🖥️  Verificando interface gráfica...")
    
    try:
        # Verificar dependências da interface
        import tkinter as tk
        print(f"   ✅ Tkinter: {tk.TkVersion}")
        
        import matplotlib
        print(f"   ✅ Matplotlib: {matplotlib.__version__}")
        
        return True
    except Exception as e:
        print(f"   ❌ Erro na interface: {e}")
        return False

def check_strategy():
    """Verifica estratégia"""
    print("
🎯 Verificando estratégia...")
    
    try:
        from core.strategy_quant import QuantumDogeStrategy
        from core.binance_client import BinanceClient
        
        client = BinanceClient()
        strategy = QuantumDogeStrategy(client)
        
        print(f"   ✅ QuantumDogeStrategy criada")
        print(f"   📈 Fatores: {len(strategy.factor_weights)} fatores configurados")
        
        return True
    except Exception as e:
        print(f"   ❌ Erro na estratégia: {e}")
        return False

def main():
    print("=" * 60)
    print("DIAGNÓSTICO DO QUANTUM DOGE TRADING BOT")
    print("=" * 60)
    
    tests = [
        ("Importações", check_imports),
        ("Configuração", check_config),
        ("Conexão Binance", check_binance_connection),
        ("Data Fetcher", check_data_fetcher),
        ("Interface", check_interface),
        ("Estratégia", check_strategy)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"
📋 {test_name}:")
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"   💥 Erro: {e}")
            results.append((test_name, False))
    
    # Resumo
    print("
" + "=" * 60)
    print("RESUMO DO DIAGNÓSTICO")
    print("=" * 60)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"
🎯 Resultado: {passed}/{total} testes passaram")
    
    if passed == total:
        print("
🚀 Sistema 100% operacional!")
        print("   Execute: python start_bot.py")
    else:
        print("
⚠️  Alguns testes falharam.")
        print("   Execute: python fix_all_errors.py para corrigir")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
