"""
Arquivo de inicialização sem emojis para Windows
"""
import sys
import os
import logging

# Adicionar diretório atual ao path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configurar logging básico SEM EMOJIS
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('trading_bot.log', encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)

def check_imports():
    """Verifica se todas as importações funcionam"""
    try:
        logger.info("Verificando importacoes...")
        
        # Testar importações core
        from core.config import TradingConfig
        logger.info("core.config importado")
        
        from core.binance_client import BinanceClient
        logger.info("core.binance_client importado")
        
        from core.trading_engine import TradingEngine
        logger.info("core.trading_engine importado")
        
        from data.data_fetcher import DataFetcher
        logger.info("data.data_fetcher importado")
        
        from data.technical_analysis import TechnicalAnalyzer
        logger.info("data.technical_analysis importado")
        
        from utils.logger import setup_logging
        logger.info("utils.logger importado")
        
        # Tentar importar interface
        try:
            from interface.modern_interface import QuantumTradingInterface
            logger.info("interface.modern_interface importado")
        except ImportError as e:
            logger.warning(f"Interface nao disponivel: {e}")
            
        logger.info("Todas as importacoes basicas verificadas!")
        return True
        
    except ImportError as e:
        logger.error(f"Erro de importacao: {e}")
        logger.error("Estrutura de diretorios esperada:")
        logger.error("bottrade5/")
        logger.error("|-- core/")
        logger.error("|-- data/")
        logger.error("|-- interface/")
        logger.error("|-- utils/")
        return False
    except Exception as e:
        logger.error(f"Erro inesperado: {e}")
        return False

def main():
    """Função principal"""
    logger.info("Iniciando Quantum Doge Trader...")
    
    # Verificar importações
    if not check_imports():
        logger.error("Falha nas importacoes. Verifique a estrutura de diretorios.")
        input("Pressione Enter para sair...")
        return
    
    # Carregar configuração
    try:
        from core.config import TradingConfig
        config = TradingConfig()
        
        if not config.validate_config():
            logger.error("Configuracao invalida")
            return
            
        logger.info(f"Configuracao carregada: {config.SYMBOL}")
        
        # Iniciar interface se disponível
        try:
            import tkinter as tk
            from interface.modern_interface import QuantumTradingInterface
            
            root = tk.Tk()
            app = QuantumTradingInterface(root)
            root.mainloop()
            
        except ImportError as e:
            logger.warning(f"Interface grafica nao disponivel: {e}")
            logger.info("Iniciando em modo console...")
            start_console_mode(config)
            
    except Exception as e:
        logger.error(f"Erro fatal: {e}", exc_info=True)
        input("Pressione Enter para sair...")

def start_console_mode(config):
    """Inicia o bot em modo console"""
    import asyncio
    
    async def run_trading():
        from core.trading_engine import TradingEngine
        
        engine = TradingEngine()
        
        # Inicializar
        if await engine.initialize():
            logger.info("Trading Engine inicializado")
            
            # Configurar trading automático
            engine.auto_trading = True
            
            # Manter rodando
            while True:
                await asyncio.sleep(10)
        else:
            logger.error("Falha ao inicializar Trading Engine")
    
    # Executar loop assíncrono
    asyncio.run(run_trading())

if __name__ == "__main__":
    main()