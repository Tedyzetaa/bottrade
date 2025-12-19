#!/usr/bin/env python3
"""
RUNNER SIMPLIFICADO - SEM ERROS
"""
import os
import sys

# Configurar encoding
if sys.platform == "win32":
    import io
    if not sys.stdout.closed:
        try:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
            sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
        except:
            pass

print("="*80)
print("🚀 QUANTUM DOGE TRADING BOT - VERSÃO CORRIGIDA")
print("="*80)

try:
    # Adicionar ao path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    # Importar main normal
    import main
    main.main()
    
except IndentationError as e:
    print(f"
❌ ERRO DE INDENTAÇÃO: {e}")
    print("🔧 Execute: python final_fix.py para corrigir")
    import traceback
    traceback.print_exc()
    input("
Pressione Enter para sair...")
except Exception as e:
    print(f"
❌ ERRO: {e}")
    import traceback
    traceback.print_exc()
    input("
Pressione Enter para sair...")
