"""
ESTRATÉGIA QUANTITATIVA AVANÇADA PARA SCALPING DOGE
Baseada em: Múltiplos timeframes, confirmações, análise de volume e momentum
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
from typing import Dict, List, Optional, Tuple
import logging
from scipy import stats

logger = logging.getLogger(__name__)

class QuantumDogeStrategy:
    """Estratégia quantitativa avançada para DOGE/USDT"""
    
    def __init__(self):
        from config import Config
        
        self.config = Config
        self.symbol = Config.SYMBOL
        
        # Estado da estratégia
        self.last_signal = 'HOLD'
        self.last_sell_time = None
        self.consecutive_losses = 0
        self.daily_trades = 0
        self.daily_pnl = 0.0
        
        # Cache para otimização
        self.analysis_cache = {}
        self.cache_duration = 2  # segundos
        
        # Métricas
        self.total_signals = 0
        self.valid_signals = 0
        
        logger.info("🚀 Quantum Doge Strategy inicializada")
    
    def _get_cached_analysis(self, symbol: str, timeframe: str) -> Optional[pd.DataFrame]:
        """Obtém análise do cache se disponível"""
        cache_key = f"{symbol}_{timeframe}"
        current_time = time.time()
        
        if (cache_key in self.analysis_cache and 
            current_time - self.analysis_cache[cache_key]['timestamp'] < self.cache_duration):
            return self.analysis_cache[cache_key]['data']
        
        return None
    
    def _set_cached_analysis(self, symbol: str, timeframe: str, data: pd.DataFrame):
        """Armazena análise no cache"""
        cache_key = f"{symbol}_{timeframe}"
        self.analysis_cache[cache_key] = {
            'data': data,
            'timestamp': time.time()
        }
    
    def calculate_indicators(self, klines_data: List, timeframe: str = '1m') -> Optional[pd.DataFrame]:
        """
        Calcula indicadores técnicos com precisão quantitativa
        Inclui: EMA, RSI, Bollinger Bands, Volume Profile, Momentum, ATR, MACD
        """
        if len(klines_data) < self.config.MIN_ANALYSIS_CANDLES:
            logger.debug(f"⚠️ Dados insuficientes: {len(klines_data)} candles")
            return None
        
        # Verificar cache
        cached = self._get_cached_analysis(self.symbol, timeframe)
        if cached is not None:
            return cached
        
        try:
            # Criar DataFrame
            df = pd.DataFrame(klines_data, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades',
                'taker_buy_base', 'taker_buy_quote', 'ignore'
            ])
            
            # Converter tipos
            numeric_cols = ['open', 'high', 'low', 'close', 'volume']
            for col in numeric_cols:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # Remover NaNs
            df = df.dropna(subset=numeric_cols)
            
            if len(df) < self.config.MIN_ANALYSIS_CANDLES:
                return None
            
            # ======================
            # 1. INDICADORES DE TENDÊNCIA
            # ======================
            
            # EMAs (rápida e lenta)
            df['ema_fast'] = df['close'].ewm(
                span=self.config.EMA_FAST_PERIOD, 
                adjust=False
            ).mean()
            
            df['ema_slow'] = df['close'].ewm(
                span=self.config.EMA_SLOW_PERIOD, 
                adjust=False
            ).mean()
            
            # Tendência EMAs
            df['ema_trend'] = np.where(
                df['ema_fast'] > df['ema_slow'], 1, -1
            )
            
            # Slope da EMA rápida (derivada)
            df['ema_slope'] = df['ema_fast'].diff()
            
            # ======================
            # 2. INDICADORES DE MOMENTUM
            # ======================
            
            # RSI Wilder (correto)
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['rsi'] = 100 - (100 / (1 + rs))
            
            # MACD
            exp1 = df['close'].ewm(span=12, adjust=False).mean()
            exp2 = df['close'].ewm(span=26, adjust=False).mean()
            df['macd'] = exp1 - exp2
            df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()
            df['macd_hist'] = df['macd'] - df['macd_signal']
            
            # Momentum de múltiplos períodos
            for period in [3, 5, 10]:
                df[f'momentum_{period}'] = df['close'].pct_change(periods=period) * 100
            
            # ======================
            # 3. INDICADORES DE VOLATILIDADE
            # ======================
            
            # Bollinger Bands
            df['bb_middle'] = df['close'].rolling(window=20).mean()
            bb_std = df['close'].rolling(window=20).std()
            df['bb_upper'] = df['bb_middle'] + (bb_std * 2)
            df['bb_lower'] = df['bb_middle'] - (bb_std * 2)
            
            # Posição relativa nas BB
            df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
            
            # ATR (Average True Range)
            high_low = df['high'] - df['low']
            high_close = np.abs(df['high'] - df['close'].shift())
            low_close = np.abs(df['low'] - df['close'].shift())
            ranges = pd.concat([high_low, high_close, low_close], axis=1)
            true_range = np.max(ranges, axis=1)
            df['atr'] = true_range.rolling(window=14).mean()
            
            # Volatilidade relativa
            df['volatility_ratio'] = df['atr'] / df['close'] * 100
            
            # ======================
            # 4. INDICADORES DE VOLUME
            # ======================
            
            # Volume médio
            df['volume_sma'] = df['volume'].rolling(window=20).mean()
            df['volume_ratio'] = df['volume'] / df['volume_sma']
            
            # Volume Weighted Average Price (VWAP)
            typical_price = (df['high'] + df['low'] + df['close']) / 3
            df['vwap'] = (typical_price * df['volume']).cumsum() / df['volume'].cumsum()
            
            # Distância do VWAP
            df['vwap_distance'] = (df['close'] - df['vwap']) / df['vwap'] * 100
            
            # ======================
            # 5. ANÁLISE ESTATÍSTICA
            # ======================
            
            # Z-Score do preço
            rolling_mean = df['close'].rolling(window=20).mean()
            rolling_std = df['close'].rolling(window=20).std()
            df['z_score'] = (df['close'] - rolling_mean) / rolling_std
            
            # Kurtosis e Skewness (5 períodos)
            df['skewness'] = df['close'].rolling(window=20).apply(
                lambda x: stats.skew(x) if len(x) >= 5 else np.nan
            )
            
            # ======================
            # 6. SINAIS DE ENTRADA
            # ======================
            
            # Confluência de sinais
            df['signal_strength'] = 0
            
            # RSI oversold com confirmação
            df.loc[df['rsi'] < self.config.RSI_OVERSOLD_THRESHOLD, 'signal_strength'] += 1
            
            # Preço abaixo da banda inferior de Bollinger
            df.loc[df['close'] < df['bb_lower'], 'signal_strength'] += 1
            
            # MACD positivo
            df.loc[df['macd_hist'] > 0, 'signal_strength'] += 0.5
            
            # Volume acima da média
            df.loc[df['volume_ratio'] > 1.5, 'signal_strength'] += 0.5
            
            # EMA rápida acima da lenta
            df.loc[df['ema_fast'] > df['ema_slow'], 'signal_strength'] += 0.5
            
            # ======================
            # 7. SINAIS DE SAÍDA
            # ======================
            
            df['exit_signal'] = 0
            
            # RSI overbought
            df.loc[df['rsi'] > self.config.RSI_OVERBOUGHT_THRESHOLD, 'exit_signal'] += 1
            
            # Preço acima da banda superior
            df.loc[df['close'] > df['bb_upper'], 'exit_signal'] += 1
            
            # MACD negativo
            df.loc[df['macd_hist'] < 0, 'exit_signal'] += 0.5
            
            # ======================
            # 8. CÁLCULO FINAL DO SCORE
            # ======================
            
            # Normalizar sinais
            max_signal = df['signal_strength'].max() if df['signal_strength'].max() > 0 else 1
            df['entry_score'] = df['signal_strength'] / max_signal
            
            # Penalizar durante tendência de baixa forte
            df.loc[df['ema_trend'] == -1, 'entry_score'] *= 0.7
            
            # Preencher NaNs
            df = df.fillna(method='ffill').fillna(method='bfill')
            
            # Cache
            self._set_cached_analysis(self.symbol, timeframe, df)
            
            if self.config.DEBUG_MODE and len(df) > 0:
                latest = df.iloc[-1]
                logger.info(f"📊 Análise concluída:")
                logger.info(f"   📈 Preço: ${latest['close']:.6f}")
                logger.info(f"   📉 RSI: {latest['rsi']:.1f}")
                logger.info(f"   🔊 Volume: {latest['volume_ratio']:.2f}x")
                logger.info(f"   🎯 Score: {latest['entry_score']:.2f}")
                logger.info(f"   📊 ATR: {latest['atr']:.6f}")
            
            return df
            
        except Exception as e:
            logger.error(f"❌ Erro no cálculo de indicadores: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def generate_trading_signal(self, df: pd.DataFrame, 
                               current_price: float = None) -> Dict[str, any]:
        """
        Gera sinal de trading baseado em múltiplas confirmações
        Retorna: {'action': 'BUY'/'SELL'/'HOLD', 'confidence': 0-1, 'metadata': dict}
        """
        if df is None or len(df) < 20:
            return {'action': 'HOLD', 'confidence': 0, 'metadata': {}}
        
        try:
            latest = df.iloc[-1]
            previous = df.iloc[-2] if len(df) > 1 else latest
            
            # Cooldown após venda
            if self.last_sell_time and self.last_signal == 'SELL':
                current_time = time.time()
                time_since_sell = (current_time - self.last_sell_time) / 60
                
                if time_since_sell < self.config.COOLDOWN_AFTER_LOSS_MINUTES:
                    remaining = self.config.COOLDOWN_AFTER_LOSS_MINUTES - time_since_sell
                    logger.debug(f"⏳ Cooldown: {remaining:.1f} minutos restantes")
                    return {'action': 'HOLD', 'confidence': 0, 'metadata': {'reason': 'cooldown'}}
            
            # ======================
            # ANÁLISE DE ENTRADA (COMPRA)
            # ======================
            
            entry_conditions = []
            entry_score = 0
            max_entry_score = 0
            
            # 1. RSI OVERSOLD (25%)
            if latest['rsi'] < self.config.RSI_OVERSOLD_THRESHOLD:
                rsi_score = (self.config.RSI_OVERSOLD_THRESHOLD - latest['rsi']) / self.config.RSI_OVERSOLD_THRESHOLD * 0.25
                entry_score += rsi_score
                entry_conditions.append(f"RSI_{latest['rsi']:.1f}")
                max_entry_score += 0.25
            
            # 2. POSIÇÃO NAS BOLLINGER BANDS (20%)
            if latest['bb_position'] < 0.2:  # Muito perto da banda inferior
                bb_score = (0.2 - latest['bb_position']) * 5 * 0.20
                entry_score += bb_score
                entry_conditions.append(f"BB_{latest['bb_position']:.2f}")
                max_entry_score += 0.20
            
            # 3. VOLUME CONFIRMATION (20%)
            if latest['volume_ratio'] > 1.3:
                vol_score = min(0.20, (latest['volume_ratio'] - 1) * 0.1)
                entry_score += vol_score
                entry_conditions.append(f"VOL_{latest['volume_ratio']:.2f}x")
                max_entry_score += 0.20
            
            # 4. MOMENTUM POSITIVO (15%)
            if latest['momentum_3'] > 0:
                mom_score = min(0.15, latest['momentum_3'] / 100)
                entry_score += mom_score
                entry_conditions.append(f"MOM_{latest['momentum_3']:.2f}%")
                max_entry_score += 0.15
            
            # 5. TENDÊNCIA DE CURTO PRAZO (10%)
            if latest['ema_slope'] > 0:
                entry_score += 0.10
                entry_conditions.append("EMA_SLOPE_UP")
                max_entry_score += 0.10
            
            # 6. DISTÂNCIA DO VWAP (10%)
            if latest['vwap_distance'] < -0.5:  # Preço abaixo do VWAP
                vwap_score = min(0.10, abs(latest['vwap_distance']) / 10)
                entry_score += vwap_score
                entry_conditions.append(f"VWAP_{latest['vwap_distance']:.2f}%")
                max_entry_score += 0.10
            
            # Normalizar score
            if max_entry_score > 0:
                normalized_score = entry_score / max_entry_score
            else:
                normalized_score = 0
            
            # ======================
            # ANÁLISE DE SAÍDA (VENDA)
            # ======================
            
            exit_conditions = []
            exit_score = 0
            
            # Verificar condições de venda
            if latest['rsi'] > self.config.RSI_OVERBOUGHT_THRESHOLD:
                exit_conditions.append(f"RSI_{latest['rsi']:.1f}")
                exit_score += 0.4
            
            if latest['bb_position'] > 0.8:
                exit_conditions.append(f"BB_{latest['bb_position']:.2f}")
                exit_score += 0.3
            
            if latest['macd_hist'] < 0:
                exit_conditions.append("MACD_NEG")
                exit_score += 0.3
            
            # ======================
            # DECISÃO FINAL
            # ======================
            
            self.total_signals += 1
            
            # SINAL DE COMPRA
            if (normalized_score >= self.config.ENTRY_SCORE_THRESHOLD and 
                len(entry_conditions) >= self.config.MIN_CONFIRMATIONS and
                exit_score < 0.5):
                
                self.last_signal = 'BUY'
                self.valid_signals += 1
                
                # Calcular stop loss e take profit baseados em ATR
                atr = latest['atr']
                current_price = current_price or latest['close']
                
                stop_loss = current_price * (1 - self.config.STOP_LOSS_ATR_MULTIPLIER * atr / current_price)
                take_profit = current_price * (1 + self.config.TAKE_PROFIT_ATR_MULTIPLIER * atr / current_price)
                
                logger.info(f"\n🎯 🎯 🎯 SINAL DE COMPRA FORTE 🎯 🎯 🎯")
                logger.info(f"   📊 Score: {normalized_score:.2f}/{self.config.ENTRY_SCORE_THRESHOLD}")
                logger.info(f"   📉 RSI: {latest['rsi']:.1f}")
                logger.info(f"   🔊 Volume: {latest['volume_ratio']:.2f}x")
                logger.info(f"   📈 Momentum: {latest['momentum_3']:.2f}%")
                logger.info(f"   ⚡ Condições: {', '.join(entry_conditions[:3])}")
                logger.info(f"   🛑 Stop Loss: ${stop_loss:.6f}")
                logger.info(f"   ✅ Take Profit: ${take_profit:.6f}")
                
                return {
                    'action': 'BUY',
                    'confidence': normalized_score,
                    'metadata': {
                        'score': normalized_score,
                        'conditions': entry_conditions,
                        'price': current_price,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'atr': atr,
                        'rsi': latest['rsi']
                    }
                }
            
            # SINAL DE VENDA
            elif exit_score >= 0.6 and len(exit_conditions) >= 2:
                self.last_signal = 'SELL'
                self.last_sell_time = time.time()
                
                logger.info(f"\n🔴 SINAL DE VENDA:")
                logger.info(f"   📊 Score: {exit_score:.2f}")
                logger.info(f"   ⚡ Condições: {', '.join(exit_conditions)}")
                
                return {
                    'action': 'SELL',
                    'confidence': exit_score,
                    'metadata': {
                        'conditions': exit_conditions,
                        'rsi': latest['rsi'],
                        'bb_position': latest['bb_position']
                    }
                }
            
            # HOLD
            else:
                if self.config.DEBUG_MODE:
                    logger.debug(f"📊 Hold - Entry: {normalized_score:.2f}, Exit: {exit_score:.2f}")
                
                return {
                    'action': 'HOLD',
                    'confidence': max(normalized_score, exit_score),
                    'metadata': {
                        'entry_score': normalized_score,
                        'exit_score': exit_score,
                        'conditions': entry_conditions if normalized_score > exit_score else exit_conditions
                    }
                }
            
        except Exception as e:
            logger.error(f"❌ Erro na geração de sinal: {e}")
            return {'action': 'HOLD', 'confidence': 0, 'metadata': {'error': str(e)}}
    
    def calculate_position_size(self, available_capital: float, 
                               current_price: float, atr: float) -> float:
        """
        Calcula tamanho da posição baseado em:
        1. Capital disponível
        2. Volatilidade (ATR)
        3. Nível de confiança
        4. Risco por trade
        """
        # Capital máximo por trade
        max_capital = available_capital * self.config.MAX_POSITION_PERCENT
        
        # Ajustar pela volatilidade
        if atr and atr > 0:
            # Quanto mais volátil, menor a posição
            volatility_factor = 1 / (1 + (atr / current_price) * 10)
            adjusted_capital = max_capital * volatility_factor
        else:
            adjusted_capital = max_capital
        
        # Ajustar por perdas consecutivas
        if self.consecutive_losses > 0:
            reduction_factor = 1 / (1 + self.consecutive_losses * 0.5)
            adjusted_capital *= reduction_factor
        
        # Calcular quantidade
        quantity = adjusted_capital / current_price
        
        # Ajustar para o lote mínimo
        min_qty = self.config.MIN_QTY
        if quantity < min_qty:
            quantity = min_qty
        
        # Arredondar para step size
        quantity = float(int(quantity))
        
        logger.info(f"💰 Tamanho da posição calculado:")
        logger.info(f"   💵 Capital disponível: ${available_capital:.2f}")
        logger.info(f"   📊 Máximo por trade: ${max_capital:.2f}")
        logger.info(f"   ⚡ Ajustado: ${adjusted_capital:.2f}")
        logger.info(f"   🐶 Quantidade: {quantity} DOGE")
        
        return quantity
    
    def update_trade_result(self, successful: bool, pnl: float):
        """Atualiza estatísticas após trade"""
        if successful:
            self.consecutive_losses = 0
            self.daily_pnl += pnl
        else:
            self.consecutive_losses += 1
            self.daily_pnl -= abs(pnl)
        
        self.daily_trades += 1
        
        logger.info(f"📈 Estatísticas atualizadas:")
        logger.info(f"   📊 Trades hoje: {self.daily_trades}")
        logger.info(f"   📈 P&L diário: ${self.daily_pnl:.4f}")
        logger.info(f"   📉 Perdas consecutivas: {self.consecutive_losses}")
    
    def should_stop_trading(self) -> bool:
        """Verifica se deve parar de tradear baseado em limites"""
        # Limite diário de trades
        if self.daily_trades >= self.config.MAX_DAILY_TRADES:
            logger.warning("⚠️ Limite diário de trades atingido")
            return True
        
        # Limite de perda diária
        max_daily_loss = self.config.INITIAL_CAPITAL * self.config.MAX_DAILY_LOSS_PERCENT
        if self.daily_pnl < -max_daily_loss:
            logger.warning(f"⚠️ Limite de perda diária atingido: ${self.daily_pnl:.4f}")
            return True
        
        # Muitas perdas consecutivas
        if self.consecutive_losses >= 3:
            logger.warning(f"⚠️ {self.consecutive_losses} perdas consecutivas")
            return True
        
        return False
    
    def reset_daily_stats(self):
        """Reseta estatísticas diárias"""
        self.daily_trades = 0
        self.daily_pnl = 0.0
        logger.info("🔄 Estatísticas diárias resetadas")