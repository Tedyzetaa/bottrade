"""
PONTO DE ENTRADA PRINCIPAL - ARQUITETURA OTIMIZADA
"""
import sys
import os

# ✅ CORREÇÃO CRÍTICA: Configurar encoding APENAS UMA VEZ, no início absoluto
def setup_encoding():
    """Configura encoding UTF-8 de forma segura"""
    if sys.platform == "win32":
        try:
            # Verificar se stdout não está fechado
            if not sys.stdout.closed and hasattr(sys.stdout, 'buffer'):
                import io
                # Criar novo wrapper apenas se necessário
                if not isinstance(sys.stdout, io.TextIOWrapper) or sys.stdout.encoding != 'utf-8':
                    sys.stdout = io.TextIOWrapper(
                        sys.stdout.buffer, 
                        encoding='utf-8', 
                        errors='replace'
                    )
                    sys.stderr = io.TextIOWrapper(
                        sys.stderr.buffer, 
                        encoding='utf-8', 
                        errors='replace'
                    )
        except Exception as e:
            print(f"⚠️  Aviso encoding: {e}")
    
    # Configurar variáveis de ambiente
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    os.environ['PYTHONUTF8'] = '1'

# Chamar ANTES de qualquer import
from utils.encoding_fix import fix_windows_encoding
fix_windows_encoding()
setup_encoding()

# Agora importar o resto
import tkinter as tk
from tkinter import messagebox
import logging

# Adicionar diretório raiz ao path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Importações corrigidas
try:
    from interface.modern_interface import QuantumTradingInterface
    from utils.logger import setup_logging
    from core.config import TradingConfig
except ImportError as e:
    print(f"❌ Erro de import: {e}")
    print("🔧 Verifique se todos os módulos estão instalados corretamente.")
    input("Pressione Enter para sair...")
    sys.exit(1)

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
            """Função segura para fechamento da aplicação"""
            try:
                if messagebox.askokcancel("Sair", "Deseja realmente sair do Quantum Doge Trader?"):
                    logger.info("🔌 Encerrando aplicação...")
                    
                    # Tentar cleanup apenas se o app existe
                    if 'app' in locals():
                        try:
                            app.cleanup()
                        except Exception as e:
                            logger.error(f"Erro no cleanup: {e}")
                    
                    # Fechar janela de forma segura
                    try:
                        root.quit()
                        root.destroy()
                    except Exception as e:
                        logger.error(f"Erro ao fechar janela: {e}")
                    
                    sys.exit(0)
            except Exception as e:
                print(f"❌ Erro no fechamento: {e}")
                sys.exit(1)
        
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
