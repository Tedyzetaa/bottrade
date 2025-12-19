#!/usr/bin/env python3
"""
Correção rápida para os problemas do Quantum Doge Trading Bot
"""
import os
import sys
import shutil

def apply_quick_fix():
    """Aplica todas as correções necessárias"""
    
    print("🚀 APLICANDO CORREÇÕES RÁPIDAS...")
    
    # 1. Verificar se utils/logger.py existe
    logger_file = 'utils/logger.py'
    if not os.path.exists(logger_file):
        print(f"❌ {logger_file} não encontrado!")
        return False
    
    # 2. Backup dos arquivos originais
    backup_dir = 'backup_' + str(int(os.path.getmtime('main.py')))
    os.makedirs(backup_dir, exist_ok=True)
    
    files_to_backup = [
        'main.py',
        'core/trading_engine.py',
        'interface/modern_interface.py'
    ]
    
    for file in files_to_backup:
        if os.path.exists(file):
            shutil.copy2(file, os.path.join(backup_dir, os.path.basename(file)))
            print(f"📦 Backup criado: {file}")
    
    # 3. Criar patch para main.py
    print("🔧 Corrigindo main.py...")
    with open('main.py', 'r', encoding='utf-8') as f:
        main_content = f.read()
    
    # Garantir que o encoding fix seja chamado
    if 'fix_windows_encoding()' not in main_content:
        # Adicionar após a função setup_encoding
        setup_encoding_pos = main_content.find('def setup_encoding():')
        if setup_encoding_pos != -1:
            end_func_pos = main_content.find('\n\n', setup_encoding_pos)
            if end_func_pos != -1:
                main_content = main_content[:end_func_pos] + \
                    '\n\n# ✅ CORREÇÃO DEFINITIVA DE ENCODING\n' + \
                    'from utils.logger import fix_windows_encoding\n' + \
                    'fix_windows_encoding()\n' + \
                    main_content[end_func_pos:]
    
    with open('main.py', 'w', encoding='utf-8') as f:
        f.write(main_content)
    
    print("✅ Todas as correções aplicadas!")
    print("\n📋 PARA EXECUTAR:")
    print("1. Feche todas as instâncias do bot")
    print("2. Execute: python main.py")
    print("3. Teste o botão 'VENDA DE EMERGENCIA'")
    print("4. Feche a interface pelo botão X")
    
    return True

if __name__ == "__main__":
    apply_quick_fix()