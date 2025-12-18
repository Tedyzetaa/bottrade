"""
Motor de trading principal - Gerencia execução de trades e estratégias
"""
import asyncio
import logging
from decimal import Decimal
from typing import Dict, Any, Optional, List
from datetime import datetime
import json

from core.config import TradingConfig
from core.binance_client import BinanceClient
from core.risk_manager import RiskManager
from data.data_fetcher import DataFetcher
from data.technical_analysis import TechnicalAnalyzer
from data.market_analyzer import MarketAnalyzer

logger = logging.getLogger(__name__)

class TradingEngine:
    """Motor principal de execução de trades"""
    
    def __init__(self, symbol: str = None, initial_capital: Decimal = None):
        """Inicializa o motor de trading"""
        # Carregar configuração
        self.config = TradingConfig()
        
        # Parâmetros básicos
        self.symbol = symbol or self.config.SYMBOL
        self.initial_capital = initial_capital or self.config.INITIAL_CAPITAL
        self.current_capital = self.initial_capital
        self.testnet_mode = self.config.TESTNET_MODE
        
        # Estado da posição
        self.position_opened = False
        self.entry_price = Decimal('0')
        self.position_size = Decimal('0')
        self.position_side = None  # 'BUY' ou 'SELL'
        self.stop_loss = Decimal('0')
        self.take_profit = Decimal('0')
        
        # Estatísticas
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.total_pnl = Decimal('0')
        self.total_fees = Decimal('0')
        self.consecutive_losses = 0
        self.daily_trades = 0
        self.daily_pnl = Decimal('0')
        self.last_trade_time = None
        
        # Componentes
        self.client = BinanceClient()
        self.risk_manager = RiskManager(self.config)
        self.data_fetcher = DataFetcher(self.client)
        self.technical_analyzer = TechnicalAnalyzer()
        self.market_analyzer = MarketAnalyzer(self.data_fetcher)
        
        # Controle
        self.auto_trading = False
        self.running = False
        self.emergency_stop = False
        
        # Fila para comunicação
        self.update_queue = asyncio.Queue()
        
        # Histórico
        self.trade_history = []
        self.performance_metrics = {}
        
        logger.info(f"✅ Trading Engine inicializado para {self.symbol}")
        logger.info(f"💰 Capital inicial: ${self.initial_capital}")
    
    async def initialize(self):
        """Inicializa componentes e conecta à exchange"""
        try:
            # Conectar à Binance
            await self.client.initialize()
            
            # Obter saldo inicial
            balances = await self.client.get_account_balances()
            self.current_capital = Decimal(str(balances.get('USDT', 0)))
            
            logger.info(f"💰 Saldo inicial USDT: ${self.current_capital}")
            logger.info(f"🎯 Testnet: {self.testnet_mode}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Falha na inicialização: {e}")
            return False
    
    async def analyze_and_trade(self):
        """Executa análise e trade se condições forem atendidas"""
        if not self.auto_trading or self.emergency_stop:
            return
        
        # Verificar limites de risco
        risk_ok, reason = self.risk_manager.check_trading_limits(
            total_trades=self.total_trades,
            daily_trades=self.daily_trades,
            consecutive_losses=self.consecutive_losses,
            daily_pnl=self.daily_pnl,
            current_capital=self.current_capital
        )
        
        if not risk_ok:
            logger.warning(f"⚠️ Trade bloqueado por risco: {reason}")
            return
        
        try:
            # Obter dados de mercado
            klines = await self.data_fetcher.fetch_ohlcv(
                symbol=self.symbol,
                interval=self.config.FAST_TIMEFRAME,
                limit=100
            )
            
            if not klines:
                return
            
            # Análise técnica
            analysis_result = await self.analyze_market(klines)
            
            if analysis_result['signal'] != 'HOLD':
                logger.info(f"🎯 Sinal detectado: {analysis_result['signal']}")
                logger.info(f"📊 Score: {analysis_result['score']:.2f}")
                
                # Verificar se score atinge threshold
                if analysis_result['score'] >= self.config.ENTRY_SCORE_THRESHOLD:
                    await self.execute_trade_signal(analysis_result)
            
        except Exception as e:
            logger.error(f"❌ Erro na análise: {e}")
    
    async def analyze_market(self, klines: List[Dict]) -> Dict[str, Any]:
        """Analisa condições de mercado e gera sinal"""
        try:
            # Converter klines para DataFrame
            import pandas as pd
            
            df = pd.DataFrame(klines)
            if len(df) < 20:
                return {'signal': 'HOLD', 'score': Decimal('0')}
            
            # Calcular indicadores
            indicators = self.technical_analyzer.calculate_all_indicators(df)
            
            # Analisar mercado
            analysis = self.market_analyzer.analyze_conditions(
                df, 
                indicators, 
                self.symbol
            )
            
            return analysis
            
        except Exception as e:
            logger.error(f"❌ Erro na análise de mercado: {e}")
            return {'signal': 'HOLD', 'score': Decimal('0')}
    
    async def execute_trade_signal(self, signal_data: Dict[str, Any]):
        """Executa trade baseado em sinal"""
        try:
            side = signal_data['signal']  # 'BUY' ou 'SELL'
            price = Decimal(str(signal_data['price']))
            
            # Calcular tamanho da posição
            position_info = self.risk_manager.calculate_position_size(
                capital=self.current_capital,
                entry_price=price,
                stop_loss=Decimal(str(signal_data.get('stop_loss', price * Decimal('0.99')))),
                risk_per_trade=self.config.RISK_PER_TRADE_PERCENT / Decimal('100')
            )
            
            if not position_info['valid']:
                logger.warning(f"⚠️ Posição inválida: {position_info['message']}")
                return
            
            quantity = position_info['quantity']
            
            # Verificar quantidade mínima
            symbol_info = self.config.get_symbol_info()
            min_qty = symbol_info['min_qty']
            
            if quantity < min_qty:
                logger.warning(f"⚠️ Quantidade abaixo do mínimo: {quantity} < {min_qty}")
                return
            
            # Executar ordem
            logger.info(f"🎯 Executando {side} - Qty: {quantity}, Price: ${price}")
            
            order_result = await self.client.create_order(
                symbol=self.symbol,
                side=side,
                quantity=quantity,
                price=price
            )
            
            if order_result and order_result.get('status') == 'FILLED':
                # Atualizar estado
                self.position_opened = True
                self.position_side = side
                self.entry_price = price
                self.position_size = quantity
                
                # Configurar stop loss e take profit
                self.stop_loss = Decimal(str(signal_data.get('stop_loss', price * Decimal('0.985'))))
                self.take_profit = Decimal(str(signal_data.get('take_profit', price * Decimal('1.015'))))
                
                # Configurar ordens de proteção
                await self.set_protection_orders()
                
                # Atualizar estatísticas
                self.total_trades += 1
                self.daily_trades += 1
                self.last_trade_time = datetime.now()
                
                # Registrar trade
                trade_record = {
                    'timestamp': datetime.now().isoformat(),
                    'side': side,
                    'quantity': float(quantity),
                    'price': float(price),
                    'stop_loss': float(self.stop_loss),
                    'take_profit': float(self.take_profit),
                    'capital_before': float(self.current_capital)
                }
                self.trade_history.append(trade_record)
                
                logger.info(f"✅ Trade executado: {side} {quantity} {self.symbol} @ ${price}")
                
                # Enviar atualização para interface
                await self.update_queue.put({
                    'type': 'trade_executed',
                    'data': trade_record
                })
                
            else:
                logger.error(f"❌ Falha na execução da ordem: {order_result}")
                
        except Exception as e:
            logger.error(f"❌ Erro na execução do trade: {e}")
    
    async def set_protection_orders(self):
        """Configura ordens de stop loss e take profit"""
        if not self.position_opened:
            return
        
        try:
            # Ordem de stop loss
            stop_side = 'SELL' if self.position_side == 'BUY' else 'BUY'
            
            await self.client.create_order(
                symbol=self.symbol,
                side=stop_side,
                quantity=self.position_size,
                price=self.stop_loss,
                order_type='STOP_LOSS_LIMIT'
            )
            
            # Ordem de take profit
            await self.client.create_order(
                symbol=self.symbol,
                side=stop_side,
                quantity=self.position_size,
                price=self.take_profit
            )
            
            logger.info(f"🛡️ Ordens de proteção configuradas: SL=${self.stop_loss}, TP=${self.take_profit}")
            
        except Exception as e:
            logger.error(f"❌ Erro ao configurar ordens de proteção: {e}")
    
    async def monitor_position(self):
        """Monitora posição aberta"""
        if not self.position_opened:
            return
        
        try:
            # Obter preço atual
            ticker = await self.client.get_ticker(self.symbol)
            current_price = Decimal(str(ticker.get('lastPrice', 0)))
            
            # Calcular P&L atual
            if self.position_side == 'BUY':
                pnl_percent = ((current_price - self.entry_price) / self.entry_price) * Decimal('100')
            else:
                pnl_percent = ((self.entry_price - current_price) / self.entry_price) * Decimal('100')
            
            # Verificar se precisa ajustar stop loss (trailing)
            if abs(pnl_percent) > Decimal('1'):  # Se já tem 1% de lucro
                self.adjust_trailing_stop(current_price)
            
            # Enviar atualização de P&L
            await self.update_queue.put({
                'type': 'position_update',
                'data': {
                    'current_price': float(current_price),
                    'pnl_percent': float(pnl_percent),
                    'position_size': float(self.position_size)
                }
            })
            
        except Exception as e:
            logger.error(f"❌ Erro no monitoramento: {e}")
    
    def adjust_trailing_stop(self, current_price: Decimal):
        """Ajusta stop loss trailing"""
        if self.position_side == 'BUY':
            # Para compra: stop loss sobe com o preço
            new_stop = current_price * (Decimal('1') - (self.config.STOP_LOSS_ATR_MULTIPLIER / Decimal('100')))
            if new_stop > self.stop_loss:
                self.stop_loss = new_stop
                logger.info(f"📈 Stop loss ajustado para: ${self.stop_loss}")
        else:
            # Para venda: stop loss desce com o preço
            new_stop = current_price * (Decimal('1') + (self.config.STOP_LOSS_ATR_MULTIPLIER / Decimal('100')))
            if new_stop < self.stop_loss:
                self.stop_loss = new_stop
                logger.info(f"📉 Stop loss ajustado para: ${self.stop_loss}")
    
    async def close_position(self, reason: str = "MANUAL"):
        """Fecha posição atual"""
        if not self.position_opened:
            logger.warning("⚠️ Nenhuma posição aberta para fechar")
            return False
        
        try:
            # Obter preço atual
            ticker = await self.client.get_ticker(self.symbol)
            current_price = Decimal(str(ticker.get('lastPrice', 0)))
            
            # Determinar lado oposto
            close_side = 'SELL' if self.position_side == 'BUY' else 'BUY'
            
            # Executar ordem de fechamento
            order_result = await self.client.create_order(
                symbol=self.symbol,
                side=close_side,
                quantity=self.position_size,
                price=current_price
            )
            
            if order_result and order_result.get('status') == 'FILLED':
                # Calcular resultado
                if self.position_side == 'BUY':
                    pnl = (current_price - self.entry_price) * self.position_size
                else:
                    pnl = (self.entry_price - current_price) * self.position_size
                
                # Atualizar estatísticas
                self.current_capital += pnl
                self.total_pnl += pnl
                self.daily_pnl += pnl
                
                if pnl > Decimal('0'):
                    self.winning_trades += 1
                    self.consecutive_losses = 0
                else:
                    self.losing_trades += 1
                    self.consecutive_losses += 1
                
                # Resetar posição
                self.position_opened = False
                self.position_side = None
                self.entry_price = Decimal('0')
                self.position_size = Decimal('0')
                
                # Registrar fechamento
                close_record = {
                    'timestamp': datetime.now().isoformat(),
                    'reason': reason,
                    'exit_price': float(current_price),
                    'pnl': float(pnl),
                    'capital_after': float(self.current_capital)
                }
                
                logger.info(f"✅ Posição fechada: {reason}")
                logger.info(f"💰 P&L: ${pnl:.6f}")
                logger.info(f"💵 Capital atual: ${self.current_capital:.6f}")
                
                # Enviar atualização
                await self.update_queue.put({
                    'type': 'position_closed',
                    'data': close_record
                })
                
                return True
            else:
                logger.error(f"❌ Falha ao fechar posição: {order_result}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Erro ao fechar posição: {e}")
            return False
    
    async def emergency_sell_all(self):
        """Venda de emergência - fecha tudo imediatamente"""
        logger.warning("🚨 INICIANDO VENDA DE EMERGÊNCIA!")
        
        if not self.position_opened:
            logger.info("✅ Nenhuma posição para vender")
            return True
        
        try:
            # Cancelar todas as ordens pendentes
            await self.client.cancel_all_orders(self.symbol)
            
            # Fechar posição
            success = await self.close_position("EMERGENCY")
            
            if success:
                logger.warning("✅ Venda de emergência concluída!")
            else:
                logger.error("❌ Falha na venda de emergência!")
            
            # Ativar stop de emergência
            self.emergency_stop = True
            self.auto_trading = False
            
            return success
            
        except Exception as e:
            logger.error(f"❌ Erro crítico na venda de emergência: {e}")
            return False
    
    def get_portfolio_info(self) -> Dict[str, Any]:
        """Retorna informações do portfólio"""
        win_rate = 0
        if self.total_trades > 0:
            win_rate = (self.winning_trades / self.total_trades) * 100
        
        return {
            'usdt_balance': float(self.current_capital),
            'doge_balance': 0.0,  # Será atualizado pelo cliente
            'position_opened': self.position_opened,
            'position_size': float(self.position_size),
            'entry_price': float(self.entry_price),
            'current_symbol': self.symbol,
            'current_pnl_percent': 0.0,  # Será calculado
            'win_rate': win_rate,
            'total_trades': self.total_trades,
            'total_fees': float(self.total_fees),
            'total_net_pnl': float(self.total_pnl),
            'production_mode': not self.testnet_mode
        }
    
    def set_auto_trading(self, enabled: bool):
        """Ativa/desativa trading automático"""
        self.auto_trading = enabled
        status = "ATIVADO" if enabled else "DESATIVADO"
        logger.info(f"🔧 Trading automático {status}")
    
    async def start(self):
        """Inicia o motor de trading"""
        self.running = True
        
        # Inicializar componentes
        if not await self.initialize():
            return False
        
        logger.info("Trading Engine iniciado")
        
        # Iniciar loop principal em background
        asyncio.create_task(self.main_loop())
        
        return True
    
    async def main_loop(self):
        """Loop principal do trading engine"""
        while self.running:
            try:
                # Executar análise se trading automático ativo
                if self.auto_trading and not self.emergency_stop:
                    await self.analyze_and_trade()
                
                # Monitorar posição aberta
                if self.position_opened:
                    await self.monitor_position()
                
                # Processar mensagens da fila
                await self.process_queue_messages()
                
                # Aguardar próximo ciclo
                await asyncio.sleep(5)  # 5 segundos
                
            except Exception as e:
                logger.error(f"❌ Erro no loop principal: {e}")
                await asyncio.sleep(10)
    
    async def process_queue_messages(self):
        """Processa mensagens da fila de atualização"""
        try:
            while not self.update_queue.empty():
                msg = await self.update_queue.get()
                # Aqui você pode processar mensagens se necessário
                pass
        except Exception as e:
            logger.error(f"❌ Erro ao processar fila: {e}")
    
    def stop(self):
        """Para o motor de trading"""
        self.running = False
        self.auto_trading = False
        logger.info("🛑 Trading Engine parado")
    
    def cleanup(self):
        """Limpeza antes de encerrar"""
        self.stop()
        logger.info("🧹 Trading Engine limpo")