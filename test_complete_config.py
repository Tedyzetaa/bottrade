#!/usr/bin/env python3
"""
TESTE DE CONFIGURAÇÃO COMPLETA
Verifica se todos os atributos necessários estão presentes
"""

import sys
import os
from pathlib import Path

# Adicionar diretório core ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

print("=" * 60)
print("🧪 TESTE DE CONFIGURAÇÃO COMPLETA")
print("=" * 60)

try:
    from config import config
    
    print(f"📊 Tipo de config: {type(config)}")
    print(f"📊 Instância de: {config.__class__.__name__}")
    
    # Testar atributos essenciais
    essential_tests = [
        ('CACHE_TTL', 'dict', True),
        ('CACHE_ENABLED', 'bool', True),
        ('BINANCE_API_KEY', 'str', True),
        ('BINANCE_API_SECRET', 'str', True),
        ('FAST_TIMEFRAME', 'str', True),
        ('MIN_ANALYSIS_CANDLES', 'int', True),
        ('EMA_FAST', 'int', True),
        ('EMA_SLOW', 'int', True),
        ('RSI_OVERSOLD', 'int', True),
        ('RSI_OVERBOUGHT', 'int', True),
        ('ENTRY_SCORE_THRESHOLD', 'float', True),
        ('MIN_CONFIRMATIONS', 'int', True),
        ('MIN_QTY', 'int', True),
        ('MAX_DAILY_TRADES', 'int', True),
        ('TESTNET_MODE', 'bool', True),
        ('DEBUG_MODE', 'bool', True),
    ]
    
    print("\n📋 TESTANDO ATRIBUTOS ESSENCIAIS:")
    
    all_passed = True
    for attr, expected_type, required in essential_tests:
        if hasattr(config, attr):
            value = getattr(config, attr)
            value_type = type(value).__name__
            
            # Verificar tipo
            type_ok = expected_type in value_type.lower() if expected_type != 'dict' else isinstance(value, dict)
            
            status = "✅" if type_ok else "❌"
            type_status = f"(Tipo: {value_type}, Esperado: {expected_type})"
            
            # Verificar se não está vazio para strings
            if expected_type == 'str' and required:
                if not value or value == "SUA_API_KEY_AQUI":
                    status = "⚠️"
                    type_status = f"(VALOR NÃO CONFIGURADO: {value})"
            
            print(f"   {status} {attr}: {value} {type_status}")
            
            if not type_ok and required:
                all_passed = False
        else:
            print(f"   ❌ {attr}: NÃO ENCONTRADO")
            if required:
                all_passed = False
    
    # Testar método validate_config
    print("\n🔍 TESTANDO VALIDAÇÃO:")
    if hasattr(config, 'validate_config'):
        try:
            result = config.validate_config()
            print(f"   ✅ validate_config() retornou: {result}")
        except AttributeError as e:
            print(f"   ❌ Erro na validação: {e}")
            all_passed = False
        except Exception as e:
            print(f"   ❌ Erro inesperado: {e}")
            all_passed = False
    else:
        print("   ❌ Método validate_config não encontrado")
        all_passed = False
    
    # Testar cache TTL
    print("\n🗄️ TESTANDO CACHE_TTL:")
    if hasattr(config, 'CACHE_TTL'):
        cache_ttl = config.CACHE_TTL
        if isinstance(cache_ttl, dict):
            print(f"   ✅ CACHE_TTL é um dicionário com {len(cache_ttl)} entradas")
            for timeframe, ttl in cache_ttl.items():
                print(f"      • {timeframe}: {ttl} segundos")
        else:
            print(f"   ❌ CACHE_TTL não é um dicionário: {type(cache_ttl)}")
            all_passed = False
    else:
        print("   ❌ CACHE_TTL não encontrado")
        all_passed = False
    
    # Testar data_fetcher
    print("\n📥 TESTANDO DATA_FETCHER:")
    try:
        from data.data_fetcher import DataFetcher
        print("   ✅ DataFetcher importado com sucesso")
        
        # Verificar se pode acessar config.CACHE_TTL
        if hasattr(config, 'CACHE_TTL'):
            print(f"   ✅ CACHE_TTL acessível: {config.CACHE_TTL.get('1m', 'N/A')}s para 1m")
    except ImportError as e:
        print(f"   ❌ Erro ao importar DataFetcher: {e}")
        all_passed = False
    except Exception as e:
        print(f"   ❌ Erro: {e}")
        all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("🎯 TODOS OS TESTES PASSARAM!")
        print("🚀 Sistema pronto para operação")
    else:
        print("⚠️ ALGUNS TESTES FALHARAM")
        print("💡 Execute as correções necessárias")
    
    print("=" * 60)
    
except ImportError as e:
    print(f"❌ Erro ao importar config: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
except Exception as e:
    print(f"❌ Erro inesperado: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n💡 Execute: python main.py")
