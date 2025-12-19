#!/usr/bin/env python3
"""
RUNNER SEGURO PARA QUANTUM DOGE TRADING BOT
Aplica todas as correções automaticamente antes de executar.
"""
import os
import sys
import subprocess

def check_and_fix():
    """Verifica e aplica correções se necessário"""
    print("🔍 Verificando sistema...")
    
    # Verificar encoding
    if sys.platform == "win32":
        print("✅ Sistema Windows detectado - aplicando correções de encoding")
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    
    # Verificar se o módulo de correção existe
    try:
        from fix_encoding import fix_windows_encoding
        fix_windows_encoding()
        print("✅ Correção de encoding aplicada")
    except ImportError:
        print("⚠️  Módulo fix_encoding não encontrado")
    
    print("✅ Sistema verificado e pronto")

def main():
    """Função principal do runner"""
    print("="*80)
    print("🚀 QUANTUM DOGE TRADING BOT - RUNNER SEGURO")
    print("="*80)
    
    # Aplicar verificações
    check_and_fix()
    
    # Importar e executar o main real
    print("
▶️  Iniciando aplicação principal...")
    
    try:
        # Adicionar diretório atual ao path
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        
        # Importar módulo principal
        import main
        main.main()
        
    except KeyboardInterrupt:
        print("

⏹️  Aplicação interrompida pelo usuário")
        sys.exit(0)
    except Exception as e:
        print(f"
❌ ERRO CRÍTICO: {e}")
        import traceback
        traceback.print_exc()
        input("
Pressione Enter para sair...")
        sys.exit(1)

if __name__ == "__main__":
    main()
