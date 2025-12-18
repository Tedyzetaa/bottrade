"""
TESTES DA ESTRATÉGIA - Testes unitários para a estratégia de trading
"""
import unittest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

# Adicionar diretório pai ao path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.technical_analysis import TechnicalAnalyzer
from data.market_analyzer import MarketAnalyzer
from config import Config

class TestTechnicalAnalysis(unittest.TestCase):
    """Testes para análise técnica"""
    
    def setUp(self):
        """Configuração inicial"""
        self.analyzer = TechnicalAnalyzer()
        
        # Criar dados de teste
        np.random.seed(42)
        dates = pd.date_range(start='2023-01-01', periods=100, freq='H')
        
        # Criar preços com tendência e ruído
        trend = np.linspace(100, 110, 100)
        noise = np.random.normal(0, 2, 100)
        
        self.test_data = pd.DataFrame({
            'timestamp': dates,
            'open': trend + noise,
            'high': trend + noise + np.random.uniform(0, 1, 100),
            'low': trend + noise - np.random.uniform(0, 1, 100),
            'close': trend + noise + np.random.normal(0, 0.5, 100),
            'volume': np.random.uniform(1000, 10000, 100)
        })
        self.test_data.set_index('timestamp', inplace=True)
    
    def test_rsi_calculation(self):
        """Testa cálculo do RSI"""
        prices = pd.Series([100, 102, 101, 103, 105, 104, 106, 107, 105, 104])
        rsi = self.analyzer.calculate_rsi(prices, period=3)
        
        self.assertIsInstance(rsi, pd.Series)
        self.assertEqual(len(rsi), len(prices))
        self.assertTrue(all(0 <= r <= 100 for r in rsi.dropna()))
    
    def test_macd_calculation(self):
        """Testa cálculo do MACD"""
        prices = pd.Series(np.random.randn(100).cumsum() + 100)
        macd_data = self.analyzer.calculate_macd(prices)
        
        self.assertIn('macd', macd_data)
        self.assertIn('signal', macd_data)
        self.assertIn('histogram', macd_data)
        
        self.assertEqual(len(macd_data['macd']), len(prices))
    
    def test_bollinger_bands(self):
        """Testa cálculo de Bollinger Bands"""
        prices = pd.Series(np.random.randn(100) + 100)
        bb_data = self.analyzer.calculate_bollinger_bands(prices)
        
        self.assertIn('upper', bb_data)
        self.assertIn('middle', bb_data)
        self.assertIn('lower', bb_data)
        
        # Verificar se a banda superior é maior que a inferior
        self.assertTrue(all(bb_data['upper'] > bb_data['lower']))
    
    def test_atr_calculation(self):
        """Testa cálculo do ATR"""
        high = pd.Series([105, 106, 107, 108, 109])
        low = pd.Series([100, 101, 102, 103, 104])
        close = pd.Series([102, 103, 104, 105, 106])
        
        atr = self.analyzer.calculate_atr(high, low, close, period=3)
        
        self.assertIsInstance(atr, pd.Series)
        self.assertTrue(all(atr.dropna() > 0))
    
    def test_all_indicators(self):
        """Testa cálculo de todos os indicadores"""
        df_with_indicators = self.analyzer.calculate_all_indicators(self.test_data)
        
        # Verificar se colunas foram adicionadas
        expected_columns = ['rsi', 'macd', 'macd_signal', 'macd_hist', 
                          'bb_upper', 'bb_middle', 'bb_lower', 'atr']
        
        for col in expected_columns:
            self.assertIn(col, df_with_indicators.columns)
        
        # Verificar se não há NaN em excesso
        nan_percentage = df_with_indicators.isna().sum().sum() / df_with_indicators.size
        self.assertLess(nan_percentage, 0.5)  # Menos de 50% NaN
    
    def test_trading_signals(self):
        """Testa geração de sinais de trading"""
        df_with_indicators = self.analyzer.calculate_all_indicators(self.test_data)
        signals = self.analyzer.get_trading_signals(df_with_indicators)
        
        self.assertIn('signal', signals)
        self.assertIn('strength', signals)
        self.assertIn('indicators', signals)
        
        # Verificar valores válidos
        self.assertIn(signals['signal'], ['BUY', 'SELL', 'HOLD'])
        self.assertTrue(0 <= signals['strength'] <= 1)

