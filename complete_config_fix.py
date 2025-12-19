#!/usr/bin/env python3
"""
Script de correção para Quantum Doge Trading Bot
"""
import os
import sys

def apply_fixes():
    """Aplica todas as correções necessárias"""
    
    # 1. Corrigir encoding
    print("🔧 Aplicando correção de encoding...")
    encoding_fix = """
# utils/encoding_fix.py
import sys
import os
import io

def fix_windows_encoding():
    \"\"\"Corrige encoding no Windows para suportar Unicode\"\"\"
    if sys.platform == "win32":
        try:
            # Forçar encoding UTF-8
            sys.stdout = io.TextIOWrapper(
                sys.stdout.buffer, 
                encoding='utf-8', 
                errors='replace',
                line_buffering=True
            )
            sys.stderr = io.TextIOWrapper(
                sys.stderr.buffer, 
                encoding='utf-8', 
                errors='replace',
                line_buffering=True
            )
            
            os.environ['PYTHONIOENCODING'] = 'utf-8'
            os.environ['PYTHONUTF8'] = '1'
            
            return True
        except:
            return False
    return True
"""
    
    with open('utils/encoding_fix.py', 'w', encoding='utf-8') as f:
        f.write(encoding_fix)
    
    # 2. Atualizar main.py para usar o encoding fix
    print("🔧 Atualizando main.py...")
    with open('main.py', 'r', encoding='utf-8') as f:
        main_content = f.read()
    
    # Adicionar import
    if 'from utils.encoding_fix import fix_windows_encoding' not in main_content:
        main_content = main_content.replace(
            '# Chamar ANTES de qualquer import\nsetup_encoding()',
            '# Chamar ANTES de qualquer import\nfrom utils.encoding_fix import fix_windows_encoding\nfix_windows_encoding()\nsetup_encoding()'
        )
    
    with open('main.py', 'w', encoding='utf-8') as f:
        f.write(main_content)
    
    print("✅ Correções aplicadas com sucesso!")
    print("\n📋 PRÓXIMOS PASSOS:")
    print("1. Execute: python fix_errors.py")
    print("2. Execute: python main.py")
    print("3. A interface deve carregar sem erros")

if __name__ == "__main__":
    apply_fixes()