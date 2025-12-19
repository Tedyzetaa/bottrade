#!/usr/bin/env python3
"""
RUNNER DE EMERGÊNCIA - EVITA TODOS OS IMPORTS PROBLEMÁTICOS
"""
import sys
import os
import warnings

# Suprimir todos os warnings
warnings.filterwarnings("ignore")

# Configurar encoding para Windows
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    os.environ['PYTHONIOENCODING'] = 'utf-8'

print("="*80)
print("🚀 QUANTUM DOGE TRADING BOT - RUNNER DE EMERGÊNCIA")
print("="*80)

try:
    # Adicionar diretório atual ao path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    # ============================================
    # IMPORTS MANUAIS - EVITANDO CIRCULARES
    # ============================================
    
    print("🔧 Importando módulos de forma manual...")
    
    # 1. Primeiro, config
    import core.config
    from core.config import TradingConfig
    config = TradingConfig()
    print(f"✅ Configuração carregada. TESTNET: {config.TESTNET_MODE}")
    
    # 2. Twitter Monitor (isolado)
    try:
        import data.twitter_monitor
        from data.twitter_monitor import TwitterMonitor
        twitter_monitor = TwitterMonitor(config)
        print("✅ Twitter Monitor inicializado")
    except Exception as e:
        print(f"⚠️  Twitter Monitor ignorado: {e}")
        twitter_monitor = None
    
    # 3. Estratégia (sem Twitter se falhar)
    import core.strategy_quant
    from core.strategy_quant import QuantumDogeStrategy
    
    # Criar estratégia sem cliente inicialmente
    strategy = QuantumDogeStrategy(None)
    
    # 4. Cliente Binance
    try:
        import core.binance_client
        from core.binance_client import BinanceClient
        client = BinanceClient()
        print("✅ Cliente Binance inicializado")
    except Exception as e:
        print(f"❌ Cliente Binance falhou: {e}")
        client = None
    
    # 5. Trading Engine
    import core.trading_engine
    from core.trading_engine import TradingEngine
    
    if client:
        trading_engine = TradingEngine(symbol=config.SYMBOL, initial_capital=config.INITIAL_CAPITAL)
        trading_engine.client = client
        trading_engine.strategy = strategy
    else:
        trading_engine = None
        print("⚠️  Trading Engine não inicializado (sem cliente)")
    
    # 6. Interface
    print("🖥️  Inicializando interface...")
    import tkinter as tk
    from interface.modern_interface import QuantumTradingInterface
    
    root = tk.Tk()
    
    # Passar componentes manualmente para a interface
    app = QuantumTradingInterface(root)
    
    # Sobrescrever componentes se necessário
    if hasattr(app, 'trading_engine') and trading_engine:
        app.trading_engine = trading_engine
    
    if hasattr(app, 'client') and client:
        app.client = client
    
    if hasattr(app, 'strategy') and strategy:
        app.strategy = strategy
    
    # Configurar fechamento
    def on_closing():
        import tkinter.messagebox as messagebox
        if messagebox.askokcancel("Sair", "Deseja realmente sair?"):
            print("🔌 Encerrando...")
            try:
                if hasattr(app, 'cleanup'):
                    app.cleanup()
            except:
                pass
            root.destroy()
            sys.exit(0)
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    print("✅ Interface inicializada com sucesso!")
    print("▶️  Iniciando aplicação...")
    
    root.mainloop()
    
except KeyboardInterrupt:
    print("
⏹️  Interrompido pelo usuário")
    sys.exit(0)
except Exception as e:
    print(f"
❌ ERRO FATAL: {e}")
    import traceback
    traceback.print_exc()
    input("
Pressione Enter para sair...")
    sys.exit(1)