class TestMarketAnalysis(unittest.TestCase):
    """Testes para análise de mercado"""
    
    def setUp(self):
        """Configuração inicial"""
        # Mock do data fetcher para testes
        class MockDataFetcher:
            def get_klines(self, symbol, interval, limit):
                # Retornar dados simulados
                np.random.seed(42)
                klines = []
                
                base_time = int(datetime.now().timestamp() * 1000)
                
                for i in range(limit):
                    open_price = 0.1 + np.random.rand() * 0.01
                    close_price = open_price + np.random.randn() * 0.001
                    high_price = max(open_price, close_price) + abs(np.random.randn() * 0.0005)
                    low_price = min(open_price, close_price) - abs(np.random.randn() * 0.0005)
                    
                    klines.append([
                        base_time - i * 60000,  # timestamp
                        str(open_price),        # open
                        str(high_price),        # high
                        str(low_price),         # low
                        str(close_price),       # close
                        str(np.random.uniform(1000, 10000)),  # volume
                        "0", "0", "0", "0", "0", "0"  # outros campos
                    ])
                
                return klines
            
            def get_current_price(self, symbol):
                return 0.105
            
            def get_24h_stats(self, symbol):
                return {
                    'price_change_percent': 2.5,
                    'volume': 1000000,
                    'quote_volume': 105000
                }
            
            def get_orderbook(self, symbol, limit):
                return {
                    'bids': [[0.104, 1000], [0.1039, 2000]],
                    'asks': [[0.1051, 1500], [0.1052, 2500]]
                }
        
        self.data_fetcher = MockDataFetcher()
        self.analyzer = MarketAnalyzer(self.data_fetcher)
    
    def test_trend_analysis(self):
        """Testa análise de tendência"""
        analysis = self.analyzer._analyze_trend('DOGEUSDT')
        
        self.assertIn('consolidated_trend', analysis)
        self.assertIn('trend_score', analysis)
        
        # Verificar valores válidos
        self.assertIn(analysis['consolidated_trend'], 
                     ['STRONG_BULLISH', 'BULLISH', 'NEUTRAL', 'BEARISH', 'STRONG_BEARISH'])
        self.assertTrue(-1 <= analysis['trend_score'] <= 1)
    
    def test_volume_analysis(self):
        """Testa análise de volume"""
        analysis = self.analyzer._analyze_volume('DOGEUSDT')
        
        self.assertIn('volume_ratio', analysis)
        self.assertIn('buy_ratio', analysis)
        self.assertIn('interpretation', analysis)
        
        # Verificar valores válidos
        self.assertGreater(analysis['volume_ratio'], 0)
        self.assertTrue(0 <= analysis['buy_ratio'] <= 1)
    
    def test_volatility_analysis(self):
        """Testa análise de volatilidade"""
        analysis = self.analyzer._analyze_volatility('DOGEUSDT')
        
        self.assertIn('level', analysis)
        self.assertIn('historical_volatility', analysis)
        
        # Verificar nível de volatilidade válido
        self.assertIn(analysis['level'], 
                     ['VERY_LOW', 'LOW', 'MODERATE', 'HIGH', 'EXTREME'])
    
    def test_market_conditions(self):
        """Testa análise completa de condições"""
        analysis = self.analyzer.analyze_market_conditions('DOGEUSDT')
        
        self.assertIn('trend', analysis)
        self.assertIn('volume', analysis)
        self.assertIn('volatility', analysis)
        self.assertIn('overall_score', analysis)
        self.assertIn('trading_recommendation', analysis)
        
        # Verificar valores válidos
        self.assertTrue(0 <= analysis['overall_score'] <= 1)
        self.assertIn(analysis['trading_recommendation'],
                     ['STRONG_BUY', 'BUY', 'CAUTIOUS_BUY', 'HOLD',
                      'CAUTIOUS_SELL', 'SELL', 'STRONG_SELL', 'AVOID_TRADING'])

