#!/usr/bin/env python3
"""
RUNNER SEGURO - EVITA "I/O operation on closed file"
"""
import os
import sys

# Adicionar diretório atual ao path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Redirecionar para um arquivo temporário se stdout estiver fechado
if sys.stdout.closed:
    import tempfile
    temp_file = tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', delete=False, suffix='.log')
    sys.stdout = temp_file
    sys.stderr = temp_file
    print(f"⚠️  stdout estava fechado. Log redirecionado para: {temp_file.name}")

try:
    # Executar o main.py diretamente
    with open('main.py', 'r', encoding='utf-8') as f:
        code = compile(f.read(), 'main.py', 'exec')
        exec(code)
except Exception as e:
    print(f"❌ ERRO: {e}")
    import traceback
    traceback.print_exc()
    input("Pressione Enter para sair...")
