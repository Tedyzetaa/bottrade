"""
SISTEMA DE LOGGING AVANÇADO - Logs estruturados com múltiplos handlers
"""
import logging
import sys
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
import colorama
from colorama import Fore, Back, Style

colorama.init(autoreset=True)

class ColoredFormatter(logging.Formatter):
    """Formatter colorido para console"""
    
    COLORS = {
        'DEBUG': Fore.CYAN,
        'INFO': Fore.GREEN,
        'WARNING': Fore.YELLOW,
        'ERROR': Fore.RED,
        'CRITICAL': Fore.RED + Back.WHITE + Style.BRIGHT
    }
    
    SYMBOLS = {
        'DEBUG': '🔍',
        'INFO': 'ℹ️',
        'WARNING': '⚠️',
        'ERROR': '❌',
        'CRITICAL': '💥'
    }
    
    def format(self, record):
        # Adicionar símbolo e cor
        color = self.COLORS.get(record.levelname, '')
        symbol = self.SYMBOLS.get(record.levelname, '')
        
        # Formatar mensagem
        record.msg = f"{color}{symbol} {record.msg}"
        
        # Resetar cor no final
        record.msg += Style.RESET_ALL
        
        return super().format(record)

def setup_logging(log_level: str = 'INFO', log_file: str = None):
    """
    Configura sistema de logging avançado
    
    Args:
        log_level: Nível de log (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Arquivo para logs (None para usar padrão)
    """
    # Criar diretório de logs se não existir
    if not os.path.exists('logs'):
        os.makedirs('logs')
    
    # Nome do arquivo padrão
    if log_file is None:
        log_file = f"logs/trading_bot_{datetime.now().strftime('%Y%m%d')}.log"
    
    # Configurar root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Remover handlers existentes
    root_logger.handlers.clear()
    
    # 1. Handler para console (colorido)
    console_handler = logging.StreamHandler(sys.stdout)
    console_formatter = ColoredFormatter(
        '%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s',
        datefmt='%H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    console_handler.setLevel(getattr(logging, log_level.upper()))
    root_logger.addHandler(console_handler)
    
    # 2. Handler para arquivo (rotativo por tamanho)
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=10,
        encoding='utf-8'
    )
    file_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.DEBUG)  # Log completo no arquivo
    root_logger.addHandler(file_handler)
    
    # 3. Handler para arquivo de erros (separado)
    error_handler = TimedRotatingFileHandler(
        f"logs/errors_{datetime.now().strftime('%Y%m%d')}.log",
        when='midnight',
        interval=1,
        backupCount=30
    )
    error_handler.setFormatter(file_formatter)
    error_handler.setLevel(logging.ERROR)
    root_logger.addHandler(error_handler)
    
    # 4. Handler para auditoria de trades
    trade_handler = RotatingFileHandler(
        f"logs/trades_{datetime.now().strftime('%Y%m%d')}.log",
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=30
    )
    trade_formatter = logging.Formatter(
        '%(asctime)s | TRADE | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    trade_handler.setFormatter(trade_formatter)
    trade_handler.setLevel(logging.INFO)
    
    # Logger específico para trades
    trade_logger = logging.getLogger('trades')
    trade_logger.propagate = False
    trade_logger.addHandler(trade_handler)
    
    # Configurar bibliotecas externas
    logging.getLogger('binance').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('matplotlib').setLevel(logging.WARNING)
    
    logging.info(f"✅ Sistema de logging configurado (nível: {log_level})")
    logging.info(f"📁 Logs salvos em: {log_file}")

def get_trade_logger():
    """Retorna logger específico para trades"""
    return logging.getLogger('trades')

def log_trade(trade_data: dict):
    """Registra trade de forma estruturada"""
    trade_logger = get_trade_logger()
    
    log_message = (
        f"SYMBOL={trade_data.get('symbol', 'UNKNOWN')} | "
        f"SIDE={trade_data.get('side', 'UNKNOWN')} | "
        f"PRICE={trade_data.get('price', 0):.6f} | "
        f"QUANTITY={trade_data.get('quantity', 0):.2f} | "
        f"TOTAL={trade_data.get('total', 0):.6f} | "
        f"PNL={trade_data.get('pnl', 0):.4f} | "
        f"PNL_PERCENT={trade_data.get('pnl_percent', 0):.2f}% | "
        f"REASON={trade_data.get('reason', 'UNKNOWN')} | "
        f"ORDER_ID={trade_data.get('order_id', 'N/A')}"
    )
    
    trade_logger.info(log_message)
    
    # Também log no console
    pnl = trade_data.get('pnl', 0)
    pnl_percent = trade_data.get('pnl_percent', 0)
    
    if pnl > 0:
        color = Fore.GREEN
        symbol = '✅'
    else:
        color = Fore.RED
        symbol = '❌'
    
    console_message = (
        f"{symbol} {trade_data.get('side', 'TRADE')} | "
        f"{trade_data.get('symbol', 'UNKNOWN')} | "
        f"${trade_data.get('price', 0):.6f} | "
        f"{trade_data.get('quantity', 0):.2f} units | "
        f"{color}P&L: ${pnl:.4f} ({pnl_percent:+.2f}%){Style.RESET_ALL}"
    )
    
    logging.getLogger(__name__).info(console_message)

def log_market_event(event_type: str, event_data: dict):
    """Registra evento de mercado"""
    logger = logging.getLogger('market_events')
    
    log_message = (
        f"EVENT={event_type} | "
        f"SYMBOL={event_data.get('symbol', 'UNKNOWN')} | "
        f"PRICE={event_data.get('price', 0):.6f} | "
        f"VOLUME={event_data.get('volume', 0):.2f} | "
        f"CHANGE={event_data.get('change_percent', 0):.2f}% | "
        f"TIMESTAMP={event_data.get('timestamp', 'N/A')}"
    )
    
    logger.info(log_message)
    
    # Log colorido no console para eventos importantes
    if event_type in ['PRICE_BREAKOUT', 'VOLUME_SURGE', 'MARKET_CRASH']:
        if event_type == 'PRICE_BREAKOUT':
            color = Fore.YELLOW
            symbol = '🚀'
        elif event_type == 'VOLUME_SURGE':
            color = Fore.CYAN
            symbol = '📈'
        else:  # MARKET_CRASH
            color = Fore.RED
            symbol = '📉'
        
        console_message = (
            f"{symbol} {color}{event_type}{Style.RESET_ALL} | "
            f"{event_data.get('symbol', 'UNKNOWN')} | "
            f"${event_data.get('price', 0):.6f} | "
            f"Change: {event_data.get('change_percent', 0):.2f}%"
        )
        
        logging.getLogger(__name__).warning(console_message)

def get_performance_stats() -> dict:
    """Retorna estatísticas de performance do logging"""
    root_logger = logging.getLogger()
    
    stats = {
        'loggers_count': len(logging.Logger.manager.loggerDict),
        'handlers_count': len(root_logger.handlers),
        'log_files': []
    }
    
    # Contar arquivos de log
    if os.path.exists('logs'):
        log_files = [f for f in os.listdir('logs') if f.endswith('.log')]
        stats['log_files_count'] = len(log_files)
        stats['log_files'] = log_files[:10]  # Primeiros 10
    
    return stats

if __name__ == "__main__":
    # Exemplo de uso
    setup_logging('DEBUG')
    
    logger = logging.getLogger(__name__)
    
    logger.debug("Mensagem de debug")
    logger.info("Mensagem informativa")
    logger.warning("Aviso importante")
    logger.error("Erro ocorreu")
    logger.critical("Erro crítico!")
    
    # Exemplo de trade log
    trade_data = {
        'symbol': 'DOGEUSDT',
        'side': 'BUY',
        'price': 0.123456,
        'quantity': 100.0,
        'total': 12.3456,
        'pnl': 0.5,
        'pnl_percent': 4.05,
        'reason': 'SIGNAL',
        'order_id': '123456789'
    }
    
    log_trade(trade_data)
    
    # Estatísticas
    print(f"\n📊 Estatísticas de logging: {get_performance_stats()}")