class TestRiskManagement(unittest.TestCase):
    """Testes para gerenciamento de risco"""
    
    def setUp(self):
        """Configuração inicial"""
        from utils.helpers import calculate_pnl, calculate_risk_reward_ratio
        
        self.calculate_pnl = calculate_pnl
        self.calculate_rr = calculate_risk_reward_ratio
    
    def test_pnl_calculation(self):
        """Testa cálculo de P&L"""
        # Trade lucrativo
        pnl_profit = self.calculate_pnl(
            entry_price=100,
            exit_price=105,
            quantity=10,
            fee_rate=0.001
        )
        
        self.assertGreater(pnl_profit['net_pnl'], 0)
        self.assertGreater(pnl_profit['pnl_percent'], 0)
        
        # Trade com prejuízo
        pnl_loss = self.calculate_pnl(
            entry_price=100,
            exit_price=95,
            quantity=10,
            fee_rate=0.001
        )
        
        self.assertLess(pnl_loss['net_pnl'], 0)
        self.assertLess(pnl_loss['pnl_percent'], 0)
        
        # Verificar taxas
        self.assertGreater(pnl_profit['total_fees'], 0)
        self.assertEqual(pnl_profit['total_fees'], 
                        pnl_profit['entry_fee'] + pnl_profit['exit_fee'])
    
    def test_risk_reward_ratio(self):
        """Testa cálculo de risco/recompensa"""
        # RR positivo
        rr_positive = self.calculate_rr(
            entry_price=100,
            stop_loss=95,
            take_profit=110
        )
        
        self.assertGreater(rr_positive, 0)
        
        # RR zero (stop = entry)
        rr_zero = self.calculate_rr(
            entry_price=100,
            stop_loss=100,
            take_profit=110
        )
        
        self.assertEqual(rr_zero, 0)
    
    def test_win_rate_calculation(self):
        """Testa cálculo de win rate"""
        from utils.helpers import calculate_win_rate
        
        trades = [
            {'pnl': 50},
            {'pnl': -20},
            {'pnl': 30},
            {'pnl': -10},
            {'pnl': 40}
        ]
        
        stats = calculate_win_rate(trades)
        
        self.assertEqual(stats['total_trades'], 5)
        self.assertEqual(stats['winning_trades'], 3)
        self.assertEqual(stats['losing_trades'], 2)
        self.assertAlmostEqual(stats['win_rate'], 60.0)  # 3/5 = 60%
        self.assertGreater(stats['profit_factor'], 0)

class TestConfigValidation(unittest.TestCase):
    """Testes para validação de configuração"""
    
    def setUp(self):
        """Configuração inicial"""
        from utils.validators import (
            validate_symbol, validate_price, validate_quantity,
            validate_percentage, ConfigValidator
        )
        
        self.validate_symbol = validate_symbol
        self.validate_price = validate_price
        self.validate_quantity = validate_quantity
        self.validate_percentage = validate_percentage
        self.validator = ConfigValidator
    
    def test_symbol_validation(self):
        """Testa validação de símbolo"""
        # Símbolos válidos
        valid_symbols = ['DOGEUSDT', 'BTCUSDT', 'ETHUSDT', 'BNBUSDT']
        
        for symbol in valid_symbols:
            is_valid, msg = self.validate_symbol(symbol)
            self.assertTrue(is_valid, f"{symbol} deveria ser válido: {msg}")
        
        # Símbolos inválidos
        invalid_symbols = ['DOGE', 'USDTDOGE', 'ABC', '123', '']
        
        for symbol in invalid_symbols:
            is_valid, msg = self.validate_symbol(symbol)
            self.assertFalse(is_valid, f"{symbol} deveria ser inválido")
    
    def test_price_validation(self):
        """Testa validação de preço"""
        # Preços válidos
        valid_prices = [100, 0.001, "0.123456", 999999.99]
        
        for price in valid_prices:
            is_valid, msg = self.validate_price(price)
            self.assertTrue(is_valid, f"{price} deveria ser válido: {msg}")
        
        # Preços inválidos
        invalid_prices = [0, -100, "abc", None, 1000001]
        
        for price in invalid_prices:
            is_valid, msg = self.validate_price(price)
            self.assertFalse(is_valid, f"{price} deveria ser inválido")
    
    def test_quantity_validation(self):
        """Testa validação de quantidade"""
        # Quantidades válidas
        valid_quantities = [1, 0.001, "100.5", 999999]
        
        for qty in valid_quantities:
            is_valid, msg = self.validate_quantity(qty, min_qty=0.001, max_qty=1000000)
            self.assertTrue(is_valid, f"{qty} deveria ser válido: {msg}")
        
        # Quantidades inválidas
        invalid_quantities = [0, -1, 1000001, "abc"]
        
        for qty in invalid_quantities:
            is_valid, msg = self.validate_quantity(qty, min_qty=0.001, max_qty=1000000)
            self.assertFalse(is_valid, f"{qty} deveria ser inválido")
    
    def test_percentage_validation(self):
        """Testa validação de porcentagem"""
        # Porcentagens válidas
        valid_percentages = [0, 50, 100, "75.5", 0.001]
        
        for pct in valid_percentages:
            is_valid, msg = self.validate_percentage(pct, min_val=0, max_val=100)
            self.assertTrue(is_valid, f"{pct}% deveria ser válido: {msg}")
        
        # Porcentagens inválidas
        invalid_percentages = [-1, 101, "abc", None]
        
        for pct in invalid_percentages:
            is_valid, msg = self.validate_percentage(pct, min_val=0, max_val=100)
            self.assertFalse(is_valid, f"{pct}% deveria ser inválido")
    
    def test_config_validator(self):
        """Testa validação completa de configuração"""
        # Configuração válida
        valid_config = {
            'BINANCE_API_KEY': 'test' + 'x' * 31,
            'BINANCE_SECRET_KEY': 'test' + 'x' * 59,
            'SYMBOL': 'DOGEUSDT',
            'INITIAL_CAPITAL': 100.0,
            'MAX_POSITION_PERCENT': 0.5,
            'STOP_LOSS_PERCENT': 1.0,
            'TAKE_PROFIT_PERCENT': 2.0
        }
        
        results = self.validator.validate_full_config(valid_config)
        self.assertTrue(results['is_valid'])
        self.assertEqual(len(results['errors']), 0)
        
        # Configuração inválida
        invalid_config = {
            'BINANCE_API_KEY': 'short',
            'SYMBOL': 'INVALID',
            'MAX_POSITION_PERCENT': 1.5  # > 100%
        }
        
        results = self.validator.validate_full_config(invalid_config)
        self.assertFalse(results['is_valid'])
        self.assertGreater(len(results['errors']), 0)

