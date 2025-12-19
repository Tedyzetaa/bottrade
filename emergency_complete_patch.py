#!/usr/bin/env python3
"""
PATCH DE EMERGÊNCIA: Corrige CACHE_TTL e todos os atributos faltantes
Execute antes do main.py
"""

import sys
import os
import ast

# Adicionar diretório core ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

def apply_complete_patch():
    """Aplica correção completa na configuração"""
    
    try:
        import config
        
        # Obter instância de configuração
        cfg = config.config if hasattr(config, 'config') else config.Config
        
        # Adicionar TODOS os atributos faltantes
        all_attrs = {
            # Cache
            'CACHE_TTL': {'1m': 5, '5m': 30, '15m': 60, '1h': 300, '4h': 1800, '1d': 86400},
            'CACHE_ENABLED': True,
            'MAX_CACHE_SIZE': 1000,
            
            # Data Fetcher
            'DATA_FETCH_TIMEOUT': 10,
            'DATA_FETCH_MAX_RETRIES': 3,
            'DATA_FETCH_RETRY_DELAY': 1,
            'OHLCV_LIMIT': 500,
            
            # Binance API (se não configurado)
            'BINANCE_API_KEY': os.getenv('BINANCE_API_KEY', ''),
            'BINANCE_API_SECRET': os.getenv('BINANCE_API_SECRET', ''),
            'BINANCE_TESTNET_API_KEY': os.getenv('BINANCE_TESTNET_API_KEY', ''),
            'BINANCE_TESTNET_API_SECRET': os.getenv('BINANCE_TESTNET_API_SECRET', ''),
            
            # Trading
            'TRADING_ENABLED': True,
            'MAX_SLIPPAGE_PERCENT': 0.1,
            'MIN_PROFIT_PERCENT': 0.5,
            'TRAILING_STOP_PERCENT': 1.0,
            
            # Risk
            'MAX_CONCURRENT_TRADES': 1,
            'RISK_PER_TRADE_PERCENT': 2.0,
            'MAX_DRAWDOWN_PERCENT': 20.0,
            
            # Strategy
            'STRATEGY_UPDATE_INTERVAL': 60,
            'SIGNAL_CONFIRMATION_PERIODS': 3,
            'MIN_VOLUME_RATIO': 1.5,
        }
        
        added = 0
        for attr, value in all_attrs.items():
            if not hasattr(cfg, attr):
                setattr(cfg, attr, value)
                
                # Formatar saída
                if isinstance(value, dict):
                    print(f"✅ Adicionado: {attr} = dict com {len(value)} entradas")
                elif 'SECRET' in attr or 'KEY' in attr:
                    masked = '****' + str(value)[-4:] if value else 'VAZIO'
                    print(f"✅ Adicionado: {attr} = {masked}")
                else:
                    print(f"✅ Adicionado: {attr} = {value}")
                
                added += 1
        
        if added > 0:
            print(f"\n🎯 {added} atributos adicionados à configuração")
        else:
            print("✅ Todos os atributos já existem")
        
        # Verificar atributos críticos
        critical_attrs = ['CACHE_TTL', 'CACHE_ENABLED', 'BINANCE_API_KEY', 'BINANCE_API_SECRET']
        print("\n🔍 VERIFICANDO ATRIBUTOS CRÍTICOS:")
        
        for attr in critical_attrs:
            if hasattr(cfg, attr):
                value = getattr(cfg, attr)
                if attr == 'CACHE_TTL':
                    if isinstance(value, dict):
                        print(f"   ✅ {attr}: Dicionário válido ({len(value)} timeframes)")
                    else:
                        print(f"   ❌ {attr}: Não é dicionário ({type(value)})")
                elif 'SECRET' in attr or 'KEY' in attr:
                    if value and value not in ['', 'SUA_API_KEY_AQUI']:
                        print(f"   ✅ {attr}: Configurado")
                    else:
                        print(f"   ⚠️ {attr}: NÃO CONFIGURADO (edite .env)")
                else:
                    print(f"   ✅ {attr}: {value}")
            else:
                print(f"   ❌ {attr}: NÃO ENCONTRADO")
        
        # Atualizar método validate_config se necessário
        if hasattr(cfg, 'validate_config'):
            try:
                cfg.validate_config()
                print("\n✅ Configuração validada com sucesso")
            except AttributeError as e:
                print(f"\n⚠️ Aviso na validação: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro ao aplicar patch: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🔧 APLICANDO PATCH COMPLETO DE CONFIGURAÇÃO...")
    
    if apply_complete_patch():
        print("\n🎯 PATCH APLICADO COM SUCESSO!")
        print("🚀 Execute: python main.py")
    else:
        print("\n❌ Falha ao aplicar patch")
        sys.exit(1)
