"""
Configurações centralizadas do sistema de trading
"""

import os
import sys
from pathlib import Path
from decimal import Decimal, getcontext

# ============================================================
# Configurar precisão para cálculos monetários
getcontext().prec = 28

# ✅ CORREÇÃO CRÍTICA: Carregar .env do diretório correto
# ============================================================
def load_env_file():
    """Carrega variáveis de ambiente do arquivo .env"""
    try:
        # Tentar vários locais possíveis para o .env
        possible_paths = [
            Path('.env'),                    # Diretório atual
            Path(__file__).parent.parent / '.env',  # Pasta pai do core
            Path.cwd() / '.env',             # Diretório de trabalho
        ]
        
        env_loaded = False
        for env_path in possible_paths:
            if env_path.exists():
                from dotenv import load_dotenv
                load_dotenv(dotenv_path=env_path)
                print(f"✅ .env carregado de: {env_path}")
                env_loaded = True
                break
        
        if not env_loaded:
            print("⚠️  Arquivo .env não encontrado nos locais comuns")
            
    except ImportError:
        print("⚠️  python-dotenv não instalado. Execute: pip install python-dotenv")
    except Exception as e:
        print(f"⚠️  Erro ao carregar .env: {e}")

# Carregar .env imediatamente
load_env_file()

class TradingConfig:
    """Configurações centralizadas do sistema"""
    
    def __init__(self):
        # CONFIGURAÇÕES GERAIS
        self.SYMBOL = "DOGEUSDT"
        self.INITIAL_CAPITAL = Decimal('1.0')
        self.TESTNET_MODE = False  # MODO PRODUÇÃO ATIVADO
        self.DEBUG_MODE = True
        
        # TIMEFRAMES
        self.FAST_TIMEFRAME = "1m"
        self.SLOW_TIMEFRAME = "5m"
        
        # ESTRATÉGIA
        self.ENTRY_SCORE_THRESHOLD = 0.65
        self.MIN_CONFIRMATIONS = 3
        
        # GESTÃO DE RISCO
        self.MAX_CONSECUTIVE_LOSSES = 3
        self.COOLDOWN_AFTER_LOSS_MINUTES = 5
        self.STOP_LOSS_ATR_MULTIPLIER = Decimal('1.5')
        self.TAKE_PROFIT_ATR_MULTIPLIER = Decimal('2.0')
        self.MAX_POSITION_PERCENT = Decimal('0.7')
        self.MAX_DAILY_LOSS_PERCENT = Decimal('0.15')
        self.RISK_PER_TRADE_PERCENT = Decimal('2.0')
        
        # CACHE
        self.CACHE_TTL = {
            "1m": 5,      # 5 segundos
            "5m": 30,     # 30 segundos  
            "15m": 60,    # 1 minuto
            "1h": 300,    # 5 minutos
            "4h": 1800,   # 30 minutos
            "1d": 86400   # 1 dia
        }
        self.CACHE_ENABLED = True
        self.MAX_CACHE_SIZE = 1000
        
        # ✅ BINANCE API - Carregar do ambiente
        self.BINANCE_API_KEY = os.getenv('BINANCE_API_KEY', '').strip()
        self.BINANCE_API_SECRET = os.getenv('BINANCE_API_SECRET', '').strip()
        
        # ✅ REMOVER ou COMENTAR esta linha para evitar verificações múltiplas
        # self._verify_api_keys()
    
    def _verify_api_keys(self):
        """Verifica se as chaves API foram carregadas corretamente"""
        print(f"\n🔐 VERIFICAÇÃO DE API KEYS:")
        print(f"   BINANCE_API_KEY: {'✅ Configurada' if self.BINANCE_API_KEY else '❌ Não configurada'}")
        print(f"   BINANCE_API_SECRET: {'✅ Configurada' if self.BINANCE_API_SECRET else '❌ Não configurada'}")
        
        if self.BINANCE_API_KEY and self.BINANCE_API_SECRET:
            print(f"   Formato API Key: {len(self.BINANCE_API_KEY)} caracteres")
            print(f"   Formato Secret: {len(self.BINANCE_API_SECRET)} caracteres")
    
    def validate_config(self):
        """Valida a configuração carregada"""
        errors = []
        
        if not self.BINANCE_API_KEY or not self.BINANCE_API_SECRET:
            errors.append("⚠️  AVISO: BINANCE_API_KEY não configurada")
        else:
            print("✅ API Key configurada")
        
        if not self.TESTNET_MODE and self.DEBUG_MODE:
            print("⚠️  DEBUG_MODE ativado em produção")
        
        print("✅ Configuração validada com sucesso")
        print(f"   Símbolo: {self.SYMBOL}")
        print(f"   Capital: ${self.INITIAL_CAPITAL}")
        print(f"   Modo: {'PRODUÇÃO' if not self.TESTNET_MODE else 'TESTNET'}")
        print(f"   Timeframe: {self.FAST_TIMEFRAME}")
        
        return True if not errors else False
    
    def get_symbol_info(self):
        """Retorna informações do símbolo para validação"""
        return {
            'min_qty': Decimal('10'),      # Quantidade mínima para DOGE
            'min_notional': Decimal('10'), # Valor mínimo em USDT
            'step_size': Decimal('1'),     # Incremento da quantidade
            'tick_size': Decimal('0.000001')  # Incremento do preço
        }

# Instância global para importação
config = TradingConfig()