class TestIntegration(unittest.TestCase):
    """Testes de integração"""
    
    def test_data_pipeline(self):
        """Testa pipeline completo de dados"""
        # Criar dados de teste
        dates = pd.date_range(start='2023-01-01', periods=50, freq='H')
        
        np.random.seed(42)
        prices = 100 + np.random.randn(50).cumsum()
        
        test_data = pd.DataFrame({
            'open': prices,
            'high': prices + np.random.uniform(0, 2, 50),
            'low': prices - np.random.uniform(0, 2, 50),
            'close': prices + np.random.normal(0, 0.5, 50),
            'volume': np.random.uniform(1000, 10000, 50)
        }, index=dates)
        
        # Pipeline: Dados -> Indicadores -> Sinais
        analyzer = TechnicalAnalyzer()
        
        # 1. Calcular indicadores
        df_with_indicators = analyzer.calculate_all_indicators(test_data)
        
        # Verificar se indicadores foram calculados
        self.assertIn('rsi', df_with_indicators.columns)
        self.assertIn('macd', df_with_indicators.columns)
        self.assertIn('bb_upper', df_with_indicators.columns)
        
        # 2. Gerar sinais
        signals = analyzer.get_trading_signals(df_with_indicators)
        
        # Verificar sinais
        self.assertIn('signal', signals)
        self.assertIn('strength', signals)
        
        # 3. Verificar consistência
        self.assertTrue(0 <= signals['strength'] <= 1)
        self.assertIn(signals['signal'], ['BUY', 'SELL', 'HOLD'])
    
    def test_risk_calculation_pipeline(self):
        """Testa pipeline de cálculo de risco"""
        from utils.helpers import calculate_pnl, calculate_win_rate
        
        # Simular trades
        trades = []
        
        for i in range(10):
            entry = 100 + np.random.randn() * 5
            exit = entry + np.random.randn() * 10
            quantity = np.random.uniform(1, 10)
            
            pnl_data = calculate_pnl(entry, exit, quantity, 0.001)
            
            trades.append({
                'pnl': pnl_data['net_pnl'],
                'pnl_percent': pnl_data['pnl_percent'],
                'fees': pnl_data['total_fees']
            })
        
        # Calcular estatísticas
        stats = calculate_win_rate(trades)
        
        # Verificar resultados
        self.assertGreaterEqual(stats['total_trades'], 0)
        self.assertTrue(0 <= stats['win_rate'] <= 100)
        self.assertGreaterEqual(stats['profit_factor'], 0)

def run_tests():
    """Executa todos os testes"""
    # Criar test suite
    suite = unittest.TestSuite()
    
    # Adicionar testes
    suite.addTest(unittest.makeSuite(TestTechnicalAnalysis))
    suite.addTest(unittest.makeSuite(TestMarketAnalysis))
    suite.addTest(unittest.makeSuite(TestRiskManagement))
    suite.addTest(unittest.makeSuite(TestConfigValidation))
    suite.addTest(unittest.makeSuite(TestIntegration))
    
    # Executar testes
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Retornar estatísticas
    return {
        'tests_run': result.testsRun,
        'failures': len(result.failures),
        'errors': len(result.errors)
    }

if __name__ == "__main__":
    print("🧪 Executando testes da estratégia...")
    results = run_tests()
    
    print(f"\n📊 Resultados dos testes:")
    print(f"   Testes executados: {results['tests_run']}")
    print(f"   Falhas: {results['failures']}")
    print(f"   Erros: {results['errors']}")
    
    if results['failures'] == 0 and results['errors'] == 0:
        print("✅ Todos os testes passaram!")
    else:
        print("❌ Alguns testes falharam")