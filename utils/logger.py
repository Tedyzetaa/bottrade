"""
Sistema de logging otimizado para Windows com suporte a Unicode
"""
import logging
import sys
import os
from logging.handlers import RotatingFileHandler
from datetime import datetime

# ✅ CORREÇÃO SEGURA PARA WINDOWS
def setup_system_encoding():
    """Configura encoding do sistema de forma segura"""
    if sys.platform == "win32":
        try:
            # Configurar variáveis de ambiente
            os.environ['PYTHONIOENCODING'] = 'utf-8'
            os.environ['PYTHONUTF8'] = '1'
            
            # Tentar configurar stdout/stderr, mas não forçar se já estiver configurado
            try:
                import io
                # Apenas configurar se ainda não estiver configurado
                if not isinstance(sys.stdout, io.TextIOWrapper) or sys.stdout.encoding != 'utf-8':
                    sys.stdout = io.TextIOWrapper(
                        sys.stdout.buffer, 
                        encoding='utf-8', 
                        errors='replace',
                        line_buffering=True
                    )
                
                if not isinstance(sys.stderr, io.TextIOWrapper) or sys.stderr.encoding != 'utf-8':
                    sys.stderr = io.TextIOWrapper(
                        sys.stderr.buffer, 
                        encoding='utf-8', 
                        errors='replace',
                        line_buffering=True
                    )
            except Exception:
                pass  # Ignorar se não conseguir configurar
            
            return True
        except Exception as e:
            print(f"⚠️  Aviso encoding: {e}")
            return False
    return True

# ✅ Handler personalizado para Windows
class SafeConsoleHandler(logging.StreamHandler):
    """Handler seguro para console no Windows"""
    
    def emit(self, record):
        try:
            msg = self.format(record)
            
            # Filtrar caracteres problemáticos no Windows
            if sys.platform == "win32":
                # Lista de caracteres Unicode problemáticos com fallback
                char_replacements = {
                    '❌': '[ERRO]',
                    '✅': '[OK]',
                    '⚠️': '[AVISO]',
                    '🚀': '[INICIO]',
                    '🚨': '[ALERTA]',
                    '📊': '[DADOS]',
                    '💰': '[DINHEIRO]',
                    '🎯': '[ALVO]',
                    '🔧': '[CONFIG]',
                    '📈': '[GRAFICO]',
                    '⚡': '[RAPIDO]',
                    '🔄': '[ATUALIZAR]',
                    '📁': '[ARQUIVO]',
                    '🖥️': '[INTERFACE]',
                    '🔌': '[DESLIGAR]',
                    '🧹': '[LIMPEZA]',
                    '⏹️': '[PARAR]',
                    '🔍': '[ANALISE]',
                    '🛑': '[PARADO]',
                    '📋': '[RELATORIO]',
                    '🔧': '[AJUSTE]',
                    '📱': '[TWITTER]',
                    '🔔': '[NOTIFICACAO]',
                    '💾': '[SALVAR]',
                    '📎': '[ANEXO]',
                    '🔐': '[SEGURO]',
                    '📌': '[FIXO]',
                    '🎮': '[CONTROLE]',
                    '🛠️': '[FERRAMENTA]',
                    '📦': '[PACOTE]',
                    '🎲': '[SORTEIO]',
                    '🔮': '[PREVISAO]',
                    '📯': '[ANUNCIO]',
                    '📡': '[SINAL]',
                    '💡': '[IDEA]',
                    '🔋': '[ENERGIA]',
                    '🕹️': '[CONTROLE]',
                    '🎰': '[CASSINO]',
                    '🖨️': '[IMPRESSORA]',
                    '🖱️': '[MOUSE]',
                    '🖲️': '[TRACKBALL]',
                    '💽': '[DISCO]',
                    '💾': '[DISQUETE]',
                    '💿': '[CD]',
                    '📀': '[DVD]',
                    '🎥': '[FILME]',
                    '📺': '[TV]',
                    '📷': '[CAMERA]',
                    '📹': '[VIDEOCAMERA]',
                    '🎙️': '[MICROFONE]',
                    '🎚️': '[CONTROLE]',
                    '🎛️': '[KNOBS]',
                    '📻': '[RADIO]',
                    '🎸': '[GUITARRA]',
                    '🎹': '[TECLADO]',
                    '🥁': '[BATERIA]',
                    '🎷': '[SAXOFONE]',
                    '🎺': '[TROMPETE]',
                    '🎻': '[VIOLINO]',
                    '🎬': '[CLAQUE]',
                    '🏆': '[TROFEU]',
                    '🥇': '[MEDALHA]',
                    '🥈': '[MEDALHA]',
                    '🥉': '[MEDALHA]',
                    '⚽': '[BOLA]',
                    '🏀': '[BASQUETE]',
                    '🏈': '[FOOTBALL]',
                    '⚾': '[BASEBALL]',
                    '🎾': '[TENIS]',
                    '🏐': '[VOLEI]',
                    '🏉': '[RUGBY]',
                    '🎱': '[BILHAR]',
                    '🏓': '[PINGPONG]',
                    '🏸': '[BADMINTON]',
                    '🥅': '[GOL]',
                    '🏒': '[HOCKEY]',
                    '🏑': '[HOCKEY]',
                    '🥍': '[LACROSSE]',
                    '🏏': '[CRICKET]',
                    '⛳': '[GOLFE]',
                    '🏹': '[ARCO]',
                    '🎣': '[PESCA]',
                    '🥊': '[BOXING]',
                    '🥋': '[MARTIAL]',
                    '🎽': '[CAMISA]',
                    '🛹': '[SKATE]',
                    '🛷': '[SLED]',
                    '⛸️': '[PATTINS]',
                    '🥌': '[CURLING]',
                    '🎿': '[SKI]',
                    '⛷️': '[SKIER]',
                    '🏂': '[SNOWBOARD]',
                    '🏋️': '[LEVANTAR]',
                    '🤼': '[LUTAR]',
                    '🤸': '[ACROBATA]',
                    '🤺': '[ESGRIMA]',
                    '🤾': '[HANDBALL]',
                    '🏌️': '[GOLFISTA]',
                    '🏇': '[CAVALO]',
                    '🧘': '[YOGA]',
                    '🎯': '[ALVO]',
                    '🪀': '[IOIO]',
                    '🪁': '[PIPA]',
                    '🔫': '[ARMA]',
                    '🏹': '[ARCO]',
                }
                
                # Substituir caracteres problemáticos
                for char, replacement in char_replacements.items():
                    msg = msg.replace(char, replacement)
            
            stream = self.stream
            stream.write(msg + self.terminator)
            self.flush()
            
        except UnicodeEncodeError:
            # Fallback: usar encoding ASCII com substituição
            try:
                msg = self.format(record)
                safe_msg = msg.encode('ascii', 'replace').decode('ascii')
                stream = self.stream
                stream.write(safe_msg + self.terminator)
                self.flush()
            except:
                pass  # Ignorar completamente se ainda falhar
        except Exception:
            self.handleError(record)

