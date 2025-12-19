"""
Motor de trading principal - Gerencia execução de trades e estratégias
"""
import asyncio
import logging
from decimal import Decimal
from typing import Dict, Any, Optional, List
from datetime import datetime
import json
import time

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
        
        # Parâmetros básicos - Converter para Decimal
        self.symbol = symbol or self.config.SYMBOL
        self.initial_capital = initial_capital or Decimal(str(self.config.INITIAL_CAPITAL))
        self.current_capital = Decimal(str(self.initial_capital)) # Garante que é uma cópia Decimal
        self.testnet_mode = self.config.TESTNET_MODE
        
        # Estado da posição
        self.position_opened = False
        self.entry_price = Decimal('0')
        self.position_size = Decimal('0')
        self.position_side = None  # 'BUY' ou 'SELL'
        self.stop_loss = Decimal('0')
        self.take_profit = Decimal('0')
        self.trailing_stop = Decimal('0')
        self.highest_price = Decimal('0')
        self.lowest_price = Decimal('0')
        
        # Saída parcial
        self.partial_exit_levels = []
        self.partial_exit_completed = []
        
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
        
        # Estratégia quantitativa
        try:
            from core.strategy_quant import QuantumDogeStrategy
            self.strategy = QuantumDogeStrategy(self.client)
        except ImportError:
            logger.warning("QuantumDogeStrategy não disponível")
            self.strategy = None
        
        logger.info(f"✅ Trading Engine inicializado para {self.symbol}")
        logger.info(f"💰 Capital inicial: ${self.initial_capital}")
        logger.info(f"📊 Modo: {'TESTNET' if self.testnet_mode else 'PRODUÇÃO'}")
    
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
            
            # Apenas abrir posição se não houver uma aberta
            if not self.position_opened and analysis_result['signal'] == 'BUY':
                logger.info(f"🎯 Sinal detectado: {analysis_result['signal']}")
                logger.info(f"📊 Score: {analysis_result['score']:.2f}")
                await self.execute_trade_signal(analysis_result)
            
        except Exception as e:
            logger.error(f"❌ Erro na análise: {e}")
    
    async def analyze_market(self, klines: List[Dict]) -> Dict[str, Any]:
        """Analisa condições de mercado e gera sinal"""
        try:
            # Usar estratégia quantitativa se disponível
            if self.strategy:
                # Calcular indicadores
                df = self.strategy.calculate_indicators(klines)
                
                if df is None:
                    return {'signal': 'HOLD', 'score': Decimal('0')}
                
                # Obter preço atual
                ticker = await self.client.get_ticker(self.symbol)
                current_price = Decimal(str(ticker.get('lastPrice', 0)))
                
                # Gerar sinal
                signal = await self.strategy.generate_trading_signal(df, float(current_price))
                
                return {
                    'signal': signal['action'],
                    'score': float(signal.get('confidence', 0)),
                    'metadata': signal.get('metadata', {})
                }
            else:
                # Análise básica
                import pandas as pd
                
                df = pd.DataFrame(klines)
                if len(df) < 20:
                    return {'signal': 'HOLD', 'score': Decimal('0')}
                
                # Calcular indicadores básicos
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
            metadata = signal_data.get('metadata', {})
            price = Decimal(str(metadata.get('price', 0)))
            
            if price <= Decimal('0'):
                # Obter preço atual
                ticker = await self.client.get_ticker(self.symbol)
                price = Decimal(str(ticker.get('lastPrice', 0)))
            
            # Calcular ATR para stop loss dinâmico
            atr = Decimal(str(metadata.get('atr', 0)))
            if atr <= Decimal('0'):
                # Calcular ATR básico
                klines = await self.data_fetcher.fetch_ohlcv(self.symbol, '1m', 20)
                if klines:
                    import pandas as pd
                    df = pd.DataFrame(klines)
                    high_low = df['high'] - df['low']
                    high_close = np.abs(df['high'] - df['close'].shift())
                    low_close = np.abs(df['low'] - df['close'].shift())
                    ranges = pd.concat([high_low, high_close, low_close], axis=1)
                    true_range = np.max(ranges, axis=1)
                    atr = Decimal(str(true_range.mean()))
            
            # Calcular stop loss dinâmico
            stop_loss = Decimal(str(metadata.get('stop_loss', 0)))
            if stop_loss <= Decimal('0'):
                stop_loss = self.risk_manager.calculate_dynamic_stop_loss(
                    entry_price=price,
                    atr=atr,
                    side=side,
                    volatility_adjusted=True
                )
            
            # Calcular tamanho da posição com ajuste por VaR
            position_info = self.risk_manager.calculate_position_size(
                capital=self.current_capital,
                entry_price=price,
                stop_loss=stop_loss,
                risk_per_trade=self.config.RISK_PER_TRADE_PERCENT / Decimal('100'),
                var_adjusted=True
            )
            
            if not position_info['valid']:
                logger.warning(f"⚠️ Posição inválida: {position_info['message']}")
                return
            
            quantity = position_info['quantity']
            
            # Verificar quantidade mínima
            min_qty_valid, min_qty_reason = self.validate_min_quantity(quantity, price)
            if not min_qty_valid:
                logger.warning(f"⚠️ Trade cancelado: {min_qty_reason}")
                return
            
            # Executar ordem
            logger.info(f"🎯 Executando {side} - Qty: {quantity}, Price: ${price}")
            
            order_result = await self.client.create_order(
                symbol=self.symbol,
                side=side,
                quantity=quantity,
                price=price,
                order_type='MARKET' # Usar MARKET para garantir execução
            )
            
            if order_result and order_result.get('status') == 'FILLED':
                # Atualizar estado
                self.position_opened = True
                self.position_side = side
                self.entry_price = price
                self.position_size = Decimal(str(order_result.get('executedQty', quantity)))
                self.highest_price = price
                self.lowest_price = price
                
                # Configurar stop loss e take profit
                self.stop_loss = stop_loss
                self.take_profit = Decimal(str(metadata.get('take_profit', 
                    price * Decimal('1.015'))))
                
                # Configurar trailing stop
                self.trailing_stop = self.risk_manager.calculate_trailing_stop(
                    entry_price=price,
                    current_price=price,
                    highest_price=price,
                    atr=atr,
                    side=side
                )
                
                # Configurar níveis de saída parcial
                self.partial_exit_levels = self.risk_manager.calculate_partial_exit_levels(
                    entry_price=price,
                    atr=atr,
                    num_levels=3
                )
                self.partial_exit_completed = []
                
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
                    'entry_price': float(price),
                    'stop_loss': float(self.stop_loss),
                    'take_profit': float(self.take_profit),
                    'trailing_stop': float(self.trailing_stop),
                    'partial_exit_levels': [float(level) for level in self.partial_exit_levels],
                    'capital_before': float(self.current_capital),
                    'atr': float(atr),
                    'metadata': metadata
                }
                self.trade_history.append(trade_record)
                
                logger.info(f"✅ Trade executado: {side} {quantity} {self.symbol} @ ${price}")
                logger.info(f"🛑 Stop Loss: ${self.stop_loss:.6f}")
                logger.info(f"✅ Take Profit: ${self.take_profit:.6f}")
                logger.info(f"📈 Trailing Stop: ${self.trailing_stop:.6f}")
                
                # Enviar atualização para interface
                await self.update_queue.put({
                    'type': 'trade_executed',
                    'data': trade_record
                })
                
            else:
                logger.error(f"❌ Falha na execução da ordem: {order_result}")
                
        except Exception as e:
            logger.error(f"❌ Erro na execução do trade: {e}")
    
    def validate_min_quantity(self, quantity: Decimal, price: Decimal) -> (bool, str):
        """Valida se a quantidade atende aos mínimos da exchange."""
        symbol_info = self.config.get_symbol_info()
        min_qty = Decimal(str(symbol_info['min_qty']))
        min_notional = Decimal(str(symbol_info['min_notional']))

        # 1. Validar quantidade mínima
        if quantity < min_qty:
            return False, f"Quantidade ({quantity}) abaixo do mínimo permitido ({min_qty})"

        # 2. Validar valor nocional mínimo (preço * quantidade)
        notional_value = quantity * price
        if notional_value < min_notional:
            return False, f"Valor nocional (${notional_value:.2f}) abaixo do mínimo permitido (${min_notional:.2f})"

        # 3. Arredondar para step size
        step_size = Decimal(str(symbol_info['step_size']))
        if step_size > Decimal('0'):
            # Usar divisão Decimal com Decimal
            quantity = (quantity // step_size) * step_size
        return True, ""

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
            
            logger.info(f"🛡️ Ordem de stop loss configurada: ${self.stop_loss}")
            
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
            
            # Atualizar preço mais alto/mais baixo
            self.highest_price = max(self.highest_price, current_price)
            self.lowest_price = min(self.lowest_price, current_price)
            
            # Calcular P&L atual
            if self.position_side == 'BUY':
                pnl = (current_price - self.entry_price) * self.position_size
                pnl_percent = ((current_price - self.entry_price) / self.entry_price) * Decimal('100')
            else:
                pnl = (self.entry_price - current_price) * self.position_size
                pnl_percent = ((self.entry_price - current_price) / self.entry_price) * Decimal('100')
            
            # Verificar take profit
            if ((self.position_side == 'BUY' and current_price >= self.take_profit) or
                (self.position_side == 'SELL' and current_price <= self.take_profit)):
                
                logger.info(f"🎯 Take profit atingido! Fechando posição...")
                await self.close_position("TAKE_PROFIT", current_price)
                return
            
            # Verificar stop loss
            if ((self.position_side == 'BUY' and current_price <= self.stop_loss) or
                (self.position_side == 'SELL' and current_price >= self.stop_loss)):
                
                logger.info(f"🛑 Stop loss atingido! Fechando posição...")
                await self.close_position("STOP_LOSS", current_price)
                return
            
            # Verificar trailing stop
            if self.trailing_stop > Decimal('0'):
                if ((self.position_side == 'BUY' and current_price <= self.trailing_stop) or
                    (self.position_side == 'SELL' and current_price >= self.trailing_stop)):
                    
                    logger.info(f"📉 Trailing stop atingido! Fechando posição...")
                    await self.close_position("TRAILING_STOP", current_price)
                    return
            
            # Verificar saída parcial
            await self.check_partial_exit(current_price)
            
            # Atualizar trailing stop
            self.update_trailing_stop(current_price)
            
            # Enviar atualização de P&L
            await self.update_queue.put({
                'type': 'position_update',
                'data': {
                    'current_price': float(current_price),
                    'pnl': float(pnl),
                    'pnl_percent': float(pnl_percent),
                    'position_size': float(self.position_size),
                    'highest_price': float(self.highest_price),
                    'trailing_stop': float(self.trailing_stop)
                }
            })
            
        except Exception as e:
            logger.error(f"❌ Erro no monitoramento: {e}")
    
    async def check_partial_exit(self, current_price: Decimal):
        """Verifica se deve executar saída parcial"""
        if not self.partial_exit_levels or not self.position_opened:
            return
        
        for i, level in enumerate(self.partial_exit_levels):
            if i in self.partial_exit_completed:
                continue
            
            # Verificar se preço atingiu o nível
            if ((self.position_side == 'BUY' and current_price >= level) or
                (self.position_side == 'SELL' and current_price <= level)):
                
                # Calcular quantidade para saída parcial (33% em cada nível)
                partial_qty = self.position_size / Decimal('3')
                
                if partial_qty > Decimal('0'):
                    success = await self.close_partial_position(partial_qty, f"PARTIAL_TP_{i+1}")
                    
                    if success:
                        self.partial_exit_completed.append(i)
                        logger.info(f"✅ Saída parcial {i+1} executada @ ${current_price}")
    
    async def close_partial_position(self, quantity: Decimal, reason: str):
        """Fecha parte da posição"""
        try:
            close_side = 'SELL' if self.position_side == 'BUY' else 'BUY'
            
            order_result = await self.client.create_order(
                symbol=self.symbol,
                side=close_side,
                quantity=quantity,
                price=None  # Ordem de mercado
            )
            
            if order_result and order_result.get('status') == 'FILLED':
                # Atualizar tamanho da posição
                self.position_size -= quantity
                
                # Calcular P&L parcial
                exit_price = Decimal(str(order_result.get('price', self.entry_price)))
                if self.position_side == 'BUY':
                    pnl = (exit_price - self.entry_price) * quantity
                else:
                    pnl = (self.entry_price - exit_price) * quantity
                
                # Atualizar capital
                self.current_capital += pnl
                self.total_pnl += pnl
                self.daily_pnl += pnl
                
                # Atualizar estatísticas
                if pnl > Decimal('0'):
                    self.winning_trades += 1 # Parcial conta como trade? Decisão de design.
                else:
                    self.losing_trades += 1 # Parcial conta como trade?
                
                logger.info(f"✅ Saída parcial: {quantity} {self.symbol} - Razão: {reason}")
                logger.info(f"💰 P&L parcial: ${pnl:.6f}")
                
                # Se toda a posição foi fechada
                if self.position_size <= Decimal('0'):
                    self.position_opened = False
                    self.reset_position_state()
                
                # Atualizar risco
                self.risk_manager.update_trade_result({
                    'profit': pnl,
                    'balance_after': self.current_capital
                })
                
                # Enviar atualização
                await self.update_queue.put({
                    'type': 'partial_exit',
                    'data': {
                        'quantity': float(quantity),
                        'reason': reason,
                        'pnl': float(pnl),
                        'remaining_position': float(self.position_size)
                    }
                })
                
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f"❌ Erro na saída parcial: {e}")
            return False
    
    def update_trailing_stop(self, current_price: Decimal):
        """Atualiza trailing stop dinamicamente"""
        if not self.position_opened:
            return
        
        try:
            # Obter ATR atual
            # Em produção, obter ATR em tempo real
            atr = (self.highest_price - self.lowest_price) * Decimal('0.1')  # Estimativa
            
            # Calcular novo trailing stop
            new_trailing_stop = self.risk_manager.calculate_trailing_stop(
                entry_price=self.entry_price,
                current_price=current_price,
                highest_price=self.highest_price,
                atr=atr,
                side=self.position_side
            )
            
            # Apenas atualizar se for mais favorável
            if self.position_side == 'BUY':
                if new_trailing_stop > self.trailing_stop:
                    self.trailing_stop = new_trailing_stop
                    logger.debug(f"📈 Trailing stop ajustado: ${self.trailing_stop:.6f}")
            else:
                if new_trailing_stop < self.trailing_stop:
                    self.trailing_stop = new_trailing_stop
                    logger.debug(f"📉 Trailing stop ajustado: ${self.trailing_stop:.6f}")
                    
        except Exception as e:
            logger.error(f"❌ Erro ao atualizar trailing stop: {e}")
    
    async def close_position(self, reason: str = "MANUAL", exit_price: Decimal = None):
        """Fecha posição atual"""
        if not self.position_opened:
            logger.warning("⚠️ Nenhuma posição aberta para fechar")
            return False
        
        try:
            # Obter preço atual se não especificado
            if exit_price is None:
                ticker = await self.client.get_ticker(self.symbol)
                exit_price = Decimal(str(ticker.get('lastPrice', 0)))
            
            # Determinar lado oposto
            close_side = 'SELL' if self.position_side == 'BUY' else 'BUY'
            
            # Executar ordem de fechamento
            order_result = await self.client.create_order(
                symbol=self.symbol,
                side=close_side,
                quantity=self.position_size,
                order_type='MARKET'
            )
            
            if order_result and order_result.get('status') == 'FILLED':
                # Usar o preço real de execução da ordem
                if 'cummulativeQuoteQty' in order_result and 'executedQty' in order_result:
                    cummulative_quote_qty = Decimal(order_result['cummulativeQuoteQty'])
                    executed_qty = Decimal(order_result['executedQty'])
                    if executed_qty > 0:
                        exit_price = cummulative_quote_qty / executed_qty

                # Calcular resultado
                if self.position_side == 'BUY':
                    pnl = (exit_price - self.entry_price) * self.position_size
                else:
                    pnl = (self.entry_price - exit_price) * self.position_size
                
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
                self.reset_position_state()
                
                # Atualizar estratégia
                if self.strategy:
                    self.strategy.update_trade_result(
                        successful=pnl > Decimal('0'),
                        pnl=float(pnl)
                    )
                
                # Atualizar gerenciador de risco
                self.risk_manager.update_trade_result({
                    'profit': pnl,
                    'balance_after': self.current_capital,
                    'return_percent': float(pnl / self.entry_price * Decimal('100') if self.entry_price > Decimal('0') else Decimal('0'))
                })
                
                # Registrar fechamento
                close_record = {
                    'timestamp': datetime.now().isoformat(),
                    'reason': reason,
                    'exit_price': float(exit_price),
                    'pnl': float(pnl),
                    'capital_after': float(self.current_capital),
                    'consecutive_losses': self.consecutive_losses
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
    
    def reset_position_state(self):
        """Reseta todos os atributos relacionados a uma posição."""
        self.position_opened = False
        self.position_side = None
        self.entry_price = Decimal('0')
        self.position_size = Decimal('0')
        self.stop_loss = Decimal('0')
        self.take_profit = Decimal('0')
        self.trailing_stop = Decimal('0')
        self.highest_price = Decimal('0')
        self.lowest_price = Decimal('0')
        self.partial_exit_levels = []
        self.partial_exit_completed = []
        logger.info("🔄 Estado da posição resetado.")

    async def emergency_sell_all(self):
        """Fecha todas as posições imediatamente - versão do TradingEngine"""
        try:
            logger.warning("🚨 EXECUTANDO VENDA DE EMERGÊNCIA NO TRADING ENGINE...")
            
            if not self.position_opened:
                logger.info("✅ Nenhuma posição aberta para venda de emergência")
                return True
            
            # Cancelar todas as ordens pendentes primeiro
            try:
                await self.client.cancel_all_orders(self.symbol)
                logger.info("🚫 Ordens pendentes canceladas")
            except Exception as e:
                logger.error(f"⚠️ Erro ao cancelar ordens: {e}")
            
            # Fechar posição atual
            success = await self.close_position("EMERGENCY_SELL")
            
            if success:
                logger.info("✅ Venda de emergência concluída com sucesso!")
                
                # Ativar cooldown após emergência
                self.emergency_stop = True
                
                # Enviar notificação para interface
                await self.update_queue.put({
                    'type': 'emergency_sell',
                    'data': {
                        'timestamp': datetime.now().isoformat(),
                        'reason': 'USER_TRIGGERED',
                        'success': True
                    }
                })
                
                return True
            else:
                logger.error("❌ Falha na venda de emergência")
                return False
                
        except Exception as e:
            logger.error(f"❌ Erro crítico na venda de emergência: {e}")
            
            # Tentar fechamento via API direta como último recurso
            try:
                if self.client and hasattr(self.client, 'emergency_close_position'):
                    result = await self.client.emergency_close_position(self.symbol)
                    if result:
                        logger.warning("⚠️ Posição fechada via API direta (último recurso)")
                        return True
            except Exception as api_error:
                logger.error(f"❌ Falha até no último recurso: {api_error}")
            
            return False
    
    def get_portfolio_info(self) -> Dict[str, Any]:
        """Retorna informações do portfólio"""
        win_rate = 0
        if self.total_trades > 0:
            win_rate = (self.winning_trades / self.total_trades) * 100
        
        # Calcular métricas de risco
        risk_metrics = self.risk_manager.get_risk_metrics()
        
        # Calcular métricas da estratégia
        strategy_metrics = {}
        if self.strategy:
            strategy_metrics = self.strategy.get_strategy_metrics()
        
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
            'production_mode': not self.testnet_mode,
            'risk_metrics': risk_metrics,
            'strategy_metrics': strategy_metrics,
            'consecutive_losses': self.consecutive_losses,
            'daily_trades': self.daily_trades,
            'daily_pnl': float(self.daily_pnl)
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
        """Loop principal do trading engine - VERSÃO CORRIGIDA"""
        try:
            logger.info("🔄 Loop principal iniciado")
            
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
                    
                    # Aguardar próximo ciclo com timeout controlado
                    await asyncio.wait_for(asyncio.sleep(5), timeout=10)
                    
                except asyncio.TimeoutError:
                    logger.warning("⚠️ Timeout no loop principal, continuando...")
                    continue
                except asyncio.CancelledError:
                    logger.info("🔌 Loop principal cancelado normalmente")
                    break
                except Exception as e:
                    logger.error(f"❌ Erro no loop principal: {e}")
                    await asyncio.sleep(10)
                
        except Exception as e:
            logger.error(f"❌ Erro fatal no loop principal: {e}")
        finally:
            logger.info("🛑 Loop principal finalizado")
    
    async def process_queue_messages(self):
        """Processa mensagens da fila de atualização"""
        try:
            while not self.update_queue.empty():
                msg = await self.update_queue.get()
                # Aqui você pode processar mensagens se necessário
                pass
        except Exception as e:
            logger.error(f"❌ Erro ao processar fila: {e}")
    
    async def stop(self):
        """Para o motor de trading de forma segura"""
        try:
            self.running = False
            self.auto_trading = False
            
            logger.info("🛑 Parando Trading Engine...")
            
            # Limpar tasks pendentes
            await self.cleanup_tasks()
            
            # Fechar cliente
            if hasattr(self.client, 'close'):
                await self.client.close()
            
            logger.info("✅ Trading Engine parado com sucesso")
            
        except Exception as e:
            logger.error(f"❌ Erro ao parar Trading Engine: {e}")
    
    def cleanup(self):
        """Limpeza antes de encerrar"""
        self.stop()
        logger.info("🧹 Trading Engine limpo")

    async def cleanup_tasks(self):
        """Limpeza segura de todas as tasks asyncio"""
        try:
            # Cancelar todas as tasks pendentes
            tasks = [t for t in asyncio.all_tasks() 
                    if t is not asyncio.current_task()]
            
            if tasks:
                logger.info(f"🔌 Cancelando {len(tasks)} tasks pendentes...")
                for task in tasks:
                    task.cancel()
                
                # Aguardar tasks serem canceladas
                await asyncio.gather(*tasks, return_exceptions=True)
                
            logger.info("✅ Todas as tasks limpas")
            
        except Exception as e:
            logger.error(f"❌ Erro na limpeza de tasks: {e}")