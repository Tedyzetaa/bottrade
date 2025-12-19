#!/usr/bin/env python3
"""
PATCH IMEDIATO: Corrige TradingConfig antes de iniciar o bot
Execute este script e depois execute main.py
"""

import sys
import os

# Adicionar diretório core ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

def aplicar_patch_config():
    """Aplica patch na configuração"""
    
    try:
        # Tentar importar o config atual
        import config
        
        # Classe de configuração completa
        class ConfigCompleta:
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
            
            # Configurações avançadas
            USE_ADVANCED_FACTORS = True
            USE_TWITTER_SENTIMENT = True
            USE_FACTOR_OPTIMIZATION = True
            
            # Configurações de tempo
            ANALYSIS_INTERVAL_SECONDS = 5
            DATA_FETCH_INTERVAL_SECONDS = 10
            
            # Configurações de API
            API_TIMEOUT = 10
            API_RETRIES = 3
        
        # Copiar atributos da classe completa para a configuração atual
        config_atual = config.config if hasattr(config, 'config') else config.Config
        
        for attr in dir(ConfigCompleta):
            if not attr.startswith('_'):
                value = getattr(ConfigCompleta, attr)
                setattr(config_atual, attr, value)
        
        print("✅ Configuração patchada com sucesso")
        return True
        
    except ImportError as e:
        print(f"❌ Erro ao importar config: {e}")
        return False
    except Exception as e:
        print(f"❌ Erro ao aplicar patch: {e}")
        import traceback
        traceback.print_exc()
        return False

def aplicar_patch_estrategia():
    """Aplica patch na estratégia para usar valores padrão"""
    
    try:
        import core.strategy_quant as strategy_module
        
        # Guardar método original
        original_init = strategy_module.QuantumDogeStrategy.__init__
        
        def patched_init(self, binance_client=None):
            # Chamar init original
            original_init(self, binance_client)
            
            # Garantir que todos os atributos existam
            atributos_necessarios = {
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
            }
            
            # Adicionar atributos faltantes
            for attr, valor in atributos_necessarios.items():
                if not hasattr(self.config, attr):
                    setattr(self.config, attr, valor)
                    print(f"✅ Adicionado ao config: {attr} = {valor}")
        
        # Aplicar patch
        strategy_module.QuantumDogeStrategy.__init__ = patched_init
        print("✅ Estratégia patchada com sucesso")
        return True
        
    except Exception as e:
        print(f"❌ Erro ao patchar estratégia: {e}")
        return False

if __name__ == "__main__":
    print("🔧 APLICANDO PATCHES IMEDIATOS...")
    
    success1 = aplicar_patch_config()
    success2 = aplicar_patch_estrategia()
    
    if success1 or success2:
        print("\n🎉 PATCHES APLICADOS COM SUCESSO!")
        print("🚀 Execute: python main.py")
    else:
        print("\n❌ Falha ao aplicar patches")
        sys.exit(1)
