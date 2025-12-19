#!/usr/bin/env python3
"""
RUNNER PARA OPERAÇÕES COM MÍNIMO DE $1
"""
import sys
import os

# Configurar para $1 mínimo
os.environ['INITIAL_CAPITAL'] = '1.00'
os.environ['MIN_NOTIONAL'] = '1.0'

print("="*80)
print("💰 QUANTUM DOGE TRADING BOT - MODO $1 MÍNIMO")
print("="*80)
print("⚠️  Configuração ativa:")
print(f"   • Capital inicial: ${os.environ.get('INITIAL_CAPITAL', '1.00')}")
print(f"   • Valor mínimo por ordem: ${os.environ.get('MIN_NOTIONAL', '1.00')}")
print("="*80)

# Executar main
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import main
    main.main()
except Exception as e:
    print(f"❌ ERRO: {e}")
    import traceback
    traceback.print_exc()
    input("Pressione Enter para sair...")
