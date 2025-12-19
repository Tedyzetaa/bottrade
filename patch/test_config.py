#!/usr/bin/env python3
"""
TESTE DE CONFIGURAÇÃO
Verifica se o config.py está funcionando corretamente
"""

import sys
import os

# Adicionar diretório core ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

try:
    import config
    
    print("=" * 60)
    print("🧪 TESTE DE CONFIGURAÇÃO")
    print("=" * 60)
    
    # Verificar se config é uma instância
    print(f"📊 Tipo de config: {type(config)}")
    
    # Verificar se tem o atributo config
    if hasattr(config, 'config'):
        cfg = config.config
        print(f"📊 config.config é: {type(cfg)}")
    else:
        cfg = config.Config if hasattr(config, 'Config') else config
        print(f"📊 Usando: {type(cfg)}")
    
    # Verificar método validate_config
    print(f"
🔍 Validando método validate_config:")
    print(f"   Método existe? {hasattr(cfg, 'validate_config')}")
    
    if hasattr(cfg, 'validate_config'):
        try:
            result = cfg.validate_config()
            print(f"   ✅ Validação retornou: {result}")
        except Exception as e:
            print(f"   ❌ Erro na validação: {e}")
    
    # Verificar atributos essenciais
    print(f"
📋 Atributos essenciais:")
    essential_attrs = ['MIN_ANALYSIS_CANDLES', 'SYMBOL', 'INITIAL_CAPITAL', 'TESTNET_MODE']
    
    for attr in essential_attrs:
        if hasattr(cfg, attr):
            value = getattr(cfg, attr)
            print(f"   ✅ {attr}: {value}")
        else:
            print(f"   ❌ {attr}: NÃO ENCONTRADO")
    
    print("
" + "=" * 60)
    print("🎯 TESTE COMPLETO!")
    
    # Teste adicional: importação completa
    print(f"
🔧 Importação completa do main.py...")
    try:
        # Simular importações do main.py
        from core.config import config as main_config
        print(f"   ✅ Importação de core.config.config: OK")
        print(f"   ✅ Tipo: {type(main_config)}")
        
        if hasattr(main_config, 'validate_config'):
            print(f"   ✅ Método validate_config existe")
            main_config.validate_config()
            print(f"   ✅ Validação executada com sucesso")
        
    except ImportError as e:
        print(f"   ❌ Erro de importação: {e}")
    except Exception as e:
        print(f"   ❌ Erro: {e}")
    
except Exception as e:
    print(f"❌ ERRO GRAVE: {e}")
    import traceback
    traceback.print_exc()

print("
💡 Se tudo estiver OK, execute: python main.py")
