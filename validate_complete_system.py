#!/usr/bin/env python3
"""
SCRIPT DE VALIDAÇÃO COMPLETA DO SISTEMA
Testa TODOS os módulos do sistema com a nova configuração
"""

import sys
import os
from pathlib import Path

# Adicionar diretório atual ao path
sys.path.insert(0, str(Path(__file__).parent))

def test_all_imports():
    """Testa importação de todos os módulos"""
    print("🧪 Testando importação de módulos...")
    
    modules_to_test = [
        ("core.config", "TradingConfig"),
        ("core.strategy_quant", "QuantumDogeStrategy"),
        ("core.trading_engine", "TradingEngine"),
        ("core.risk_manager", "RiskManager"),
        ("core.binance_client", "BinanceClient"),
        ("core.factor_optimizer", "FactorOptimizer"),
        ("data.data_fetcher", "DataFetcher"),
        ("data.technical_analysis", "TechnicalAnalyzer"),
        ("data.market_analyzer", "MarketAnalyzer"),
        ("data.twitter_monitor", "TwitterMonitor"),
        ("interface.modern_interface", "QuantumTradingInterface")
    ]
    
    for module_path, class_name in modules_to_test:
        try:
            module = __import__(module_path, fromlist=[class_name])
            cls = getattr(module, class_name)
            print(f"   ✅ {module_path}.{class_name}")
        except Exception as e:
            print(f"   ❌ {module_path}.{class_name}: {e}")
            return False
    
    return True

def test_config_attributes():
    """Testa atributos específicos da configuração"""
    print("
🔍 Testando atributos da configuração...")
    
    from core.config import TradingConfig
    
    # Atributos críticos do risk_manager
    risk_attrs = [
        'MAX_CONSECUTIVE_LOSSES',
        'MAX_POSITION_SIZE_PERCENT', 
        'RISK_PER_TRADE_PERCENT',
        'MAX_DAILY_LOSS_PERCENT',
        'STOP_LOSS_ATR_MULTIPLIER',
        'TAKE_PROFIT_ATR_MULTIPLIER'
    ]
    
    # Atributos críticos do trading_engine
    engine_attrs = [
        'MAX_SLIPPAGE_PERCENT',
        'MIN_PROFIT_PERCENT',
        'TRAILING_STOP_PERCENT',
        'MAX_CONCURRENT_TRADES',
        'MAX_DRAWDOWN_PERCENT'
    ]
    
    # Atributos críticos do data_fetcher
    data_attrs = [
        'CACHE_TTL',
        'CACHE_ENABLED',
        'DATA_FETCH_TIMEOUT',
        'OHLCV_LIMIT'
    ]
    
    all_attrs = risk_attrs + engine_attrs + data_attrs
    
    missing = []
    for attr in all_attrs:
        if hasattr(TradingConfig, attr):
            value = getattr(TradingConfig, attr)
            print(f"   ✅ {attr}: {value}")
        else:
            print(f"   ❌ {attr}: FALTANDO")
            missing.append(attr)
    
    if missing:
        print(f"
⚠️  Atributos faltantes: {missing}")
        return False
    
    return True

def test_config_methods():
    """Testa métodos da configuração"""
    print("
⚙️  Testando métodos da configuração...")
    
    from core.config import TradingConfig
    
    try:
        # Testar validação
        TradingConfig.validate_config()
        print("   ✅ validate_config()")
        
        # Testar get_symbol_info
        symbol_info = TradingConfig.get_symbol_info()
        print(f"   ✅ get_symbol_info(): {symbol_info}")
        
        # Testar to_dict
        config_dict = TradingConfig.to_dict()
        print(f"   ✅ to_dict() -> {len(config_dict)} atributos")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Erro nos métodos: {e}")
        return False

def create_test_instances():
    """Cria instâncias de teste dos principais componentes"""
    print("
🚀 Criando instâncias de teste...")
    
    try:
        from core.config import TradingConfig
        config = TradingConfig()
        
        # Testar RiskManager
        from core.risk_manager import RiskManager
        risk_manager = RiskManager(config)
        print("   ✅ RiskManager instanciado")
        
        # Testar Strategy
        from core.strategy_quant import QuantumDogeStrategy
        strategy = QuantumDogeStrategy()
        print("   ✅ QuantumDogeStrategy instanciado")
        
        # Testar TradingEngine
        from core.trading_engine import TradingEngine
        engine = TradingEngine(symbol=config.SYMBOL)
        print("   ✅ TradingEngine instanciado")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Erro ao criar instâncias: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Função principal"""
    print("=" * 60)
    print("VALIDATION SCRIPT - Quantum Doge Trading Bot")
    print("=" * 60)
    
    tests = [
        ("Importações", test_all_imports),
        ("Atributos", test_config_attributes),
        ("Métodos", test_config_methods),
        ("Instâncias", create_test_instances)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"
📋 Teste: {test_name}")
        try:
            result = test_func()
            results.append((test_name, result))
            if result:
                print(f"✅ {test_name}: PASS")
            else:
                print(f"❌ {test_name}: FAIL")
        except Exception as e:
            print(f"💥 {test_name}: ERROR - {e}")
            results.append((test_name, False))
    
    # Resumo
    print("
" + "=" * 60)
    print("RESUMO DOS TESTES")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"
🎯 Resultado: {passed}/{total} testes passaram")
    
    if passed == total:
        print("🚀 Sistema 100% configurado e pronto!")
        return True
    else:
        print("⚠️  Alguns testes falharam. Verifique os erros acima.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
