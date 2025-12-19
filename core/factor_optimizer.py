"""
Otimizador de Fatores usando Bayesian Optimization
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
import logging
from datetime import datetime, timedelta
import time
from dataclasses import dataclass
import json
import os

logger = logging.getLogger(__name__)

try:
    from skopt import gp_minimize
    from skopt.space import Real, Integer, Categorical
    from skopt.utils import use_named_args
    from skopt.plots import plot_convergence, plot_objective
    SKOPT_AVAILABLE = True
except ImportError:
    logger.warning("scikit-optimize não disponível. Usando otimização simples.")
    SKOPT_AVAILABLE = False

@dataclass
class OptimizationResult:
    """Resultado da otimização"""
    best_weights: Dict[str, float]
    best_score: float
    optimization_history: List[float]
    parameters_tested: List[Dict[str, float]]
    scores_achieved: List[float]
    timestamp: str

class FactorOptimizer:
    """Otimizador de pesos dos fatores usando Bayesian Optimization"""
    
    def __init__(self, strategy=None, config=None):
        """
        Inicializa o otimizador.
        
        Args:
            strategy: Instância da estratégia para backtesting
            config: Configurações do sistema
        """
        self.strategy = strategy
        self.config = config
        
        # Fatores padrão para otimização
        self.factors = {
            'rsi': {'min': 0.0, 'max': 0.4, 'default': 0.25},
            'bb': {'min': 0.0, 'max': 0.3, 'default': 0.20},
            'volume': {'min': 0.0, 'max': 0.3, 'default': 0.20},
            'momentum': {'min': 0.0, 'max': 0.2, 'default': 0.15},
            'ema_slope': {'min': 0.0, 'max': 0.15, 'default': 0.10},
            'vwap_distance': {'min': 0.0, 'max': 0.15, 'default': 0.10},
            'vwap_slope': {'min': 0.0, 'max': 0.1, 'default': 0.05},
            'order_flow': {'min': 0.0, 'max': 0.1, 'default': 0.05},
            'sentiment': {'min': 0.0, 'max': 0.1, 'default': 0.05}
        }
        
        # Histórico de otimização
        self.optimization_history = []
        self.best_result = None
        
        # Arquivo para salvar/recuperar pesos otimizados
        self.weights_file = 'data/optimized_weights.json'
        
        logger.info("✅ FactorOptimizer inicializado")
    
    def load_optimized_weights(self) -> Optional[Dict[str, float]]:
        """Carrega pesos otimizados salvos anteriormente"""
        try:
            if os.path.exists(self.weights_file):
                with open(self.weights_file, 'r') as f:
                    data = json.load(f)
                    logger.info(f"✅ Pesos otimizados carregados: {data.get('weights', {})}")
                    return data.get('weights', None)
        except Exception as e:
            logger.error(f"❌ Erro ao carregar pesos otimizados: {e}")
        return None
    
    def save_optimized_weights(self, weights: Dict[str, float], score: float):
        """Salva pesos otimizados para uso futuro"""
        try:
            data = {
                'weights': weights,
                'score': score,
                'timestamp': datetime.now().isoformat(),
                'factors': list(weights.keys())
            }
            
            os.makedirs(os.path.dirname(self.weights_file), exist_ok=True)
            
            with open(self.weights_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"✅ Pesos otimizados salvos com score: {score:.4f}")
            
        except Exception as e:
            logger.error(f"❌ Erro ao salvar pesos otimizados: {e}")
    
    def normalize_weights(self, weights: List[float]) -> Dict[str, float]:
        """
        Normaliza pesos para soma = 1 e mapeia para nomes dos fatores.
        
        Args:
            weights: Lista de pesos brutos
            
        Returns:
            Dict com pesos normalizados por fator
        """
        # Normalizar para soma = 1
        total = sum(weights)
        if total <= 0:
            # Usar pesos padrão se total for zero
            weights = [self.factors[factor]['default'] for factor in self.factors]
            total = sum(weights)
        
        normalized = [w / total for w in weights]
        
        # Mapear para nomes dos fatores
        factor_names = list(self.factors.keys())
        result = {}
        for i, factor in enumerate(factor_names):
            if i < len(normalized):
                result[factor] = normalized[i]
            else:
                result[factor] = 0.0
        
        return result
    
    def calculate_objective_score(self, weights: List[float], 
                                  historical_data: pd.DataFrame) -> float:
        """
        Calcula o score objetivo (Sharpe Ratio) para um conjunto de pesos.
        
        Args:
            weights: Lista de pesos para otimização
            historical_data: Dados históricos para backtesting
            
        Returns:
            Score negativo (para minimização)
        """
        try:
            # Normalizar pesos
            normalized_weights = self.normalize_weights(weights)
            
            # Simular performance com estes pesos
            returns = self.simulate_trading(historical_data, normalized_weights)
            
            if len(returns) < 10:
                return 100  # Penalizar se poucos trades
            
            # Calcular Sharpe Ratio
            sharpe_ratio = self.calculate_sharpe_ratio(returns)
            
            # Calcular win rate
            win_rate = np.mean([1 if r > 0 else 0 for r in returns])
            
            # Calcular profit factor
            gross_profit = sum([r for r in returns if r > 0])
            gross_loss = abs(sum([r for r in returns if r < 0]))
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0
            
            # Score composto
            score = (
                sharpe_ratio * 0.5 +
                win_rate * 0.3 +
                min(profit_factor, 3) * 0.2
            )
            
            # Penalizar se score for muito baixo
            if sharpe_ratio < 0:
                score -= abs(sharpe_ratio)
            
            logger.debug(f"Score: {score:.4f}, Sharpe: {sharpe_ratio:.4f}, Win Rate: {win_rate:.2%}")
            
            # Retornar negativo para minimização
            return -score
            
        except Exception as e:
            logger.error(f"❌ Erro no cálculo do score: {e}")
            return 100  # Penalidade alta para erros
    
    def simulate_trading(self, data: pd.DataFrame, weights: Dict[str, float]) -> List[float]:
        """
        Simula trading com pesos específicos.
        
        Args:
            data: Dados históricos
            weights: Pesos dos fatores
            
        Returns:
            Lista de retornos dos trades
        """
        returns = []
        position = 0
        entry_price = 0
        
        # Calcular scores para cada ponto
        for i in range(20, len(data)):
            current = data.iloc[i]
            
            # Calcular score composto
            score = 0
            
            # RSI factor
            rsi_factor = 0
            if current['rsi'] < 30:  # Oversold
                rsi_factor = (30 - current['rsi']) / 30
            score += rsi_factor * weights.get('rsi', 0)
            
            # Bollinger Bands factor
            bb_factor = 0
            if current['bb_position'] < 0.2:
                bb_factor = (0.2 - current['bb_position']) * 5
            score += bb_factor * weights.get('bb', 0)
            
            # Volume factor
            vol_factor = max(0, current['volume_ratio'] - 1)
            score += vol_factor * weights.get('volume', 0)
            
            # Momentum factor
            mom_factor = max(0, current['momentum_3']) / 100
            score += mom_factor * weights.get('momentum', 0)
            
            # EMA Slope factor
            ema_factor = 1 if current['ema_slope'] > 0 else 0
            score += ema_factor * weights.get('ema_slope', 0)
            
            # VWAP Distance factor
            vwap_factor = max(0, -current['vwap_distance']) / 10
            score += vwap_factor * weights.get('vwap_distance', 0)
            
            # Simular trades
            if score > 0.5 and position == 0:  # Entrada
                position = 1
                entry_price = current['close']
                
            elif (score < 0.3 or current['rsi'] > 70) and position == 1:  # Saída
                exit_price = current['close']
                returns.append((exit_price - entry_price) / entry_price)
                position = 0
        
        return returns
    
    def calculate_sharpe_ratio(self, returns: List[float], risk_free_rate: float = 0.02) -> float:
        """Calcula Sharpe Ratio anualizado"""
        if not returns:
            return 0
        
        returns_array = np.array(returns)
        excess_returns = returns_array - risk_free_rate / 252  # Taxa diária
        
        if np.std(excess_returns) == 0:
            return 0
        
        sharpe = np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252)
        return sharpe
    
    def optimize_bayesian(self, historical_data: pd.DataFrame, 
                         n_calls: int = 50, n_random_starts: int = 10) -> OptimizationResult:
        """
        Executa otimização Bayesiana dos pesos.
        
        Args:
            historical_data: Dados históricos
            n_calls: Número de iterações
            n_random_starts: Número de pontos iniciais aleatórios
            
        Returns:
            Resultado da otimização
        """
        if not SKOPT_AVAILABLE:
            logger.warning("scikit-optimize não disponível. Usando otimização simples.")
            return self.optimize_simple(historical_data)
        
        try:
            # Definir espaço de busca para cada fator
            dimensions = []
            for factor, bounds in self.factors.items():
                dimensions.append(Real(bounds['min'], bounds['max'], name=factor))
            
            # Função objetivo
            @use_named_args(dimensions=dimensions)
            def objective(**params):
                weights_list = [params[factor] for factor in self.factors.keys()]
                return self.calculate_objective_score(weights_list, historical_data)
            
            # Executar otimização Bayesiana
            logger.info(f"🚀 Iniciando otimização Bayesiana ({n_calls} iterações)")
            
            result = gp_minimize(
                func=objective,
                dimensions=dimensions,
                n_calls=n_calls,
                n_random_starts=n_random_starts,
                random_state=42,
                verbose=True,
                acq_func='EI'  # Expected Improvement
            )
            
            # Processar resultado
            best_weights_raw = result.x
            best_weights = self.normalize_weights(best_weights_raw)
            best_score = -result.fun  # Converter para positivo
            
            # Salvar histórico
            optimization_result = OptimizationResult(
                best_weights=best_weights,
                best_score=best_score,
                optimization_history=result.func_vals,
                parameters_tested=[dict(zip(self.factors.keys(), x)) for x in result.x_iters],
                scores_achieved=[-score for score in result.func_vals],
                timestamp=datetime.now().isoformat()
            )
            
            self.best_result = optimization_result
            
            # Salvar pesos otimizados
            self.save_optimized_weights(best_weights, best_score)
            
            logger.info(f"✅ Otimização concluída! Melhor score: {best_score:.4f}")
            logger.info(f"📊 Melhores pesos: {best_weights}")
            
            return optimization_result
            
        except Exception as e:
            logger.error(f"❌ Erro na otimização Bayesiana: {e}")
            return self.optimize_simple(historical_data)
    
    def optimize_simple(self, historical_data: pd.DataFrame) -> OptimizationResult:
        """Otimização simples usando grid search básico"""
        logger.info("🔧 Executando otimização simples...")
        
        best_score = -float('inf')
        best_weights = None
        history = []
        
        # Testar combinações simples
        test_weights = [
            # Pesos equilibrados
            [0.20, 0.15, 0.15, 0.15, 0.10, 0.10, 0.05, 0.05, 0.05],
            # Ênfase em RSI e Volume
            [0.30, 0.10, 0.25, 0.10, 0.05, 0.05, 0.05, 0.05, 0.05],
            # Ênfase em Bollinger e Momentum
            [0.15, 0.25, 0.10, 0.20, 0.10, 0.05, 0.05, 0.05, 0.05],
            # Todos fatores iguais
            [0.11, 0.11, 0.11, 0.11, 0.11, 0.11, 0.11, 0.11, 0.11]
        ]
        
        for weights in test_weights:
            score = -self.calculate_objective_score(weights, historical_data)
            normalized = self.normalize_weights(weights)
            
            history.append(score)
            
            if score > best_score:
                best_score = score
                best_weights = normalized
        
        if best_weights is None:
            best_weights = self.normalize_weights([self.factors[f]['default'] for f in self.factors])
        
        result = OptimizationResult(
            best_weights=best_weights,
            best_score=best_score,
            optimization_history=history,
            parameters_tested=test_weights,
            scores_achieved=history,
            timestamp=datetime.now().isoformat()
        )
        
        self.save_optimized_weights(best_weights, best_score)
        
        logger.info(f"✅ Otimização simples concluída! Score: {best_score:.4f}")
        
        return result
    
    def rolling_optimization(self, historical_data: pd.DataFrame, 
                           window_size: int = 500, step_size: int = 100) -> List[Dict[str, float]]:
        """
        Executa otimização em janela rolante para adaptação dinâmica.
        
        Args:
            historical_data: Dados históricos completos
            window_size: Tamanho da janela para otimização
            step_size: Passo para mover a janela
            
        Returns:
            Lista de pesos otimizados ao longo do tempo
        """
        optimized_weights = []
        
        for start in range(0, len(historical_data) - window_size, step_size):
            end = start + window_size
            window_data = historical_data.iloc[start:end]
            
            logger.info(f"🔍 Otimizando janela {start}-{end}...")
            
            result = self.optimize_simple(window_data)
            
            optimized_weights.append({
                'start_index': start,
                'end_index': end,
                'weights': result.best_weights,
                'score': result.best_score,
                'timestamp': datetime.now().isoformat()
            })
        
        return optimized_weights
    
    def get_current_weights(self) -> Dict[str, float]:
        """Retorna os melhores pesos atuais"""
        if self.best_result:
            return self.best_result.best_weights
        
        # Tentar carregar pesos salvos
        loaded_weights = self.load_optimized_weights()
        if loaded_weights:
            return loaded_weights
        
        # Usar pesos padrão
        return {factor: self.factors[factor]['default'] for factor in self.factors}
    
    def update_weights_dynamically(self, recent_performance: List[float]) -> Dict[str, float]:
        """
        Atualiza pesos dinamicamente baseado em performance recente.
        
        Args:
            recent_performance: Lista de retornos recentes
            
        Returns:
            Pesos atualizados
        """
        current_weights = self.get_current_weights()
        
        if len(recent_performance) < 5:
            return current_weights
        
        # Analisar performance recente
        win_rate = np.mean([1 if p > 0 else 0 for p in recent_performance])
        avg_win = np.mean([p for p in recent_performance if p > 0]) if any(p > 0 for p in recent_performance) else 0
        avg_loss = abs(np.mean([p for p in recent_performance if p < 0])) if any(p < 0 for p in recent_performance) else 0
        
        # Ajustar pesos baseado em performance
        adjusted_weights = current_weights.copy()
        
        if win_rate > 0.6:  # Boa performance
            # Aumentar pesos de fatores que funcionaram
            adjustment = 1.1
        elif win_rate < 0.4:  # Performance ruim
            # Reduzir exposição
            adjustment = 0.9
        else:
            adjustment = 1.0
        
        # Aplicar ajuste
        for factor in adjusted_weights:
            adjusted_weights[factor] *= adjustment
        
        # Normalizar para soma = 1
        total = sum(adjusted_weights.values())
        for factor in adjusted_weights:
            adjusted_weights[factor] /= total
        
        logger.info(f"📈 Pesos ajustados dinamicamente. Win rate: {win_rate:.2%}")
        
        return adjusted_weights

class TwitterSentimentAnalyzer:
    """Integrador de análise de sentimento do Twitter com fatores de mercado"""
    
    def __init__(self, twitter_monitor=None):
        self.twitter_monitor = twitter_monitor
        self.sentiment_history = []
        self.last_update = None
        
    async def get_sentiment_factor(self) -> Dict[str, Any]:
        """Retorna fator de sentimento para uso na estratégia"""
        if not self.twitter_monitor:
            return {
                'sentiment_score': 0.0,
                'weight': 0.05,
                'adjusted_weight': 0.05,
                'signal': 'NEUTRAL',
                'confidence': 0.0
            }
        
        try:
            # Obter dados de sentimento
            sentiment_data = self.twitter_monitor.get_sentiment_for_trading()
            
            # Calcular fator ajustado
            base_weight = 0.15  # Peso base para sentimento
            adjustment = sentiment_data.get('weight_adjustment', 1.0)
            confidence = sentiment_data.get('confidence', 0.0)
            
            # Ajustar peso baseado na confiança
            adjusted_weight = base_weight * adjustment * confidence
            
            # Registrar no histórico
            self.sentiment_history.append({
                'score': sentiment_data['sentiment_score'],
                'weight': adjusted_weight,
                'timestamp': datetime.now().isoformat()
            })
            
            # Manter histórico limitado
            if len(self.sentiment_history) > 100:
                self.sentiment_history = self.sentiment_history[-100:]
            
            self.last_update = datetime.now()
            
            return {
                'sentiment_score': sentiment_data['sentiment_score'],
                'sentiment_level': sentiment_data['sentiment_level'],
                'weight': base_weight,
                'adjusted_weight': min(0.25, adjusted_weight),  # Limitar a 25%
                'signal': sentiment_data.get('trading_signal', 'HOLD'),
                'confidence': confidence,
                'momentum': sentiment_data.get('momentum', 0.0),
                'volume_alert': sentiment_data.get('volume_alert', False),
                'event_detected': sentiment_data.get('event_detected', False),
                'recent_events': sentiment_data.get('recent_events', [])
            }
            
        except Exception as e:
            logger.error(f"❌ Erro ao obter fator de sentimento: {e}")
            return {
                'sentiment_score': 0.0,
                'weight': 0.05,
                'adjusted_weight': 0.05,
                'signal': 'NEUTRAL',
                'confidence': 0.0
            }
    
    def should_adjust_trading(self, sentiment_data: Dict[str, Any]) -> bool:
        """Determina se deve ajustar trading baseado em sentimento"""
        score = abs(sentiment_data.get('sentiment_score', 0))
        confidence = sentiment_data.get('confidence', 0)
        event_detected = sentiment_data.get('event_detected', False)
        
        return (
            score > 0.7 or 
            event_detected or 
            (confidence > 0.7 and abs(sentiment_data.get('momentum', 0)) > 0.02)
        )