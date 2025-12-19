#!/usr/bin/env python3
"""
CORREÇÃO RÁPIDA: Bypass para limite diário de trades
Execute este script antes de iniciar o main.py
"""

import os
import sys

def apply_quick_fix():
    """Aplica correção temporária para MAX_DAILY_TRADES"""
    
    # 1. Modificar variáveis de ambiente
    os.environ['MAX_DAILY_TRADES'] = '0'
    
    # 2. Patch para a classe Config
    import core.config as config_module
    
    if hasattr(config_module, 'Config'):
        Config = config_module.Config
        
        # Garantir que MAX_DAILY_TRADES seja 0 (sem limite)
        if hasattr(Config, 'MAX_DAILY_TRADES'):
            print(f"📊 MAX_DAILY_TRADES original: {Config.MAX_DAILY_TRADES}")
            Config.MAX_DAILY_TRADES = 0
            print(f"📊 MAX_DAILY_TRADES corrigido: {Config.MAX_DAILY_TRADES}")
        else:
            # Adicionar atributo se não existir
            Config.MAX_DAILY_TRADES = 0
            print(f"📊 MAX_DAILY_TRADES adicionado: {Config.MAX_DAILY_TRADES}")
    
    # 3. Patch para risk_manager se necessário
    try:
        import core.risk_manager as risk_manager_module
        
        # Monkey patch para verificação de limite
        original_check = None
        
        if hasattr(risk_manager_module, 'RiskManager'):
            RiskManager = risk_manager_module.RiskManager
            
            # Verificar se há método check_daily_trade_limit
            if hasattr(RiskManager, 'check_daily_trade_limit'):
                original_check = RiskManager.check_daily_trade_limit
                
                def patched_check_daily_trade_limit(self, daily_trades):
                    """Versão corrigida que ignora limite quando MAX_DAILY_TRADES=0"""
                    if self.config.MAX_DAILY_TRADES == 0:
                        return True  # Sempre permite trade
                    return original_check(self, daily_trades)
                
                RiskManager.check_daily_trade_limit = patched_check_daily_trade_limit
                print("✅ RiskManager.check_daily_trade_limit corrigido")
    except Exception as e:
        print(f"⚠️ Não foi possível patchar risk_manager: {e}")
    
    print("✅ Correção rápida aplicada com sucesso!")
    print("   📝 MAX_DAILY_TRADES=0 agora significa SEM LIMITE")
    print("   📝 O sistema permitirá trades ilimitados")

if __name__ == "__main__":
    apply_quick_fix()