def setup_logging(level=logging.INFO):
    """Configura sistema de logging robusto"""
    
    # Aplicar correção de encoding
    setup_system_encoding()
    
    # Configurar formato do log
    log_format = '%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s'
    date_format = '%H:%M:%S'
    
    # Criar diretório de logs se não existir
    log_dir = 'logs'
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Nome do arquivo de log com timestamp
    log_filename = os.path.join(log_dir, f'trading_bot_{datetime.now().strftime("%Y%m%d")}.log')
    
    # Configurar root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # Remover handlers existentes
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # ✅ Handler para arquivo (sempre com UTF-8)
    try:
        file_handler = RotatingFileHandler(
            log_filename,
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_formatter = logging.Formatter(log_format, datefmt=date_format)
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)
    except Exception as e:
        print(f"⚠️  Não foi possível configurar log em arquivo: {e}")
    
    # ✅ Handler para console (com tratamento especial para Windows)
    try:
        if sys.platform == "win32":
            console_handler = SafeConsoleHandler(sys.stdout)
        else:
            console_handler = logging.StreamHandler(sys.stdout)
        
        console_formatter = logging.Formatter(log_format, datefmt=date_format)
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
    except Exception as e:
        print(f"⚠️  Não foi possível configurar console: {e}")
    
    # ✅ Desativar loggers de terceiros que causam problemas
    noisy_loggers = [
        'matplotlib', 'asyncio', 'binance', 'urllib3',
        'chardet', 'websockets', 'PIL', 'numexpr'
    ]
    
    for logger_name in noisy_loggers:
        logging.getLogger(logger_name).setLevel(logging.WARNING)
    
    # Log inicial SIMPLES (sem emojis para garantir)
    try:
        root_logger.info("Sistema de logging configurado (nivel: %s)", logging.getLevelName(level))
        root_logger.info("Logs salvos em: %s", log_filename)
    except:
        print(f"[INFO] Sistema de logging configurado (nivel: {logging.getLevelName(level)})")
        print(f"[INFO] Logs salvos em: {log_filename}")
    
    return root_logger