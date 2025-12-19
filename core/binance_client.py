"""
Cliente Binance otimizado - Gerencia conexões com a API da Binance
"""
import asyncio
import logging
from typing import Dict, Any, Optional, List
from decimal import Decimal
import time

# Tentar importar binance, mas criar fallback se não estiver instalado
try:
    from binance import AsyncClient, BinanceSocketManager
    from binance.exceptions import BinanceAPIException
    BINANCE_AVAILABLE = True
except ImportError:
    BINANCE_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("⚠️ Biblioteca binance não instalada. Usando modo simulado.")

from core.config import TradingConfig

logger = logging.getLogger(__name__)

class BinanceClient:
    """Cliente para interação com API da Binance"""
    
    def __init__(self):
        self.config = TradingConfig()
        self.client = None
        self.bm = None
        self.connected = False
        self.testnet = self.config.TESTNET_MODE
        self.api_key = self.config.BINANCE_API_KEY
        self.api_secret = self.config.BINANCE_API_SECRET
        
    async def initialize(self):
        """Inicializa conexão com Binance"""
        try:
            if not BINANCE_AVAILABLE:
                logger.warning("🔧 Usando cliente simulado (binance não instalado)")
                self.connected = True
                return True
            
            if not self.api_key or not self.api_secret:
                logger.error("❌ API keys não configuradas")
                return False
            
            # Configurar cliente assíncrono
            self.client = await AsyncClient.create(
                api_key=self.api_key,
                api_secret=self.api_secret,
                testnet=self.testnet
            )
            
            # Inicializar gerenciador de WebSocket
            self.bm = BinanceSocketManager(self.client)
            
            self.connected = True
            logger.info(f"✅ Conectado à Binance {'TestNet' if self.testnet else 'Production'}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Falha na conexão com Binance: {e}")
            self.connected = False
            return False
    
    async def get_account_balances(self) -> Dict[str, Decimal]:
        """Obtém saldos da conta"""
        if not self.connected or not BINANCE_AVAILABLE:
            # Modo simulado para desenvolvimento
            return {
                'USDT': Decimal('4.00'),
                'DOGE': Decimal('0.0'),
                'BTC': Decimal('0.0')
            }
        
        try:
            account = await self.client.get_account()
            balances = {}
            
            for asset in account['balances']:
                if Decimal(asset['free']) > Decimal('0') or Decimal(asset['locked']) > Decimal('0'):
                    balances[asset['asset']] = Decimal(asset['free']) + Decimal(asset['locked'])
            
            return balances
            
        except Exception as e:
            logger.error(f"❌ Erro ao obter saldos: {e}")
            return {}
    
    async def get_ticker(self, symbol: str) -> Dict[str, Any]:
        """Obtém informações do ticker"""
        if not self.connected or not BINANCE_AVAILABLE:
            # Dados simulados
            return {
                'symbol': symbol,
                'lastPrice': '0.0815',
                'bidPrice': '0.0814',
                'askPrice': '0.0816',
                'volume': '1000000'
            }
        
        try:
            ticker = await self.client.get_symbol_ticker(symbol=symbol)
            return ticker
        except Exception as e:
            logger.error(f"❌ Erro ao obter ticker: {e}")
            return {}
    
    async def fetch_klines(self, symbol: str, interval: str, limit: int = 100) -> List[List[Any]]:
        """Obtém dados de kline/candlestick"""
        if not self.connected or not BINANCE_AVAILABLE:
            # Gerar dados simulados
            return self._generate_simulated_klines(limit)
        
        try:
            klines = await self.client.get_klines(
                symbol=symbol,
                interval=interval,
                limit=limit
            )
            return klines
        except Exception as e:
            logger.error(f"❌ Erro ao obter klines: {e}")
            return []
    
    def _generate_simulated_klines(self, limit: int = 100) -> List[List[Any]]:
        """Gera dados de kline simulados para desenvolvimento"""
        import random
        from datetime import datetime
        
        klines = []
        base_price = 0.08
        current_time = int(time.time() * 1000) - (limit * 60000)  # 1 minuto por kline
        
        for i in range(limit):
            open_price = base_price * (1 + random.uniform(-0.001, 0.001))
            close_price = open_price * (1 + random.uniform(-0.002, 0.002))
            high_price = max(open_price, close_price) * (1 + random.uniform(0, 0.001))
            low_price = min(open_price, close_price) * (1 - random.uniform(0, 0.001))
            volume = random.uniform(1000000, 5000000)
            
            kline = [
                current_time + (i * 60000),  # timestamp
                str(open_price),             # open
                str(high_price),             # high
                str(low_price),              # low
                str(close_price),            # close
                str(volume),                 # volume
                current_time + (i * 60000) + 59999,  # close time
                str(volume * close_price),   # quote asset volume
                100,                         # number of trades
                str(volume * 0.5),           # taker buy base asset volume
                str(volume * close_price * 0.5),  # taker buy quote asset volume
                '0'                          # ignore
            ]
            
            klines.append(kline)
        
        return klines
    
    async def create_order(self, symbol: str, side: str, quantity: Decimal, 
                          price: Decimal = None, order_type: str = 'MARKET') -> Dict[str, Any]:
        """Cria uma ordem na exchange"""
        if not self.connected or not BINANCE_AVAILABLE:
            # Simular ordem
            logger.info(f"🔧 [SIMULADO] Ordem {side} {quantity} {symbol} @ {price}")
            return {
                'symbol': symbol,
                'orderId': int(time.time() * 1000),
                'status': 'FILLED',
                'side': side,
                'type': order_type,
                'price': str(price) if price else '0',
                'origQty': str(quantity),
                'executedQty': str(quantity),
                'cummulativeQuoteQty': str(quantity * (price or Decimal('0.08'))),
                'time': int(time.time() * 1000)
            }
        
        try:
            # Converter Decimal para string
            qty_str = str(quantity)
            price_str = str(price) if price else None
            
            if order_type == 'MARKET':
                order = await self.client.create_order(
                    symbol=symbol,
                    side=side,
                    type='MARKET',
                    quantity=qty_str
                )
            elif order_type == 'LIMIT':
                order = await self.client.create_order(
                    symbol=symbol,
                    side=side,
                    type='LIMIT',
                    quantity=qty_str,
                    price=price_str,
                    timeInForce='GTC'
                )
            elif order_type == 'STOP_LOSS_LIMIT':
                order = await self.client.create_order(
                    symbol=symbol,
                    side=side,
                    type='STOP_LOSS_LIMIT',
                    quantity=qty_str,
                    price=price_str,
                    stopPrice=price_str,
                    timeInForce='GTC'
                )
            else:
                raise ValueError(f"Tipo de ordem não suportado: {order_type}")
            
            return order
            
        except Exception as e:
            logger.error(f"❌ Erro ao criar ordem: {e}")
            return {}
    
    async def cancel_all_orders(self, symbol: str) -> bool:
        """Cancela todas as ordens pendentes"""
        if not self.connected or not BINANCE_AVAILABLE:
            logger.info(f"🔧 [SIMULADO] Canceladas todas as ordens para {symbol}")
            return True
        
        try:
            await self.client.cancel_open_orders(symbol=symbol)
            logger.info(f"✅ Todas as ordens canceladas para {symbol}")
            return True
        except Exception as e:
            logger.error(f"❌ Erro ao cancelar ordens: {e}")
            return False
    
    async def close(self):
        """Fecha conexão com Binance"""
        if self.client and BINANCE_AVAILABLE:
            await self.client.close_connection()
            self.connected = False
            logger.info("🔌 Conexão com Binance fechada")
    
    async def emergency_close_position(self, symbol: str) -> bool:
        """Fechamento de emergência via API - último recurso"""
        try:
            logger.warning(f"🚨 TENTANDO FECHAMENTO DE EMERGÊNCIA PARA {symbol}")
            
            if not self.connected or not BINANCE_AVAILABLE:
                logger.warning("🔧 Cliente simulado - fechamento simulado")
                return True
            
            # Obter posição atual
            account = await self.client.get_account()
            position = None
            
            asset_name = symbol.replace('USDT', '')
            for balance in account['balances']:
                if balance['asset'] == asset_name:
                    position = Decimal(balance['free'])
                    break
            
            if position and position > Decimal('0'):
                # Executar ordem de venda de mercado
                order = await self.create_order(
                    symbol=symbol,
                    side='SELL',
                    quantity=position,
                    order_type='MARKET'
                )
                
                if order and order.get('status') == 'FILLED':
                    logger.info(f"✅ Fechamento de emergência executado: {position} {symbol}")
                    return True
                else:
                    logger.error(f"❌ Falha no fechamento de emergência: {order}")
                    return False
            else:
                logger.info(f"✅ Nenhuma posição em {symbol} para fechar")
                return True
                
        except Exception as e:
            logger.error(f"❌ Erro no fechamento de emergência: {e}")
            return False