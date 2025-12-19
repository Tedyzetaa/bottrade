"""
FIX DE ENCODING PARA WINDOWS
Execute este módulo para corrigir problemas de Unicode
"""
import sys
import io
import os
import locale

def fix_windows_encoding():
    """Corrige todos os problemas de encoding no Windows"""
    if sys.platform == "win32":
        print("🔧 Aplicando correções de encoding para Windows...")
        
        # Forçar UTF-8 em stdout e stderr
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
        
        # Configurar variáveis de ambiente
        os.environ['PYTHONIOENCODING'] = 'utf-8'
        os.environ['PYTHONUTF8'] = '1'
        
        # Configurar locale
        try:
            locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
        except:
            try:
                locale.setlocale(locale.LC_ALL, 'C.UTF-8')
            except:
                pass
        
        print("✅ Encoding corrigido para UTF-8")

# Aplicar correção automaticamente ao importar
fix_windows_encoding()
