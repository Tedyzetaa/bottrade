"""
Configurações centralizadas do sistema de trading.
Implementa padrão Singleton para acesso global à configuração.
"""
import os
from pathlib import Path
from typing import Dict, Any, Optional
from decimal import Decimal
import json
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)

class TradingConfig:
    """Classe de configuração para o sistema de trading."""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TradingConfig, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        # Carregar variáveis de ambiente
        self._load_environment()
        
        # Configurações principais
        self._setup_config()
        
        self._initialized = True
        logger.info("Configuracao inicializada")
    
    def _load_environment(self):
        """Carrega variáveis de ambiente do arquivo .env"""
        try:
            # Buscar arquivo .env no diretório raiz
            env_path = Path(__file__).parent.parent / '.env'
            if env_path.exists():
                load_dotenv(dotenv_path=env_path)
                logger.info(f"Arquivo .env carregado: {env_path}")
            else:
                logger.warning("Arquivo .env nao encontrado. Usando variaveis de ambiente do sistema")
        except Exception as e:
            logger.error(f"Erro ao carregar .env: {e}")
    
    def _setup_config(self):
        """Configura todos os parâmetros do sistema"""
        
        # === BINANCE API CONFIG ===
        self.BINANCE_API_KEY = os.getenv("BINANCE_API_KEY", "")
        self.BINANCE_API_SECRET = os.getenv("BINANCE_API_SECRET", "")
        self.TESTNET_MODE = os.getenv("TESTNET_MODE", "False").lower() == "true"  # Mudado para False por padrão
        
        # === TRADING PARAMETERS ===
        self.SYMBOL = os.getenv("TRADING_SYMBOL", "DOGEUSDT")
        self.INITIAL_CAPITAL = Decimal(os.getenv("INITIAL_CAPITAL", "4.00"))
        
        # === TIMEFRAMES ===
        self.FAST_TIMEFRAME = os.getenv("FAST_TIMEFRAME", "1m")
        self.SLOW_TIMEFRAME = os.getenv("SLOW_TIMEFRAME", "5m")
        self.ANALYSIS_TIMEFRAMES = ['1m', '5m', '15m', '1h']
        
        # === STRATEGY PARAMETERS ===
        self.ENTRY_SCORE_THRESHOLD = Decimal(os.getenv("ENTRY_SCORE_THRESHOLD", "0.65"))
        self.MIN_CONFIRMATIONS = int(os.getenv("MIN_CONFIRMATIONS", "3"))
        
        # Indicadores técnicos
        self.EMA_FAST = int(os.getenv("EMA_FAST", "9"))
        self.EMA_SLOW = int(os.getenv("EMA_SLOW", "21"))
        self.EMA_TREND = int(os.getenv("EMA_TREND", "50"))
        self.RSI_PERIOD = int(os.getenv("RSI_PERIOD", "14"))
        self.RSI_OVERSOLD = Decimal(os.getenv("RSI_OVERSOLD", "35"))
        self.RSI_OVERBOUGHT = Decimal(os.getenv("RSI_OVERBOUGHT", "70"))
        self.MACD_FAST = int(os.getenv("MACD_FAST", "12"))
        self.MACD_SLOW = int(os.getenv("MACD_SLOW", "26"))
        self.MACD_SIGNAL = int(os.getenv("MACD_SIGNAL", "9"))
        self.BB_PERIOD = int(os.getenv("BB_PERIOD", "20"))
        self.BB_STD = Decimal(os.getenv("BB_STD", "2.0"))
        self.ATR_PERIOD = int(os.getenv("ATR_PERIOD", "14"))
        
        # Pesos dos fatores de entrada
        self.FACTOR_WEIGHTS = {
            'rsi_score': Decimal("0.25"),
            'bb_position': Decimal("0.20"),
            'volume_surge': Decimal("0.20"),
            'momentum': Decimal("0.15"),
            'trend_alignment': Decimal("0.10"),
            'vwap_distance': Decimal("0.10")
        }
        
        # === RISK MANAGEMENT ===
        self.MAX_POSITION_SIZE_PERCENT = Decimal(os.getenv("MAX_POSITION_SIZE_PERCENT", "70"))
        self.STOP_LOSS_ATR_MULTIPLIER = Decimal(os.getenv("STOP_LOSS_ATR_MULTIPLIER", "1.5"))
        self.TAKE_PROFIT_ATR_MULTIPLIER = Decimal(os.getenv("TAKE_PROFIT_ATR_MULTIPLIER", "2.0"))
        self.MAX_DAILY_LOSS_PERCENT = Decimal(os.getenv("MAX_DAILY_LOSS_PERCENT", "15"))
        self.MAX_CONSECUTIVE_LOSSES = int(os.getenv("MAX_CONSECUTIVE_LOSSES", "3"))
        self.MAX_DAILY_TRADES = int(os.getenv("MAX_DAILY_TRADES", "10"))
        self.RISK_PER_TRADE_PERCENT = Decimal(os.getenv("RISK_PER_TRADE_PERCENT", "2"))
        
        # === Advanced Optimization Settings ===
        self.OPTIMIZATION_CONFIG = {
            'ENABLED': True,
            'OPTIMIZATION_INTERVAL': 100,  # Re-optimize every 100 trades
            'BAYESIAN_OPTIMIZATION': True,
            'N_CALLS': 50,
            'N_RANDOM_STARTS': 10,
            'ROLLING_WINDOW_SIZE': 500,
            'ROLLING_STEP_SIZE': 100
        }

        # === Advanced Factors Settings ===
        self.ADVANCED_FACTORS = {
            'ENABLED': True,
            'VWAP_SLOPE_PERIOD': 20,
            'ORDER_FLOW_DEPTH': 10,
            'SENTIMENT_ANALYSIS': False,  # Integrate with external API
            'MARKET_MICROSTRUCTURE': True
        }

        # === Advanced Risk Management Settings ===
        self.RISK_MANAGEMENT = {
            'VAR_ENABLED': True,
            'VAR_CONFIDENCE_LEVEL': 0.95,
            'VAR_THRESHOLD_PERCENT': 5.0,
            'DYNAMIC_STOP_LOSS': True,
            'TRAILING_STOP_ENABLED': True,
            'PARTIAL_TAKE_PROFIT_ENABLED': True,
            'PARTIAL_TP_LEVELS': 3
        }

        # === Multi-Timeframe Settings ===
        self.MULTI_TIMEFRAME = {
            'ENABLED': True,
            'CONFIRMATION_TIMEFRAMES': ['1m', '5m', '15m'],
            'MIN_CONFIRMATIONS': 2
        }

        # === Execution Settings ===
        self.EXECUTION = {
            'SMART_ORDER_ROUTING': False,  # For multiple exchanges
            'MARKET_MAKING': False,
            'MIN_SPREAD_PERCENT': 0.1,
            'MAX_SLIPPAGE_PERCENT': 0.5
        }

        # === UI Settings ===
        self.UI_CONFIG = {
            'REAL_TIME_SCORE_CHART': True,
            'FACTOR_HEATMAP': True,
            'RISK_DASHBOARD': True,
            'ALERTS_ENABLED': True,
            'PERFORMANCE_METRICS': True
        }

        # === Derived Advanced Settings ===
        # Optimization
        self.OPTIMIZATION_ENABLED = self.OPTIMIZATION_CONFIG['ENABLED']
        self.OPTIMIZATION_INTERVAL = self.OPTIMIZATION_CONFIG['OPTIMIZATION_INTERVAL']
        # Advanced Factors
        self.VWAP_SLOPE_PERIOD = self.ADVANCED_FACTORS['VWAP_SLOPE_PERIOD']
        self.ORDER_FLOW_DEPTH = self.ADVANCED_FACTORS['ORDER_FLOW_DEPTH']
        # Risk Management
        self.VAR_ENABLED = self.RISK_MANAGEMENT['VAR_ENABLED']
        self.VAR_CONFIDENCE_LEVEL = self.RISK_MANAGEMENT['VAR_CONFIDENCE_LEVEL']
        self.DYNAMIC_STOP_LOSS = self.RISK_MANAGEMENT['DYNAMIC_STOP_LOSS']
        self.TRAILING_STOP_ENABLED = self.RISK_MANAGEMENT['TRAILING_STOP_ENABLED']
        self.PARTIAL_TAKE_PROFIT_ENABLED = self.RISK_MANAGEMENT['PARTIAL_TAKE_PROFIT_ENABLED']
        self.PARTIAL_TP_LEVELS = self.RISK_MANAGEMENT['PARTIAL_TP_LEVELS']
        # Multi-Timeframe
        self.MULTI_TIMEFRAME_CONFIRMATIONS = self.MULTI_TIMEFRAME['ENABLED']
        self.CONFIRMATION_TIMEFRAMES = self.MULTI_TIMEFRAME['CONFIRMATION_TIMEFRAMES']
        self.MIN_CONFIRMATIONS = self.MULTI_TIMEFRAME['MIN_CONFIRMATIONS']

        # === PERFORMANCE ===
        self.REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "10"))
        self.CACHE_TTL = {
            '1m': 1,    # 1 segundo
            '5m': 5,    # 5 segundos
            '15m': 15,  # 15 segundos
            '1h': 30    # 30 segundos
        }
        
        # === UI/UX ===
        self.THEME_COLORS = {
            'background': '#0f0f23',
            'accent': '#00ffcc',
            'success': '#00ff88',
            'error': '#ff4444',
            'warning': '#ffff00',
            'info': '#00aaff',
            'analysis': '#ffaa00'
        }
        
        # === PATHS ===
        self.BASE_DIR = Path(__file__).parent.parent
        self.LOGS_DIR = self.BASE_DIR / "logs"
        self.DATA_DIR = self.BASE_DIR / "data"
        self.CONFIG_DIR = self.BASE_DIR / "config"
        
        # Criar diretórios se não existirem
        self.LOGS_DIR.mkdir(exist_ok=True)
        self.DATA_DIR.mkdir(exist_ok=True)
        self.CONFIG_DIR.mkdir(exist_ok=True)
    
    def validate_config(self) -> bool:
        """
        Valida a configuração do sistema.
        
        Returns:
            bool: True se a configuração é válida
        """
        errors = []
        
        # Validar API keys - MENOS RESTRITIVO
        if not self.BINANCE_API_KEY:
            errors.append("API Key nao pode estar vazia")
            
        if not self.BINANCE_API_SECRET:
            errors.append("API Secret nao pode estar vazia")
        
        # Validar parâmetros de trading
        if self.INITIAL_CAPITAL <= Decimal('0'):
            errors.append("Capital inicial deve ser positivo")
            
        if not Decimal('0.5') <= self.ENTRY_SCORE_THRESHOLD <= Decimal('0.9'):
            errors.append("Threshold de entrada deve estar entre 0.5 e 0.9")
            
        # Validar timeframes
        valid_timeframes = ['1m', '3m', '5m', '15m', '30m', '1h', '2h', '4h', '6h', '8h', '12h', '1d']
        if self.FAST_TIMEFRAME not in valid_timeframes:
            errors.append(f"Timeframe rapido invalido: {self.FAST_TIMEFRAME}")
            
        if self.SLOW_TIMEFRAME not in valid_timeframes:
            errors.append(f"Timeframe lento invalido: {self.SLOW_TIMEFRAME}")
        
        # Validar pesos dos fatores
        total_weight = sum(self.FACTOR_WEIGHTS.values())
        if total_weight != Decimal('1.0'):
            errors.append(f"Soma dos pesos dos fatores deve ser 1.0, mas e {total_weight}")
        
        if errors:
            logger.error("Erros na configuracao:")
            for error in errors:
                logger.error(f"  - {error}")
            return False
            
        return True
    
    def get_api_url(self) -> str:
        """Retorna URL da API baseado no modo"""
        if self.TESTNET_MODE:
            return "https://testnet.binance.vision"
        return "https://api.binance.com"
    
    def get_websocket_url(self) -> str:
        """Retorna URL do WebSocket baseado no modo"""
        if self.TESTNET_MODE:
            return "wss://testnet.binance.vision/ws"
        return "wss://stream.binance.com:9443/ws"
    
    def get_symbol_info(self) -> Dict[str, Any]:
        """Retorna informações do símbolo configurado"""
        # Para DOGEUSDT
        return {
            'symbol': 'DOGEUSDT',
            'base_asset': 'DOGE',
            'quote_asset': 'USDT',
            'min_qty': Decimal('10.0'),
            'step_size': Decimal('0.1'),
            'tick_size': Decimal('0.000001'),
            'min_notional': Decimal('5.0')
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte configuração para dicionário"""
        return {
            'binance': {
                'api_key': '***' + self.BINANCE_API_KEY[-4:] if self.BINANCE_API_KEY else '',
                'testnet': self.TESTNET_MODE,
                'symbol': self.SYMBOL
            },
            'trading': {
                'initial_capital': float(self.INITIAL_CAPITAL),
                'fast_timeframe': self.FAST_TIMEFRAME,
                'entry_score_threshold': float(self.ENTRY_SCORE_THRESHOLD)
            },
            'strategy': {
                'ema_fast': self.EMA_FAST,
                'ema_slow': self.EMA_SLOW,
                'rsi_period': self.RSI_PERIOD,
                'factor_weights': {k: float(v) for k, v in self.FACTOR_WEIGHTS.items()}
            },
            'risk': {
                'max_position_percent': float(self.MAX_POSITION_SIZE_PERCENT),
                'stop_loss_multiplier': float(self.STOP_LOSS_ATR_MULTIPLIER),
                'max_daily_loss_percent': float(self.MAX_DAILY_LOSS_PERCENT)
            }
        }
    
    def save_to_file(self, filename: str = "config_backup.json"):
        """Salva configuração em arquivo"""
        try:
            config_path = self.CONFIG_DIR / filename
            with open(config_path, 'w') as f:
                json.dump(self.to_dict(), f, indent=2)
            logger.info(f"Configuracao salva em: {config_path}")
        except Exception as e:
            logger.error(f"Erro ao salvar configuracao: {e}")
    
    @classmethod
    def load_from_file(cls, filename: str = "config_backup.json") -> Optional[Dict[str, Any]]:
        """Carrega configuração de arquivo"""
        try:
            config_path = cls().CONFIG_DIR / filename
            if config_path.exists():
                with open(config_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Erro ao carregar configuracao: {e}")
        return None
    
    def update_from_dict(self, config_dict: Dict[str, Any]):
        """Atualiza configuração a partir de dicionário"""
        try:
            # Atualizar parâmetros de trading
            trading_params = config_dict.get('trading', {})
            if 'initial_capital' in trading_params:
                self.INITIAL_CAPITAL = Decimal(str(trading_params['initial_capital']))
            
            if 'entry_score_threshold' in trading_params:
                self.ENTRY_SCORE_THRESHOLD = Decimal(str(trading_params['entry_score_threshold']))
            
            logger.info("Configuracao atualizada com sucesso")
            self.save_to_file()
            
        except Exception as e:
            logger.error(f"Erro ao atualizar configuracao: {e}")
            raise


# Instância global da configuração
config = TradingConfig()