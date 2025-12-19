#!/usr/bin/env python3
"""
RUNNER SEM LIMITES - TRADING ILIMITADO
"""
import os
import sys

# Configurar para não ter limites
os.environ['MAX_DAILY_TRADES'] = '999'
os.environ['MAX_DAILY_LOSS_PERCENT'] = '100'

print("="*80)
print("🚀 QUANTUM DOGE TRADING BOT - MODO SEM LIMITES")
print("="*80)
print("⚠️  CONFIGURAÇÃO ATIVA:")
print("   • Trades diários: ILIMITADOS")
print("   • Perda diária máxima: 100%")
print("   • Sem restrição de trades consecutivos")
print("="*80)
print("🔴 ATENÇÃO: Modo de alto risco!")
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
