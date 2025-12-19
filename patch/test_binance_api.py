#!/usr/bin/env python3
"""
TESTE DE CONEXÃO COM BINANCE API
Verifica se as chaves de API estão configuradas corretamente
"""

import sys
import os
from pathlib import Path

# Adicionar diretório core ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

print("=" * 60)
print("🧪 TESTE DE CONEXÃO BINANCE API")
print("=" * 60)

# Testar configuração
try:
    from config import config
    
    print(f"📊 Modo Testnet: {config.TESTNET_MODE}")
    print(f"🔑 BINANCE_API_KEY configurada: {'SIM' if config.BINANCE_API_KEY else 'NÃO'}")
    print(f"🔐 BINANCE_API_SECRET configurada: {'SIM' if config.BINANCE_API_SECRET else 'NÃO'}")
    
    if config.TESTNET_MODE:
        print(f"🧪 BINANCE_TESTNET_API_KEY: {'SIM' if config.BINANCE_TESTNET_API_KEY else 'NÃO'}")
        print(f"🔒 BINANCE_TESTNET_API_SECRET: {'SIM' if config.BINANCE_TESTNET_API_SECRET else 'NÃO'}")
    
    # Verificar se as chaves não são os valores padrão
    if not config.BINANCE_API_KEY or config.BINANCE_API_KEY == "SUA_API_KEY_AQUI":
        print("\n❌ ERRO: BINANCE_API_KEY não configurada!")
        print("💡 Edite o arquivo .env com sua chave real da Binance")
        print("🔗 Obtenha em: https://www.binance.com/en/my/settings/api-management")
        sys.exit(1)
    
    if not config.BINANCE_API_SECRET or config.BINANCE_API_SECRET == "SUA_API_SECRET_AQUI":
        print("\n❌ ERRO: BINANCE_API_SECRET não configurada!")
        print("💡 Edite o arquivo .env com seu secret real da Binance")
        sys.exit(1)
    
    print("\n✅ Chaves de API configuradas corretamente")
    
    # Testar conexão com Binance
    print("\n🔗 Testando conexão com Binance...")
    try:
        from binance_client import BinanceClient
        
        client = BinanceClient()
        
        # Testar conexão
        if hasattr(client, 'test_connection'):
            success = client.test_connection()
            if success:
                print("✅ Conexão com Binance estabelecida!")
                
                # Obter saldo se possível
                if hasattr(client, 'get_account_balance'):
                    balance = client.get_account_balance()
                    print(f"💰 Saldo USDT: ${balance.get('USDT', 0):.2f}")
            else:
                print("❌ Falha na conexão com Binance")
        else:
            print("⚠️ Método test_connection não disponível")
    
    except Exception as e:
        print(f"❌ Erro na conexão: {e}")
        print("💡 Verifique suas chaves de API e permissões")
        
except ImportError as e:
    print(f"❌ Erro de importação: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ Erro inesperado: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 60)
print("🎯 TESTE COMPLETO!")
print("=" * 60)
print("\n🚀 Se tudo estiver OK, execute: python main.py")
