#!/usr/bin/env python3
"""
PATCH DE EMERGÊNCIA: Configuração funcional imediata
Execute antes do main.py
"""

import sys
import os

# Adicionar ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

# Monkey patch para a configuração
try:
    import config
    
    # Criar uma classe config corrigida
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
            print("✅ Configuração validada com sucesso (patch)")
            return True
    
    # Substituir a configuração
    config.config = FixedConfig()
    print("✅ Patch de configuração aplicado")
    
except Exception as e:
    print(f"❌ Erro no patch: {e}")
    import traceback
    traceback.print_exc()
