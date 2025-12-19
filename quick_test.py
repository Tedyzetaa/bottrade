#!/usr/bin/env python3
"""
TESTE RÁPIDO DO SISTEMA
Verifica se todos os componentes funcionam
"""

import sys
import os
from pathlib import Path

# Adicionar path
sys.path.insert(0, str(Path(__file__).parent))

def test_basic_imports():
    """Testa importações básicas"""
    print("🔍 Testando importações básicas...")
    
    try:
        from core.config import TradingConfig
        print("   ✅ core.config.TradingConfig")
        
        from core.binance_client import BinanceClient
        print("   ✅ core.binance_client.BinanceClient")
        
        from core.trading_engine import TradingEngine
        print("   ✅ core.trading_engine.TradingEngine")
        
        from core.strategy_quant import QuantumDogeStrategy
        print("   ✅ core.strategy_quant.QuantumDogeStrategy")
        
        from core.risk_manager import RiskManager
        print("   ✅ core.risk_manager.RiskManager")
        
        return True
    except Exception as e:
        print(f"   ❌ Erro nas importações: {e}")
        return False

def test_config():
    """Testa configuração"""
    print("\n⚙️  Testando configuração...")
    
    try:
        from core.config import TradingConfig
        config = TradingConfig()
        
        print(f"   ✅ Símbolo: {config.SYMBOL}")
        print(f"   ✅ Capital: ${config.INITIAL_CAPITAL}")
        print(f"   ✅ Timeframe: {config.FAST_TIMEFRAME}")
        print(f"   ✅ Modo: {'PRODUÇÃO' if not config.TESTNET_MODE else 'TESTNET'}")
        
        return True
    except Exception as e:
        print(f"   ❌ Erro na configuração: {e}")
        return False

def test_trading_engine():
    """Testa motor de trading"""
    print("\n🚀 Testando Trading Engine...")
    
    try:
        from core.trading_engine import TradingEngine
        engine = TradingEngine()
        
        print(f"   ✅ TradingEngine inicializado")
        print(f"   ✅ Símbolo: {engine.symbol}")
        print(f"   ✅ Capital: ${engine.current_capital}")
        
        return True
    except Exception as e:
        print(f"   ❌ Erro no Trading Engine: {e}")
        return False

def test_interface():
    """Testa interface"""
    print("\n🖥️  Testando interface...")
    
    try:
        import tkinter as tk
        print("   ✅ Tkinter disponível")
        
        # Criar janela de teste simples
        root = tk.Tk()
        root.withdraw()  # Esconder janela
        
        label = tk.Label(root, text="Teste OK")
        print("   ✅ Widgets Tkinter funcionando")
        
        root.destroy()
        return True
    except Exception as e:
        print(f"   ❌ Erro na interface: {e}")
        return False

def main():
    """Função principal"""
    print("=" * 60)
    print("TESTE RÁPIDO DO QUANTUM DOGE TRADING BOT")
    print("=" * 60)
    
    tests = [
        ("Importações", test_basic_imports),
        ("Configuração", test_config),
        ("Trading Engine", test_trading_engine),
        ("Interface", test_interface)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n📋 {test_name}:")
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"   💥 Erro: {e}")
            results.append((test_name, False))
    
    # Resumo
    print("\n" + "=" * 60)
    print("RESUMO DO TESTE")
    print("=" * 60)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\n🎯 Resultado: {passed}/{total} testes passaram")
    
    if passed == total:
        print("\n🚀 Sistema pronto! Execute:")
        print("   python main.py")
    else:
        print("\n⚠️  Problemas detectados.")
        print("   Execute a interface simplificada:")
        print("   python simple_interface.py")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
