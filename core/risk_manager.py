"""
Gerenciamento de Risco Avançado - Implementa estratégias quantitativas de gestão de risco
"""
import logging
from decimal import Decimal, ROUND_DOWN
from typing import Dict, Any, List, Tuple, Optional
import numpy as np
from datetime import datetime, timedelta

from core.config import TradingConfig

logger = logging.getLogger(__name__)

class RiskManager:
    """Gerencia riscos do sistema de trading"""
    
    def __init__(self, config: TradingConfig = None):
        """Inicializa o gerenciador de risco"""
        self.config = config or TradingConfig()
        
        # Estatísticas de risco
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.consecutive_losses = 0
        self.max_consecutive_losses = 0
        self.max_drawdown = Decimal('0')
        self.current_drawdown = Decimal('0')
        
        # Histórico
        self.trade_history = []
        self.drawdown_history = []
        
        # Value at Risk
        self.var_history = []
        self.current_var = Decimal('0')
        
        logger.info("Risk Manager inicializado")
    
    def calculate_position_size(
        self,
        capital: Decimal,
        entry_price: Decimal,
        stop_loss: Decimal,
        risk_per_trade: Decimal = None,
        var_adjusted: bool = True
    ) -> Dict[str, Any]:
        """
        Calcula tamanho da posição usando Kelly Criterion modificada.
        
        Args:
            capital: Capital disponível
            entry_price: Preço de entrada
            stop_loss: Preço de stop loss
            risk_per_trade: Percentual de risco por trade
            var_adjusted: Se True, ajusta pelo Value at Risk
            
        Returns:
            Dict com informações da posição
        """
        try:
            # Usar risco padrão se não especificado
            if risk_per_trade is None:
                risk_per_trade = Decimal(str(self.config.RISK_PER_TRADE_PERCENT)) / Decimal('100')
            
            # Calcular risco por unidade
            if entry_price <= Decimal('0') or stop_loss <= Decimal('0'):
                return {
                    'valid': False,
                    'message': 'Preço de entrada ou stop loss inválido',
                    'quantity': Decimal('0')
                }
            
            # Para compra: stop_loss < entry_price
            # Para venda: stop_loss > entry_price
            risk_per_unit = abs(entry_price - stop_loss)
            
            if risk_per_unit <= Decimal('0'):
                return {
                    'valid': False,
                    'message': 'Risco por unidade zero ou negativo',
                    'quantity': Decimal('0')
                }
            
            # Calcular quantidade baseada no risco
            risk_amount = capital * risk_per_trade
            base_quantity = risk_amount / risk_per_unit
            
            # Aplicar Kelly Criterion modificada
            if self.total_trades > 0:
                win_rate = Decimal(str(self.winning_trades)) / Decimal(str(self.total_trades))
                # Kelly fraction = 0.5 (conservador)
                kelly_fraction = Decimal('0.5')
                
                # Calcular Kelly ótimo
                if win_rate > Decimal('0'):
                    # Estimativa simples de risk/reward
                    avg_risk_reward = Decimal('1.5')  # Conservador
                    kelly_optimal = win_rate - ((Decimal('1') - win_rate) / avg_risk_reward)
                    
                    # Aplicar fração conservadora
                    kelly_position = max(Decimal('0'), kelly_optimal * kelly_fraction)
                    base_quantity = base_quantity * kelly_position
            
            # Ajustar pelo Value at Risk se habilitado
            if var_adjusted and self.trade_history:
                var_adjustment = self.get_var_adjustment_factor(capital)
                base_quantity = base_quantity * var_adjustment
                logger.info(f"💰 Ajuste por VaR: {var_adjustment:.2f}")
            
            # Limitar a porcentagem máxima do capital
            max_position_value = capital * (self.config.MAX_POSITION_SIZE_PERCENT / Decimal('100'))
            max_quantity = max_position_value / entry_price
            
            # Aplicar limites
            quantity = min(base_quantity, max_quantity)
            
            # Verificar quantidade mínima
            symbol_info = self.config.get_symbol_info()
            min_quantity = symbol_info['min_qty']
            
            if quantity < min_quantity:
                quantity = min_quantity
            
            # Arredondar para step size
            step_size = symbol_info['step_size']
            if step_size > Decimal('0'):
                quantity = (quantity // step_size) * step_size
            
            # Verificar se tem capital suficiente
            position_value = quantity * entry_price
            if position_value > capital:
                return {
                    'valid': False,
                    'message': f'Capital insuficiente. Necessário: ${position_value:.2f}, Disponível: ${capital:.2f}',
                    'quantity': Decimal('0')
                }
            
            return {
                'valid': True,
                'message': 'Posição calculada com sucesso',
                'quantity': quantity,
                'position_value': position_value,
                'risk_amount': risk_amount,
                'risk_percent': (risk_amount / capital) * Decimal('100'),
                'var_adjusted': var_adjusted
            }
            
        except Exception as e:
            logger.error(f"Erro ao calcular tamanho da posição: {e}")
            return {
                'valid': False,
                'message': f'Erro no cálculo: {str(e)}',
                'quantity': Decimal('0')
            }
    
    def get_var_adjustment_factor(self, capital: Decimal, confidence_level: float = 0.95) -> Decimal:
        """
        Calcula fator de ajuste baseado no Value at Risk.
        
        Args:
            capital: Capital atual
            confidence_level: Nível de confiança para VaR
            
        Returns:
            Fator de ajuste (0-1)
        """
        if len(self.trade_history) < 10:
            return Decimal('1')
        
        try:
            # Calcular retornos históricos
            returns = []
            for i in range(1, len(self.trade_history)):
                prev = self.trade_history[i-1].get('balance_after', Decimal('0'))
                curr = self.trade_history[i].get('balance_after', Decimal('0'))
                
                if prev > Decimal('0'):
                    ret = float((curr - prev) / prev)
                    returns.append(ret)
            
            if len(returns) < 10:
                return Decimal('1')
            
            # Calcular VaR histórico
            returns_array = np.array(returns)
            var_percentile = np.percentile(returns_array, (1 - confidence_level) * 100)
            
            # Valor absoluto do VaR
            var_abs = abs(float(capital) * var_percentile)
            var_ratio = var_abs / float(capital)
            
            # Ajustar tamanho da posição baseado no VaR
            if var_ratio > 0.05:  # VaR > 5%
                adjustment = Decimal('0.5')
            elif var_ratio > 0.03:  # VaR > 3%
                adjustment = Decimal('0.7')
            elif var_ratio > 0.02:  # VaR > 2%
                adjustment = Decimal('0.8')
            else:
                adjustment = Decimal('1')
            
            # Atualizar histórico
            self.var_history.append({
                'timestamp': datetime.now().isoformat(),
                'var_percent': var_ratio * 100,
                'adjustment_factor': float(adjustment),
                'confidence_level': confidence_level
            })
            
            # Manter histórico limitado
            if len(self.var_history) > 100:
                self.var_history = self.var_history[-100:]
            
            self.current_var = Decimal(str(var_ratio * 100))
            
            logger.debug(f"📊 VaR calculado: {var_ratio:.2%}, Ajuste: {adjustment}")
            
            return adjustment
            
        except Exception as e:
            logger.error(f"Erro no cálculo do VaR: {e}")
            return Decimal('1')
    
    def calculate_dynamic_stop_loss(
        self,
        entry_price: Decimal,
        atr: Decimal,
        side: str,
        multiplier: Decimal = None,
        volatility_adjusted: bool = True
    ) -> Decimal:
        """
        Calcula stop loss dinâmico baseado em ATR.
        
        Args:
            entry_price: Preço de entrada
            atr: Average True Range atual
            side: 'BUY' ou 'SELL'
            multiplier: Multiplicador do ATR
            volatility_adjusted: Se True, ajusta pela volatilidade
            
        Returns:
            Preço do stop loss
        """
        if multiplier is None:
            multiplier = self.config.STOP_LOSS_ATR_MULTIPLIER
        
        # Ajustar pela volatilidade se habilitado
        if volatility_adjusted and atr > Decimal('0'):
            volatility_ratio = atr / entry_price
            if volatility_ratio > Decimal('0.02'):  # Alta volatilidade (>2%)
                multiplier = multiplier * Decimal('1.5')
            elif volatility_ratio < Decimal('0.005'):  # Baixa volatilidade (<0.5%)
                multiplier = multiplier * Decimal('0.7')
        
        atr_distance = atr * multiplier
        
        if side == 'BUY':
            stop_loss = entry_price - atr_distance
            # Garantir que SL é positivo e menor que entrada
            stop_loss = max(stop_loss, entry_price * Decimal('0.95'))
        else:  # SELL
            stop_loss = entry_price + atr_distance
            # Garantir que SL é maior que entrada
            stop_loss = max(stop_loss, entry_price * Decimal('1.05'))
        
        return stop_loss
    
    def calculate_trailing_stop(
        self,
        entry_price: Decimal,
        current_price: Decimal,
        highest_price: Decimal,
        atr: Decimal,
        side: str,
        multiplier: Decimal = Decimal('2.5')
    ) -> Decimal:
        """
        Calcula trailing stop dinâmico.
        
        Args:
            entry_price: Preço de entrada
            current_price: Preço atual
            highest_price: Preço mais alto atingido
            atr: Average True Range
            side: 'BUY' ou 'SELL'
            multiplier: Multiplicador do ATR
            
        Returns:
            Preço do trailing stop
        """
        if side == 'BUY':
            # Trailing stop = preço mais alto - (ATR * multiplicador)
            trailing_stop = highest_price - (atr * multiplier)
            
            # Garantir que o trailing stop nunca desça
            min_stop_loss = entry_price * Decimal('0.99')  # Mínimo 1% abaixo da entrada
            trailing_stop = max(trailing_stop, min_stop_loss)
            
            # Garantir que está abaixo do preço atual
            trailing_stop = min(trailing_stop, current_price * Decimal('0.995'))
            
        else:  # SELL (short)
            # Para short: trailing stop = preço mais baixo + (ATR * multiplicador)
            trailing_stop = highest_price + (atr * multiplier)
            
            # Garantir que o trailing stop nunca suba
            max_stop_loss = entry_price * Decimal('1.01')  # Máximo 1% acima da entrada
            trailing_stop = min(trailing_stop, max_stop_loss)
            
            # Garantir que está acima do preço atual
            trailing_stop = max(trailing_stop, current_price * Decimal('1.005'))
        
        return trailing_stop
    
    def calculate_partial_exit_levels(
        self,
        entry_price: Decimal,
        atr: Decimal,
        num_levels: int = 3
    ) -> List[Decimal]:
        """
        Calcula níveis de saída parcial.
        
        Args:
            entry_price: Preço de entrada
            atr: Average True Range
            num_levels: Número de níveis de saída
            
        Returns:
            Lista de preços para saída parcial
        """
        levels = []
        for i in range(1, num_levels + 1):
            # Cada nível aumenta o take profit
            tp_multiplier = self.config.TAKE_PROFIT_ATR_MULTIPLIER * (i / num_levels)
            tp_price = entry_price * (1 + tp_multiplier * float(atr / entry_price))
            levels.append(Decimal(str(tp_price)))
        
        return levels
    
    def check_trading_limits(
        self,
        total_trades: int,
        daily_trades: int,
        consecutive_losses: int,
        daily_pnl: Decimal,
        current_capital: Decimal,
        var_threshold: Decimal = Decimal('0.05')
    ) -> Tuple[bool, str]:
        """
        Verifica se pode realizar mais trades baseado em limites.
        
        Returns:
            Tuple[bool, str]: (pode_trade, motivo)
        """
        # Limite diário de trades
        if self.config.MAX_DAILY_TRADES > 0 and daily_trades >= self.config.MAX_DAILY_TRADES:
            return False, f"Limite diario de trades atingido: {daily_trades}/{self.config.MAX_DAILY_TRADES}"
        
        # Limite de perdas consecutivas
        if consecutive_losses >= self.config.MAX_CONSECUTIVE_LOSSES:
            return False, f"Limite de perdas consecutivas: {consecutive_losses}/{self.config.MAX_CONSECUTIVE_LOSSES}"
        
        # Limite de perda diária
        max_daily_loss = self.config.INITIAL_CAPITAL * (self.config.MAX_DAILY_LOSS_PERCENT / Decimal('100'))
        if daily_pnl <= -max_daily_loss:
            return False, f"Limite de perda diaria atingido: ${daily_pnl:.2f}"
        
        # Verificar drawdown atual
        initial_capital = self.config.INITIAL_CAPITAL
        current_drawdown = (initial_capital - current_capital) / initial_capital * Decimal('100')
        
        if current_drawdown >= self.config.MAX_DAILY_LOSS_PERCENT:
            return False, f"Drawdown excessivo: {current_drawdown:.1f}%"
        
        # Verificar Value at Risk
        if self.current_var > var_threshold * Decimal('100'):  # Converter para percentual
            return False, f"VaR excessivo: {self.current_var:.1f}%"
        
        # Verificar se está em perda significativa
        if self.total_trades >= 10 and self.get_win_rate() < 40:
            return False, f"Win rate muito baixo: {self.get_win_rate():.1f}%"
        
        return True, "Limites OK"
    
    def calculate_var(
        self,
        returns: List[float],
        confidence_levels: List[float] = None
    ) -> Dict[str, float]:
        """
        Calcula Value at Risk (VaR) usando método histórico.
        
        Args:
            returns: Lista de retornos históricos
            confidence_levels: Níveis de confiança (padrão: [0.95, 0.99])
            
        Returns:
            Dict com VaR para cada nível de confiança
        """
        if confidence_levels is None:
            confidence_levels = [0.95, 0.99]
        
        if not returns or len(returns) < 10:
            return {f'var_{int(cl*100)}': 0.0 for cl in confidence_levels}
        
        returns_array = np.array(returns)
        var_results = {}
        
        for cl in confidence_levels:
            var = np.percentile(returns_array, (1 - cl) * 100)
            var_results[f'var_{int(cl*100)}'] = float(var)
            
            # Expected Shortfall (CVaR)
            es = returns_array[returns_array <= var].mean()
            var_results[f'es_{int(cl*100)}'] = float(es)
        
        return var_results
    
    def calculate_var_amount(
        self,
        capital: Decimal,
        returns: List[float],
        confidence_level: float = 0.95
    ) -> Decimal:
        """
        Calcula valor absoluto do VaR.
        
        Args:
            capital: Capital total
            returns: Retornos históricos
            confidence_level: Nível de confiança
            
        Returns:
            Valor máximo esperado de perda
        """
        var_results = self.calculate_var(returns, [confidence_level])
        var_key = f'var_{int(confidence_level*100)}'
        
        if var_key in var_results:
            var_percent = Decimal(str(abs(var_results[var_key])))
            var_amount = capital * var_percent
            return var_amount
        
        return Decimal('0')
    
    def get_var_adjusted_capital(self, capital: Decimal, confidence_level: float = 0.95) -> Decimal:
        """
        Retorna capital disponível ajustado pelo VaR.
        
        Args:
            capital: Capital total
            confidence_level: Nível de confiança
            
        Returns:
            Capital ajustado pelo risco
        """
        if not self.trade_history:
            return capital
        
        # Calcular retornos recentes (últimos 30 dias)
        recent_returns = []
        for trade in self.trade_history[-30:]:
            if 'return_percent' in trade:
                recent_returns.append(trade['return_percent'])
        
        if len(recent_returns) < 10:
            return capital
        
        # Calcular VaR
        var_amount = self.calculate_var_amount(capital, recent_returns, confidence_level)
        
        # Reduzir capital disponível pelo VaR
        adjusted_capital = capital - var_amount
        
        # Garantir mínimo de 50% do capital
        min_capital = capital * Decimal('0.5')
        adjusted_capital = max(adjusted_capital, min_capital)
        
        logger.info(f"💰 Capital ajustado por VaR: ${adjusted_capital:.2f} (Original: ${capital:.2f})")
        
        return adjusted_capital
    
    def update_trade_result(
        self,
        trade_result: Dict[str, Any]
    ):
        """Atualiza estatísticas após um trade"""
        self.total_trades += 1
        
        if trade_result.get('profit', Decimal('0')) > Decimal('0'):
            self.winning_trades += 1
            self.consecutive_losses = 0
        else:
            self.losing_trades += 1
            self.consecutive_losses += 1
            self.max_consecutive_losses = max(self.max_consecutive_losses, self.consecutive_losses)
        
        # Atualizar drawdown
        current_balance = trade_result.get('balance_after', Decimal('0'))
        if self.total_trades == 1:
            self.max_drawdown = Decimal('0')
            self.current_drawdown = Decimal('0')
        else:
            # Calcular drawdown atual
            peak_balance = max([t.get('balance_after', Decimal('0')) for t in self.trade_history[-10:]] + [current_balance])
            self.current_drawdown = (peak_balance - current_balance) / peak_balance * Decimal('100')
            self.max_drawdown = max(self.max_drawdown, self.current_drawdown)
        
        # Adicionar ao histórico
        self.trade_history.append(trade_result)
        
        # Manter histórico limitado
        if len(self.trade_history) > 100:
            self.trade_history = self.trade_history[-100:]
        
        # Registrar drawdown
        self.drawdown_history.append({
            'timestamp': datetime.now().isoformat(),
            'current_drawdown': float(self.current_drawdown),
            'max_drawdown': float(self.max_drawdown)
        })
        
        logger.info(f"Trade registrado. Win rate: {self.get_win_rate():.1f}%")
    
    def get_win_rate(self) -> float:
        """Retorna taxa de acerto"""
        if self.total_trades == 0:
            return 0.0
        return (self.winning_trades / self.total_trades) * 100
    
    def get_risk_metrics(self) -> Dict[str, Any]:
        """Retorna métricas de risco atuais"""
        return {
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': self.get_win_rate(),
            'consecutive_losses': self.consecutive_losses,
            'max_consecutive_losses': self.max_consecutive_losses,
            'current_drawdown_percent': float(self.current_drawdown),
            'max_drawdown_percent': float(self.max_drawdown),
            'sharpe_ratio': self.calculate_sharpe_ratio(),
            'profit_factor': self.calculate_profit_factor(),
            'current_var_percent': float(self.current_var),
            'var_adjusted_capital': float(self.get_var_adjusted_capital(
                Decimal(str(self.config.INITIAL_CAPITAL))
            ))
        }
    
    def calculate_sharpe_ratio(self, risk_free_rate: Decimal = Decimal('0.02')) -> float:
        """Calcula Sharpe Ratio dos trades recentes"""
        if len(self.trade_history) < 2:
            return 0.0
        
        # Extrair retornos
        returns = []
        for i in range(1, len(self.trade_history)):
            prev_balance = self.trade_history[i-1].get('balance_after', Decimal('0'))
            curr_balance = self.trade_history[i].get('balance_after', Decimal('0'))
            
            if prev_balance > Decimal('0'):
                returns.append(float((curr_balance - prev_balance) / prev_balance))
        
        if not returns:
            return 0.0
        
        returns_array = np.array(returns)
        excess_returns = returns_array - float(risk_free_rate) / 252  # Taxa diária
        
        if np.std(excess_returns) == 0:
            return 0.0
        
        sharpe = np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252)
        return float(sharpe)
    
    def calculate_profit_factor(self) -> float:
        """Calcula fator de lucro (gross profit / gross loss)"""
        if not self.trade_history:
            return 0.0
        
        gross_profit = Decimal('0')
        gross_loss = Decimal('0')
        
        for trade in self.trade_history:
            profit = trade.get('profit', Decimal('0'))
            if profit > Decimal('0'):
                gross_profit += profit
            else:
                gross_loss += abs(profit)
        
        if gross_loss == Decimal('0'):
            return 0.0 if gross_profit == Decimal('0') else float('inf')
        
        return float(gross_profit / gross_loss)
    
    def should_stop_trading(self) -> Tuple[bool, str]:
        """Verifica se deve parar de tradar"""
        if self.consecutive_losses >= self.config.MAX_CONSECUTIVE_LOSSES:
            return True, f"Muitas perdas consecutivas: {self.consecutive_losses}"
        
        if self.current_drawdown >= self.config.MAX_DAILY_LOSS_PERCENT:
            return True, f"Drawdown excessivo: {self.current_drawdown:.1f}%"
        
        # Verificar Value at Risk
        if self.current_var > Decimal('5'):  # VaR > 5%
            return True, f"VaR excessivo: {self.current_var:.1f}%"
        
        # Verificar se está em perda significativa
        if self.total_trades >= 10 and self.get_win_rate() < 40:
            return True, f"Win rate muito baixo: {self.get_win_rate():.1f}%"
        
        return False, "OK"
    
    def get_recommendation(self) -> Dict[str, Any]:
        """Retorna recomendações de risco"""
        should_stop, reason = self.should_stop_trading()
        
        recommendation = {
            'should_stop': should_stop,
            'reason': reason,
            'risk_level': 'LOW',
            'position_size_multiplier': 1.0,
            'suggested_risk_per_trade': float(self.config.RISK_PER_TRADE_PERCENT)
        }
        
        # Ajustar baseado no desempenho
        if self.get_win_rate() > 60:
            recommendation['risk_level'] = 'MEDIUM'
            recommendation['position_size_multiplier'] = 1.2
        elif self.get_win_rate() < 40:
            recommendation['risk_level'] = 'HIGH'
            recommendation['position_size_multiplier'] = 0.8
            recommendation['suggested_risk_per_trade'] = float(self.config.RISK_PER_TRADE_PERCENT) * 0.5
        
        # Reduzir risco se drawdown alto
        if self.current_drawdown > Decimal('10'):
            recommendation['risk_level'] = 'VERY_HIGH'
            recommendation['position_size_multiplier'] = 0.5
            recommendation['suggested_risk_per_trade'] = float(self.config.RISK_PER_TRADE_PERCENT) * 0.3
        
        # Reduzir risco se VaR alto
        if self.current_var > Decimal('3'):
            recommendation['risk_level'] = 'HIGH'
            recommendation['position_size_multiplier'] *= 0.7
            recommendation['suggested_risk_per_trade'] = float(self.config.RISK_PER_TRADE_PERCENT) * 0.6
        
        return recommendation