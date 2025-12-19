#!/usr/bin/env python3
"""
PATCH RÁPIDO: Adiciona atributos faltantes ao TradingConfig
Execute antes do main.py
"""

import sys
import os

# Adicionar diretório core ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

def apply_patch():
    """Aplica patch na configuração existente"""
    
    try:
        import config
        
        # Obter a instância de configuração
        cfg = config.config if hasattr(config, 'config') else config.Config
        
        # Adicionar atributos faltantes
        missing_attrs = {
            'FAST_TIMEFRAME': '1m',
            'SLOW_TIMEFRAME': '5m',
            'MIN_ANALYSIS_CANDLES': 20,
            'EMA_FAST': 9,
            'EMA_SLOW': 21,
            'RSI_OVERSOLD': 35,
            'RSI_OVERBOUGHT': 70,
            'ENTRY_SCORE_THRESHOLD': 0.65,
            'MIN_CONFIRMATIONS': 3,
            'COOLDOWN_AFTER_LOSS_MINUTES': 5,
            'STOP_LOSS_ATR_MULTIPLIER': 1.5,
            'TAKE_PROFIT_ATR_MULTIPLIER': 2.0,
            'MAX_POSITION_PERCENT': 0.7,
            'MIN_QTY': 100,
            'MAX_DAILY_LOSS_PERCENT': 0.15,
            'DEBUG_MODE': False,
            'MULTI_TIMEFRAME_CONFIRMATIONS': False,
            'USE_ADVANCED_FACTORS': True,
            'USE_TWITTER_SENTIMENT': True,
            'USE_FACTOR_OPTIMIZATION': True,
            'ANALYSIS_INTERVAL_SECONDS': 5,
            'DATA_FETCH_INTERVAL_SECONDS': 10,
            'API_TIMEOUT': 10,
            'API_RETRIES': 3,
            'LOG_LEVEL': 'INFO',
            'LOG_TO_FILE': True,
            'LOG_MAX_BYTES': 10 * 1024 * 1024,
            'LOG_BACKUP_COUNT': 5,
            'ORDER_TIMEOUT_SECONDS': 30,
            'MAX_ORDER_RETRIES': 3,
            'SLIPPAGE_TOLERANCE': 0.001,
            'MARKET_DATA_LIMIT': 100,
            'TICKER_UPDATE_INTERVAL': 1,
            'PERFORMANCE_UPDATE_INTERVAL': 60,
            'METRICS_HISTORY_SIZE': 1000
        }
        
        added = 0
        for attr, value in missing_attrs.items():
            if not hasattr(cfg, attr):
                setattr(cfg, attr, value)
                print(f"✅ Adicionado: {attr} = {value}")
                added += 1
        
        if added > 0:
            print(f"\n🎯 {added} atributos adicionados à configuração")
        else:
            print("✅ Todos os atributos já existem")
        
        # Validar configuração
        if hasattr(cfg, 'validate_config'):
            try:
                cfg.validate_config()
                print("✅ Configuração validada com sucesso")
            except Exception as e:
                print(f"⚠️ Aviso na validação: {e}")
        
        return True
        
    except ImportError as e:
        print(f"❌ Erro ao importar config: {e}")
        return False
    except Exception as e:
        print(f"❌ Erro ao aplicar patch: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🔧 APLICANDO PATCH DE CONFIGURAÇÃO...")
    
    if apply_patch():
        print("\n🎯 PATCH APLICADO COM SUCESSO!")
        print("🚀 Execute: python main.py")
    else:
        print("\n❌ Falha ao aplicar patch")
        sys.exit(1)
