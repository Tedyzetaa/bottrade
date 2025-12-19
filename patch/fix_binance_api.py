#!/usr/bin/env python3
"""
FIX RÁPIDO: Chaves de API da Binance
Execute para aplicar correções imediatas
"""

import sys
import os
from pathlib import Path

# Adicionar diretório core ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

def apply_api_fix():
    """Aplica correção para chaves de API"""
    
    try:
        import config
        
        # Obter instância de configuração
        cfg = config.config if hasattr(config, 'config') else config.Config
        
        # Adicionar atributos de API se não existirem
        api_attrs = {
            'BINANCE_API_KEY': os.getenv('BINANCE_API_KEY', ''),
            'BINANCE_API_SECRET': os.getenv('BINANCE_API_SECRET', ''),
            'BINANCE_TESTNET_API_KEY': os.getenv('BINANCE_TESTNET_API_KEY', ''),
            'BINANCE_TESTNET_API_SECRET': os.getenv('BINANCE_TESTNET_API_SECRET', ''),
            'USE_PROXY': os.getenv('USE_PROXY', 'False').lower() == 'true',
            'PROXY_URL': os.getenv('PROXY_URL', ''),
            'PROXY_USERNAME': os.getenv('PROXY_USERNAME', ''),
            'PROXY_PASSWORD': os.getenv('PROXY_PASSWORD', ''),
        }
        
        added = 0
        for attr, value in api_attrs.items():
            if not hasattr(cfg, attr):
                setattr(cfg, attr, value)
                print(f"✅ Adicionado: {attr} = {'[OCULTO]' if 'SECRET' in attr or 'PASSWORD' in attr else value}")
                added += 1
        
        if added > 0:
            print(f"\n🎯 {added} atributos de API adicionados")
        else:
            print("✅ Todos os atributos de API já existem")
        
        # Verificar se as chaves estão configuradas
        if not cfg.BINANCE_API_KEY or cfg.BINANCE_API_KEY == "SUA_API_KEY_AQUI":
            print("\n⚠️ ATENÇÃO: BINANCE_API_KEY não configurada!")
            print("💡 Adicione sua chave ao arquivo .env:")
            print("   BINANCE_API_KEY=sua_chave_aqui")
        
        if not cfg.BINANCE_API_SECRET or cfg.BINANCE_API_SECRET == "SUA_API_SECRET_AQUI":
            print("\n⚠️ ATENÇÃO: BINANCE_API_SECRET não configurada!")
            print("💡 Adicione seu secret ao arquivo .env:")
            print("   BINANCE_API_SECRET=seu_secret_aqui")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro ao aplicar fix: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🔧 APLICANDO FIX DE API DA BINANCE...")
    
    if apply_api_fix():
        print("\n🎯 FIX APLICADO COM SUCESSO!")
        print("🚀 Execute: python main.py")
    else:
        print("\n❌ Falha ao aplicar fix")
        sys.exit(1)
