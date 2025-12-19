#!/usr/bin/env python3
"""
VERIFICAÇÃO RÁPIDA DO SISTEMA
Testa se todos os atributos críticos estão presentes
"""

import sys
from pathlib import Path

# Adicionar diretório atual ao path
sys.path.insert(0, str(Path(__file__).parent))

def check_critical_attributes():
    """Verifica atributos críticos usados nos erros"""
    from core.config import TradingConfig
    
    critical_attrs = {
        'risk_manager.py': [
            'MAX_CONSECUTIVE_LOSSES',
            'MAX_POSITION_SIZE_PERCENT',
            'RISK_PER_TRADE_PERCENT',
            'MAX_DAILY_LOSS_PERCENT'
        ],
        'trading_engine.py': [
            'MAX_SLIPPAGE_PERCENT',
            'MIN_PROFIT_PERCENT',
            'TRAILING_STOP_PERCENT',
            'MAX_CONCURRENT_TRADES',
            'MAX_DRAWDOWN_PERCENT'
        ],
        'data_fetcher.py': [
            'CACHE_TTL',
            'CACHE_ENABLED',
            'DATA_FETCH_TIMEOUT',
            'OHLCV_LIMIT'
        ]
    }
    
    print("🔍 Verificando atributos críticos...")
    all_ok = True
    
    for module, attrs in critical_attrs.items():
        print(f"\n📁 {module}:")
        for attr in attrs:
            if hasattr(TradingConfig, attr):
                value = getattr(TradingConfig, attr)
                print(f"   ✅ {attr} = {value}")
            else:
                print(f"   ❌ {attr} = FALTANDO")
                all_ok = False
    
    return all_ok

def test_risk_manager():
    """Testa se o RiskManager funciona com nova config"""
    print("\n🧪 Testando RiskManager...")
    
    try:
        from core.config import TradingConfig
        from core.risk_manager import RiskManager
        
        config = TradingConfig()
        risk_manager = RiskManager(config)
        
        # Testar métodos críticos
        metrics = risk_manager.get_risk_metrics()
        print(f"   ✅ RiskManager.get_risk_metrics() -> {len(metrics)} métricas")
        
        # Testar cálculo de posição
        from decimal import Decimal
        position_info = risk_manager.calculate_position_size(
            capital=Decimal('100'),
            entry_price=Decimal('0.15'),
            stop_loss=Decimal('0.14')
        )
        print(f"   ✅ calculate_position_size() -> {position_info['valid']}")
        
        return True
    except Exception as e:
        print(f"   ❌ Erro no RiskManager: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("=" * 60)
    print("QUICK CHECK - Quantum Doge Trading Bot")
    print("=" * 60)
    
    # Testar importação básica
    try:
        from core.config import TradingConfig, config
        print("✅ Importação do TradingConfig OK")
    except Exception as e:
        print(f"❌ Erro na importação: {e}")
        return False
    
    # Verificar atributos
    if not check_critical_attributes():
        print("\n⚠️  Alguns atributos críticos faltando!")
        return False
    
    # Testar RiskManager
    if not test_risk_manager():
        print("\n⚠️  Problemas no RiskManager!")
        return False
    
    # Validar configuração
    try:
        TradingConfig.validate_config()
        print("\n✅ Configuração validada com sucesso!")
    except Exception as e:
        print(f"\n❌ Erro na validação: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("🎯 SISTEMA VERIFICADO COM SUCESSO!")
    print("=" * 60)
    print("\n🚀 Execute o bot:")
    print("   python main.py")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)