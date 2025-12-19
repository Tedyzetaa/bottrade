#!/usr/bin/env python3
"""
SCRIPT DE INICIALIZAÇÃO RÁPIDA DO QUANTUM DOGE TRADING BOT
Execute este script para iniciar o bot em modo de desenvolvimento
"""

import os
import sys
from pathlib import Path

# Configurar ambiente
os.environ['PYTHONIOENCODING'] = 'utf-8'
os.environ['PYTHONUTF8'] = '1'

# Adicionar diretório atual ao path
sys.path.insert(0, str(Path(__file__).parent))

def check_dependencies():
    """Verifica se todas as dependências estão instaladas"""
    required = [
        'python-binance',
        'pandas',
        'numpy',
        'matplotlib',
        'ta-lib',
        'scikit-optimize',
        'scikit-learn',
        'textblob',
        'vaderSentiment',
        'snscrape'
    ]
    
    missing = []
    for package in required:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing.append(package)
    
    return missing

def start_bot():
    """Inicia o bot"""
    print("🚀 Iniciando Quantum Doge Trading Bot...")
    print("=" * 60)
    
    # Importar e iniciar
    try:
        # Configurar logging para evitar erros Unicode
        import logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s',
            datefmt='%H:%M:%S'
        )
        
        # Desativar logs de bibliotecas muito verbosas
        logging.getLogger('matplotlib').setLevel(logging.WARNING)
        logging.getLogger('binance').setLevel(logging.WARNING)
        
        # Importar main
        import main
        
        # Executar main diretamente
        if __name__ == "__main__":
            main.main()
            
    except Exception as e:
        print(f"❌ Erro ao iniciar bot: {e}")
        import traceback
        traceback.print_exc()
        
        # Tentar iniciar em modo de emergência
        print("
🔄 Tentando modo de emergência...")
        try:
            from interface.modern_interface import QuantumTradingInterface
            import tkinter as tk
            
            root = tk.Tk()
            app = QuantumTradingInterface(root)
            root.mainloop()
        except Exception as e2:
            print(f"❌ Falha no modo de emergência: {e2}")

if __name__ == "__main__":
    # Verificar dependências
    missing = check_dependencies()
    if missing:
        print(f"⚠️  Dependências faltando: {missing}")
        print("📦 Instale com: pip install", " ".join(missing))
        print("
💡 Dica: Para instalar TA-LIB no Windows:")
        print("   Baixe de: https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib")
        print("   pip install TA_Lib‑0.4.24‑cp39‑cp39‑win_amd64.whl")
        print("
🚀 Continuando sem dependências (modo limitado)...")
    
    # Iniciar bot
    start_bot()
