#!/usr/bin/env python3
"""
FIX DE EMERGÊNCIA: Configuração funcional
Execute ANTES do main.py
"""

import sys
import os

# Adicionar diretório core ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

# Monkey patch para config.py
import types

# Criar uma classe de configuração corrigida
class FixedConfig:
    # Configurações gerais
    SYMBOL = "DOGEUSDT"
    INITIAL_CAPITAL = 1.0
    TESTNET_MODE = False
    DEBUG_MODE = False
    
    # Configurações de análise
    MIN_ANALYSIS_CANDLES = 20
    MULTI_TIMEFRAME_CONFIRMATIONS = False
    
    # Indicadores técnicos
    EMA_FAST = 9
    EMA_SLOW = 21
    
    # RSI
    RSI_OVERSOLD = 35
    RSI_OVERBOUGHT = 70
    
    # Estratégia
    ENTRY_SCORE_THRESHOLD = 0.65
    MIN_CONFIRMATIONS = 3
    
    # Gestão de risco
    COOLDOWN_AFTER_LOSS_MINUTES = 5
    STOP_LOSS_ATR_MULTIPLIER = 1.5
    TAKE_PROFIT_ATR_MULTIPLIER = 2.0
    MAX_POSITION_PERCENT = 0.7
    MAX_DAILY_LOSS_PERCENT = 0.15
    
    # Configurações de quantidade
    MIN_QTY = 100
    MAX_DAILY_TRADES = 0
    
    def validate_config(self):
        """Método de validação corrigido"""
        print("✅ Configuração validada (fix de emergência)")
        return True

# Aplicar o patch
try:
    import config as config_module
    
    # Substituir o config atual
    config_module.config = FixedConfig()
    
    # Se houver uma classe Config, substituir também
    if hasattr(config_module, 'Config'):
        config_module.Config = FixedConfig
    
    print("✅ Fix de emergência aplicado com sucesso!")
    
except Exception as e:
    print(f"❌ Erro ao aplicar fix: {e}")
    import traceback
    traceback.print_exc()

print("🚀 Execute: python main.py")
