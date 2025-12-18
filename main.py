"""
PONTO DE ENTRADA PRINCIPAL - ARQUITETURA OTIMIZADA
"""
import sys
import os
import tkinter as tk
from tkinter import messagebox
import logging

# Adicionar diretório raiz ao path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Importações corrigidas
from interface.modern_interface import QuantumTradingInterface
from utils.logger import setup_logging
from core.config import TradingConfig

def main():
    """Função principal com tratamento de erro robusto"""
    try:
        # Configurar logging
        setup_logging()
        logger = logging.getLogger(__name__)
        
        logger.info("=" * 60)
        logger.info("🚀 INICIANDO QUANTUM DOGE TRADING BOT")
        logger.info("=" * 60)
        
        # Carregar configuração
        config = TradingConfig()
        
        # Validar configuração
        if not config.validate_config():
            logger.error("❌ Configuração inválida. Verifique o arquivo .env")
            input("Pressione Enter para sair...")
            sys.exit(1)
        
        # Informações iniciais
        logger.info(f"🎯 Símbolo: {config.SYMBOL}")
        logger.info(f"💰 Capital inicial: ${config.INITIAL_CAPITAL:.2f}")
        logger.info(f"⚡ Timeframe: {config.FAST_TIMEFRAME}")
        logger.info(f"📊 Score mínimo: {config.ENTRY_SCORE_THRESHOLD}")
        
        if config.TESTNET_MODE:
            logger.info("🔧 MODO: TESTNET - Transações simuladas")
            logger.info("💡 Obtenha USDT teste: https://testnet.binance.vision/faucet-smart")
        else:
            logger.warning("🚨 🚨 🚨 MODO PRODUÇÃO ATIVADO 🚨 🚨 🚨")
            logger.warning("⚠️  Você está operando com DINHEIRO REAL!")
            logger.warning(f"💰 Capital REAL: ${config.INITIAL_CAPITAL}")
        
        # Inicializar interface
        logger.info("🖥️  Inicializando interface de trading...")
        
        root = tk.Tk()
        app = QuantumTradingInterface(root)
        
        # Configurar fechamento seguro
        def on_closing():
            if messagebox.askokcancel("Sair", "Deseja realmente sair?"):
                logger.info("🔌 Encerrando aplicação...")
                try:
                    app.cleanup()
                except:
                    pass
                root.destroy()
                sys.exit(0)
        
        root.protocol("WM_DELETE_WINDOW", on_closing)
        
        logger.info("✅ Interface inicializada com sucesso")
        logger.info("📈 Dashboard disponível em: http://localhost:8050 (se habilitado)")
        
        # Iniciar loop principal
        root.mainloop()
        
    except KeyboardInterrupt:
        logger.info("⏹️  Interrupção por usuário")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ ERRO FATAL: {e}", exc_info=True)
        input("Pressione Enter para sair...")
        sys.exit(1)

if __name__ == "__main__":
    main()