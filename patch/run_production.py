#!/usr/bin/env python3
"""
RUNNER SEGURO PARA PRODUÇÃO - QUANTUM DOGE TRADING BOT
"""
import sys
import os
import warnings

# Suprimir warnings não críticos
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=RuntimeWarning)

# Configurar encoding UTF-8 (especialmente para Windows)
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    os.environ['PYTHONIOENCODING'] = 'utf-8'

print("="*80)
print("🚀 QUANTUM DOGE TRADING BOT - MODO PRODUÇÃO")
print("="*80)
print("⚠️  ATENÇÃO: Você está operando com DINHEIRO REAL!")
print("="*80)

# Pedir confirmação
response = input("
🔴 CONFIRMAR EXECUÇÃO EM MODO PRODUÇÃO? (dinheiro real) (s/N): ").strip().lower()
if response not in ['s', 'sim', 'y', 'yes']:
    print("❌ Execução cancelada pelo usuário")
    sys.exit(0)

# Configurar matplotlib para evitar warnings
import matplotlib
matplotlib.use('TkAgg')
matplotlib.rcParams['figure.autolayout'] = True

try:
    # Adicionar diretório ao path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    # Importar e executar o main
    import main
    main.main()
    
except KeyboardInterrupt:
    print("
⏹️  Execução interrompida pelo usuário")
    sys.exit(0)
except Exception as e:
    print(f"
❌ ERRO CRÍTICO: {e}")
    import traceback
    traceback.print_exc()
    input("
Pressione Enter para sair...")
    sys.exit(1)
