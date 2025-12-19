"""
ESTRATÉGIA QUANTITATIVA AVANÇADA PARA SCALPING DOGE
Baseada em: Múltiplos timeframes, confirmações, análise de volume e momentum
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
from typing import Dict, List, Optional, Tuple, Any
import logging
from scipy import stats
import asyncio
import json

logger = logging.getLogger(__name__)

class QuantumDogeStrategy:
    """Estratégia quantitativa avançada para DOGE/USDT"""
    
    def __init__(self, binance_client=None):
        # Import corrigido para usar config do core.config
        try:
            # Tenta importar do core.config
            from core.config import config as Config
        except ImportError:
            # Fallback: se não conseguir, tenta importar localmente
            try:
                from config import Config
            except ImportError:
                # Último fallback: cria uma configuração mínima
                class Config:
                    SYMBOL = "DOGEUSDT"
                    INITIAL_CAPITAL = 4.0
                    TESTNET_MODE = False
                    EMA_FAST = 9
                    EMA_SLOW = 21
                    RSI_OVERSOLD = 35
                    RSI_OVERBOUGHT = 70
                    MIN_ANALYSIS_CANDLES = 20
                    ENTRY_SCORE_THRESHOLD = 0.65
                    MIN_CONFIRMATIONS = 3
                    COOLDOWN_AFTER_LOSS_MINUTES = 5
                    STOP_LOSS_ATR_MULTIPLIER = 1.5
                    TAKE_PROFIT_ATR_MULTIPLIER = 2.0
                    MAX_POSITION_PERCENT = 0.7
                    MIN_QTY = 100  # ✅ Aproximadamente $1 (considerando DOGE ~$0.01)
#                     MAX_DAILY_TRADES = 10  # ✅ REMOVIDO: Sem limite de trades
                    MAX_DAILY_LOSS_PERCENT = 0.15
                    DEBUG_MODE = False
                    MULTI_TIMEFRAME_CONFIRMATIONS = False
        
        self.config = Config
        self.symbol = Config.SYMBOL
        self.client = binance_client
        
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
        
        # Fatores avançados
        try:
            from data.advanced_factors import AdvancedMarketFactors
            self.advanced_factors = AdvancedMarketFactors(binance_client)
        except ImportError:
            logger.warning("AdvancedMarketFactors não disponível")
            self.advanced_factors = None
        
        # Otimizador de fatores
        try:
            from core.factor_optimizer import FactorOptimizer
            self.factor_optimizer = FactorOptimizer()
            self.current_weights = self.factor_optimizer.get_current_weights()
        except ImportError:
            logger.warning("FactorOptimizer não disponível")
            self.factor_optimizer = None
            self.current_weights = {
                'rsi': 0.25,
                'bb': 0.20,
                'volume': 0.20,
                'momentum': 0.15,
                'ema_slope': 0.10,
                'vwap_distance': 0.10,
                'vwap_slope': 0.05,
                'order_flow': 0.05,
                'sentiment': 0.05
            }
        
        # Multi-timeframe analysis
        self.multi_timeframe_signals = {}
        
        # Performance history
        self.trade_history = []
        self.recent_performance = []
        
        # Twitter Sentiment Integration
        self.twitter_monitor = None
        self.sentiment_analyzer = None
        try:
            from data.twitter_monitor import TwitterMonitor
            from core.factor_optimizer import TwitterSentimentAnalyzer
        
            self.twitter_monitor = TwitterMonitor(self.config)
            self.sentiment_analyzer = TwitterSentimentAnalyzer(self.twitter_monitor)
        
            # Iniciar monitoramento em uma thread separada para evitar problemas com asyncio
            self.start_twitter_monitor_in_thread()  # ✅ Nome correto
        
            logger.info("✅ Twitter Sentiment Monitor integrado")
        except ImportError as e:
            logger.warning(f"Twitter Monitor não disponível: {e}")
        except Exception as e:
            logger.error(f"❌ Falha ao inicializar o Twitter Monitor: {e}")

        logger.info("🚀 Quantum Doge Strategy inicializada com fatores dinâmicos")
        logger.info(f"📊 Pesos iniciais: {json.dumps(self.current_weights, indent=2)}")

    def start_twitter_monitor_in_thread(self):
        """Inicia o monitor do Twitter em uma thread separada de forma segura"""
        if self.twitter_monitor:
            import threading
            import asyncio
            
            def run_twitter_monitor():
                """Função wrapper para executar o monitoramento"""
                try:
                    # Criar novo loop de eventos para esta thread
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    
                    # Iniciar monitoramento contínuo
                    loop.run_until_complete(
                        self.twitter_monitor.continuous_monitoring()
                    )
                except Exception as e:
                    logger.error(f"❌ Twitter Monitor thread falhou: {e}")
                    self.twitter_monitor = None
            
            # Iniciar thread em background
            twitter_thread = threading.Thread(target=run_twitter_monitor, daemon=True, name="TwitterMonitorThread")
            twitter_thread.start()
            logger.info("✅ Thread do Twitter Monitor iniciada (segura)")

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
    
    async def calculate_advanced_factors(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calcula fatores avançados de mercado"""
        if self.advanced_factors is None:
            return df
        
        try:
            # Obter dados do order book
            order_book = None
            if self.client:
                order_book = await self.advanced_factors.fetch_order_book(self.symbol)
            
            # Calcular todos os fatores avançados
            df = self.advanced_factors.calculate_all_factors(df, order_book)
            
            # Adicionar fatores calculados
            if order_book:
                # Order flow imbalance
                ofi_result = self.advanced_factors.calculate_order_flow_imbalance(
                    order_book.get('bids', []),
                    order_book.get('asks', [])
                )
                df['order_flow_imbalance'] = ofi_result.get('weighted_imbalance', 0)
                
                # Market microstructure
                microstructure = self.advanced_factors.calculate_market_microstructure(
                    order_book.get('bids', []),
                    order_book.get('asks', [])
                )
                df['market_depth'] = microstructure.get('total_depth', 0)
                df['price_impact'] = microstructure.get('price_impact', 0)
            
            # Sentiment score (simulado)
            sentiment = await self.advanced_factors.get_sentiment_score()
            df['sentiment_score'] = sentiment
            
            return df
            
        except Exception as e:
            logger.error(f"❌ Erro no cálculo de fatores avançados: {e}")
            return df
    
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
                span=self.config.EMA_FAST, 
                adjust=False
            ).mean()
            
            df['ema_slow'] = df['close'].ewm(
                span=self.config.EMA_SLOW, 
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
            # 6. SINAIS DE ENTRADA (atualizado com pesos dinâmicos)
            # ======================
            
            # Confluência de sinais usando pesos dinâmicos
            df['signal_strength'] = 0
            
            # RSI oversold com confirmação
            rsi_weight = self.current_weights.get('rsi', 0.25)
            df.loc[df['rsi'] < self.config.RSI_OVERSOLD, 'signal_strength'] += rsi_weight
            
            # Preço abaixo da banda inferior de Bollinger
            bb_weight = self.current_weights.get('bb', 0.20)
            df.loc[df['close'] < df['bb_lower'], 'signal_strength'] += bb_weight
            
            # MACD positivo
            df.loc[df['macd_hist'] > 0, 'signal_strength'] += 0.05  # Peso fixo para confirmação
            
            # Volume acima da média
            volume_weight = self.current_weights.get('volume', 0.20)
            df.loc[df['volume_ratio'] > 1.5, 'signal_strength'] += volume_weight * 0.5
            
            # EMA rápida acima da lenta
            ema_weight = self.current_weights.get('ema_slope', 0.10)
            df.loc[df['ema_fast'] > df['ema_slow'], 'signal_strength'] += ema_weight
            
            # Momentum positivo
            momentum_weight = self.current_weights.get('momentum', 0.15)
            df.loc[df['momentum_3'] > 0, 'signal_strength'] += momentum_weight
            
            # ======================
            # 7. SINAIS DE SAÍDA
            # ======================
            
            df['exit_signal'] = 0
            
            # RSI overbought
            df.loc[df['rsi'] > self.config.RSI_OVERBOUGHT, 'exit_signal'] += 0.4
            
            # Preço acima da banda superior
            df.loc[df['close'] > df['bb_upper'], 'exit_signal'] += 0.3
            
            # MACD negativo
            df.loc[df['macd_hist'] < 0, 'exit_signal'] += 0.3
            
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
    
    async def generate_trading_signal(self, df: pd.DataFrame,
                                    current_price: float = None,
                                    include_twitter_sentiment: bool = True) -> Dict[str, any]:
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
            
            # 1. RSI OVERSOLD (peso dinâmico)
            rsi_weight = self.current_weights.get('rsi', 0.25)
            if latest['rsi'] < self.config.RSI_OVERSOLD:
                rsi_score = (self.config.RSI_OVERSOLD - latest['rsi']) / self.config.RSI_OVERSOLD * rsi_weight
                entry_score += rsi_score
                entry_conditions.append(f"RSI_{latest['rsi']:.1f}")
                max_entry_score += rsi_weight
            
            # 2. POSIÇÃO NAS BOLLINGER BANDS (peso dinâmico)
            bb_weight = self.current_weights.get('bb', 0.20)
            if latest['bb_position'] < 0.2:  # Muito perto da banda inferior
                bb_score = (0.2 - latest['bb_position']) * 5 * bb_weight
                entry_score += bb_score
                entry_conditions.append(f"BB_{latest['bb_position']:.2f}")
                max_entry_score += bb_weight
            
            # 3. VOLUME CONFIRMATION (peso dinâmico)
            volume_weight = self.current_weights.get('volume', 0.20)
            if latest['volume_ratio'] > 1.3:
                vol_score = min(volume_weight, (latest['volume_ratio'] - 1) * 0.1)
                entry_score += vol_score
                entry_conditions.append(f"VOL_{latest['volume_ratio']:.2f}x")
                max_entry_score += volume_weight
            
            # 4. MOMENTUM POSITIVO (peso dinâmico)
            momentum_weight = self.current_weights.get('momentum', 0.15)
            if latest['momentum_3'] > 0:
                mom_score = min(momentum_weight, latest['momentum_3'] / 100)
                entry_score += mom_score
                entry_conditions.append(f"MOM_{latest['momentum_3']:.2f}%")
                max_entry_score += momentum_weight
            
            # 5. TENDÊNCIA DE CURTO PRAZO (peso dinâmico)
            ema_weight = self.current_weights.get('ema_slope', 0.10)
            if latest['ema_slope'] > 0:
                entry_score += ema_weight
                entry_conditions.append("EMA_SLOPE_UP")
                max_entry_score += ema_weight
            
            # 6. DISTÂNCIA DO VWAP (peso dinâmico)
            vwap_distance_weight = self.current_weights.get('vwap_distance', 0.10)
            if latest['vwap_distance'] < -0.5:  # Preço abaixo do VWAP
                vwap_score = min(vwap_distance_weight, abs(latest['vwap_distance']) / 10)
                entry_score += vwap_score
                entry_conditions.append(f"VWAP_{latest['vwap_distance']:.2f}%")
                max_entry_score += vwap_distance_weight
            
            # 7. VWAP SLOPE (peso dinâmico)
            vwap_slope_weight = self.current_weights.get('vwap_slope', 0.05)
            if 'vwap_slope' in latest and latest['vwap_slope'] > 0.001:
                vwap_slope_score = min(vwap_slope_weight, latest['vwap_slope'] * 10)
                entry_score += vwap_slope_score
                entry_conditions.append(f"VWAP_SLOPE_{latest['vwap_slope']:.4f}")
                max_entry_score += vwap_slope_weight
            
            # 8. ORDER FLOW IMBALANCE (peso dinâmico)
            order_flow_weight = self.current_weights.get('order_flow', 0.05)
            if 'order_flow_imbalance' in latest and latest['order_flow_imbalance'] > 0.1:
                ofi_score = min(order_flow_weight, latest['order_flow_imbalance'] * 0.5)
                entry_score += ofi_score
                entry_conditions.append(f"OFI_{latest['order_flow_imbalance']:.2f}")
                max_entry_score += order_flow_weight
            
            # 9. SENTIMENT (peso dinâmico)
            sentiment_weight = self.current_weights.get('sentiment', 0.05)
            if 'sentiment_score' in latest and latest['sentiment_score'] > 0.6:
                sentiment_score = (latest['sentiment_score'] - 0.5) * 0.1
                entry_score += min(sentiment_weight, sentiment_score)
                entry_conditions.append(f"SENT_{latest['sentiment_score']:.2f}")
                max_entry_score += sentiment_weight
            
            # 10. TWITTER SENTIMENT FACTOR (peso dinâmico)
            if include_twitter_sentiment and self.sentiment_analyzer:
                try:
                    sentiment_data = await self.sentiment_analyzer.get_sentiment_factor()
                    
                    sentiment_weight = sentiment_data.get('adjusted_weight', 0.05)
                    sentiment_score = sentiment_data.get('sentiment_score', 0)
                    
                    if sentiment_score > 0.1:  # Sentimento positivo
                        sentiment_factor = min(sentiment_weight, sentiment_score)
                        entry_score += sentiment_factor
                        entry_conditions.append(f"TWITTER_{sentiment_data.get('sentiment_level', 'NEUTRAL')}")
                        max_entry_score += sentiment_weight
                        
                        # Log importante se sentimento for extremo
                        if sentiment_score > 0.7:
                            logger.warning(f"🎯 SENTIMENTO EXTREMO NO TWITTER: {sentiment_data.get('sentiment_level')}")
                            logger.warning(f"   📊 Score: {sentiment_score:.3f}")
                            logger.warning(f"   ⚖️ Peso ajustado: {sentiment_weight:.3f}")
                            
                except KeyError as e:
                    logger.warning(f"⚠️ Chave não encontrada nos dados de sentimento do Twitter: {e}. Ignorando fator de sentimento.")
                except AttributeError as e:
                    logger.warning(f"⚠️ Dados de sentimento do Twitter inválidos: {e}. Ignorando fator de sentimento.")
                except Exception as e:
                    logger.error(f"❌ Erro no fator de sentimento: {e}")
            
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
            if latest['rsi'] > self.config.RSI_OVERBOUGHT:
                exit_conditions.append(f"RSI_{latest['rsi']:.1f}")
                exit_score += 0.4
            
            if latest['bb_position'] > 0.8:
                exit_conditions.append(f"BB_{latest['bb_position']:.2f}")
                exit_score += 0.3
            
            if latest['macd_hist'] < 0:
                exit_conditions.append("MACD_NEG")
                exit_score += 0.3
            
            # ======================
            # CONFIRMAÇÃO MULTI-TIMEFRAME
            # ======================
            
            multi_timeframe_confirmations = 0
            if self.config.MULTI_TIMEFRAME_CONFIRMATIONS:
                # Verificar confirmação em timeframe maior (5m)
                # Em um cenário real, você buscaria e analisaria os dados do timeframe maior aqui.
                multi_timeframe_confirmations = self.config.MIN_CONFIRMATIONS
            
            # ======================
            # DECISÃO FINAL
            # ======================
            
            self.total_signals += 1
            
            # SINAL DE COMPRA
            min_confirmations = max(self.config.MIN_CONFIRMATIONS, 
                                  multi_timeframe_confirmations)
            
            if (normalized_score >= self.config.ENTRY_SCORE_THRESHOLD and 
                len(entry_conditions) >= min_confirmations and
                exit_score < 0.5):
                
                self.last_signal = 'BUY'
                self.valid_signals += 1
                
                # Calcular stop loss e take profit baseados em ATR dinâmico
                atr = latest['atr']
                current_price = current_price or latest['close']
                
                # Stop loss dinâmico baseado em volatilidade
                volatility_factor = max(0.5, min(2.0, latest['volatility_ratio'] / 2))
                stop_loss_multiplier = self.config.STOP_LOSS_ATR_MULTIPLIER * volatility_factor
                take_profit_multiplier = self.config.TAKE_PROFIT_ATR_MULTIPLIER * volatility_factor
                
                stop_loss = current_price * (1 - stop_loss_multiplier * atr / current_price)
                take_profit = current_price * (1 + take_profit_multiplier * atr / current_price)
                
                # Níveis de saída parcial
                partial_tp_levels = [
                    current_price * (1 + take_profit_multiplier * 0.5 * atr / current_price),
                    current_price * (1 + take_profit_multiplier * 0.75 * atr / current_price),
                    take_profit
                ]
                
                logger.info(f"\n🎯 🎯 🎯 SINAL DE COMPRA FORTE 🎯 🎯 🎯")
                logger.info(f"   📊 Score: {normalized_score:.2f}/{self.config.ENTRY_SCORE_THRESHOLD}")
                logger.info(f"   📉 RSI: {latest['rsi']:.1f}")
                logger.info(f"   🔊 Volume: {latest['volume_ratio']:.2f}x")
                logger.info(f"   📈 Momentum: {latest['momentum_3']:.2f}%")
                logger.info(f"   ⚡ Condições: {', '.join(entry_conditions[:3])}")
                logger.info(f"   🛑 Stop Loss: ${stop_loss:.6f}")
                logger.info(f"   ✅ Take Profit: ${take_profit:.6f}")
                logger.info(f"   📊 ATR: {atr:.6f}")
                logger.info(f"   ⚡ Volatility Factor: {volatility_factor:.2f}")
                
                return {
                    'action': 'BUY',
                    'confidence': normalized_score,
                    'metadata': {
                        'score': normalized_score,
                        'conditions': entry_conditions,
                        'price': current_price,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'partial_tp_levels': partial_tp_levels,
                        'atr': atr,
                        'rsi': latest['rsi'],
                        'volatility_factor': volatility_factor,
                        'weights_used': self.current_weights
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
                        'conditions': entry_conditions if normalized_score > exit_score else exit_conditions,
                        'weights_used': self.current_weights
                    }
                }
            
        except Exception as e:
            logger.error(f"❌ Erro na geração de sinal: {e}")
            return {'action': 'HOLD', 'confidence': 0, 'metadata': {'error': str(e)}}
    
    def calculate_position_size(self, available_capital: float, 
                               current_price: float, atr: float,
                               var_adjusted: bool = True) -> float:
        """
        Calcula tamanho da posição baseado em:
        1. Capital disponível
        2. Volatilidade (ATR)
        3. Nível de confiança
        4. Risco por trade
        5. Value at Risk (VaR) se habilitado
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
        
        # Ajustar por VaR se habilitado
        if var_adjusted and hasattr(self, 'recent_performance') and len(self.recent_performance) >= 10:
            # Calcular VaR simples (95% confidence)
            returns = np.array(self.recent_performance[-50:])  # Últimos 50 retornos
            if len(returns) >= 10:
                var_95 = np.percentile(returns, 5)  # Pior perda esperada em 95% dos casos
                if var_95 < -0.02:  # Se VaR > 2% de perda
                    risk_adjustment = 1 - (abs(var_95) / 0.05)  # Reduz até 60%
                    risk_adjustment = max(0.4, min(1.0, risk_adjustment))
                    adjusted_capital *= risk_adjustment
                    logger.debug(f"💰 Ajuste por VaR: {risk_adjustment:.2f} (VaR: {var_95:.2%})")
        
        # Calcular quantidade
        # Calcular quantidade
        quantity = adjusted_capital / current_price
        
        # ✅ GARANTIR MÍNIMO DE $1
        min_usd_value = 1.0  # Valor mínimo em USD
        min_qty_by_value = min_usd_value / current_price
        
        # Usar o maior entre o mínimo configurado e o mínimo por valor
        min_qty = max(self.config.MIN_QTY, min_qty_by_value)
        
        # Arredondar para o step size
        quantity = max(quantity, min_qty)
        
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
            self.recent_performance.append(abs(pnl) / 100)  # Normalizar
        else:
            self.consecutive_losses += 1
            self.daily_pnl -= abs(pnl)
            self.recent_performance.append(-abs(pnl) / 100)
        
        self.daily_trades += 1
        
        # Manter histórico limitado
        if len(self.recent_performance) > 100:
            self.recent_performance = self.recent_performance[-100:]
        
        # Atualizar pesos dinamicamente se otimizador disponível
        if (self.factor_optimizer and 
            len(self.recent_performance) >= 5 and
            self.daily_trades % 5 == 0):  # Atualizar a cada 5 trades
            try:
                self.current_weights = self.factor_optimizer.update_weights_dynamically(
                    self.recent_performance
                )
                logger.info(f"📈 Pesos atualizados dinamicamente: {self.current_weights}")
            except Exception as e:
                logger.error(f"❌ Erro na atualização dinâmica de pesos: {e}")
        
        logger.info(f"📈 Estatísticas atualizadas:")
        logger.info(f"   📊 Trades hoje: {self.daily_trades}")
        logger.info(f"   📈 P&L diário: ${self.daily_pnl:.4f}")
        logger.info(f"   📉 Perdas consecutivas: {self.consecutive_losses}")
        logger.info(f"   📊 Win rate recente: {self.calculate_recent_win_rate():.1%}")
    
    def calculate_recent_win_rate(self, lookback: int = 20) -> float:
        """Calcula win rate dos últimos trades"""
        if not self.recent_performance:
            return 0.0
        
        recent = self.recent_performance[-lookback:] if len(self.recent_performance) > lookback else self.recent_performance
        wins = sum(1 for p in recent if p > 0)
        total = len(recent)
        
        return wins / total if total > 0 else 0.0
    
    def should_stop_trading(self) -> bool:
        """Verifica se deve parar de tradear baseado em limites"""
        # ✅ REMOVIDO: Limite diário de trades (não há mais limite)
        # if self.daily_trades >= self.config.MAX_DAILY_TRADES:
        #     logger.warning("⚠️ Limite diário de trades atingido")
        #     return True
        
        # Limite de perda diária
        max_daily_loss = self.config.INITIAL_CAPITAL * self.config.MAX_DAILY_LOSS_PERCENT
        if self.daily_pnl < -max_daily_loss:
            logger.warning(f"⚠️ Limite de perda diária atingido: ${self.daily_pnl:.4f}")
            return True
        
        # Muitas perdas consecutivas
        if self.consecutive_losses >= 3:
            logger.warning(f"⚠️ {self.consecutive_losses} perdas consecutivas")
            return True
        
        # Win rate muito baixo
        recent_win_rate = self.calculate_recent_win_rate()
        if len(self.recent_performance) >= 10 and recent_win_rate < 0.3:
            logger.warning(f"⚠️ Win rate muito baixo: {recent_win_rate:.1%}")
            return True
        
        return False
    def get_strategy_metrics(self) -> Dict[str, Any]:
        """
        Retorna métricas da estratégia para a interface gráfica
        Método necessário para integração com trading_engine.py e modern_interface.py
        
        Returns:
            Dict[str, Any]: Dicionário com métricas da estratégia
        """
        try:
            # Calcular eficiência de sinais
            signal_efficiency = 0
            if self.total_signals > 0:
                signal_efficiency = self.valid_signals / self.total_signals
            
            # Coletar métricas de Twitter se disponível
            twitter_metrics = {}
            if hasattr(self, 'twitter_monitor') and self.twitter_monitor:
                try:
                    twitter_metrics = {
                        'twitter_active': True,
                        'recent_tweets': getattr(self.twitter_monitor, 'recent_tweets_count', 0),
                        'sentiment_score': getattr(self.twitter_monitor, 'current_sentiment_score', 0.5)
                    }
                except:
                    twitter_metrics = {'twitter_active': False}
            
            # Coletar métricas de otimização se disponível
            optimizer_metrics = {}
            if hasattr(self, 'factor_optimizer') and self.factor_optimizer:
                try:
                    optimizer_metrics = {
                        'optimizer_active': True,
                        'optimization_count': getattr(self.factor_optimizer, 'optimization_count', 0),
                        'last_optimization': getattr(self.factor_optimizer, 'last_optimization_time', None)
                    }
                except:
                    optimizer_metrics = {'optimizer_active': False}
            
            # Métricas principais
            metrics = {
                # Contadores básicos
                'total_signals': self.total_signals,
                'valid_signals': self.valid_signals,
                'daily_trades': self.daily_trades,
                'daily_pnl': self.daily_pnl,
                'consecutive_losses': self.consecutive_losses,
                
                # Métricas calculadas
                'recent_win_rate': self.calculate_recent_win_rate(),
                'current_weights': self.current_weights,
                'signal_efficiency': signal_efficiency,
                
                # Status da estratégia
                'last_signal': self.last_signal,
                'strategy_active': True,
                'should_stop': self.should_stop_trading(),
                
                # Performance histórica
                'total_trades': len(self.trade_history) if hasattr(self, 'trade_history') else 0,
                'recent_performance_count': len(self.recent_performance) if hasattr(self, 'recent_performance') else 0,
                
                # Cache status
                'cache_size': len(self.analysis_cache) if hasattr(self, 'analysis_cache') else 0,
                
                # Multi-timeframe
                'multi_timeframe_signals': len(self.multi_timeframe_signals) if hasattr(self, 'multi_timeframe_signals') else 0,
                
                # Integrações
                'twitter_integration': hasattr(self, 'twitter_monitor') and self.twitter_monitor is not None,
                'advanced_factors': hasattr(self, 'advanced_factors') and self.advanced_factors is not None,
                'factor_optimizer': hasattr(self, 'factor_optimizer') and self.factor_optimizer is not None,
                
                # Métricas específicas
                **twitter_metrics,
                **optimizer_metrics
            }
            
            # Log para debug (apenas se DEBUG_MODE ativo)
            if hasattr(self, 'config') and getattr(self.config, 'DEBUG_MODE', False):
                import json
                print(f"📊 Métricas da estratégia coletadas: {json.dumps(metrics, indent=2, default=str)}")
            
            return metrics
            
        except Exception as e:
            print(f"❌ Erro ao coletar métricas da estratégia: {e}")
            import traceback
            traceback.print_exc()
            
            # Retornar métricas mínimas em caso de erro
            return {
                'error': str(e),
                'total_signals': getattr(self, 'total_signals', 0),
                'valid_signals': getattr(self, 'valid_signals', 0),
                'daily_trades': getattr(self, 'daily_trades', 0),
                'daily_pnl': getattr(self, 'daily_pnl', 0.0),
                'consecutive_losses': getattr(self, 'consecutive_losses', 0),
                'strategy_active': False
            }
