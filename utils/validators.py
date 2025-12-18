"""
Módulo de validações avançadas para o sistema de trading.
Implementa validações quantitativas e de segurança.
"""

import re
import numpy as np
from typing import Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_DOWN, InvalidOperation
import hashlib
import hmac
import base64

class TradingValidators:
    """Validações para operações de trading quantitativo."""
    
    # Constantes de validação
    MIN_TRADE_AMOUNT = Decimal('10.0')  # Mínimo da Binance para DOGE
    MAX_PRICE_DECIMALS = 8
    MAX_QTY_DECIMALS = 2
    ALLOWED_TIMEFRAMES = ['1m', '5m', '15m', '30m', '1h', '4h', '1d']
    
    @staticmethod
    def validate_api_keys(api_key: str, api_secret: str) -> Tuple[bool, str]:
        """
        Valida formato e segurança das API keys.
        
        Args:
            api_key: Chave pública da API
            api_secret: Chave secreta da API
            
        Returns:
            Tuple[bool, str]: (valido, mensagem_erro)
        """
        if not api_key or not api_secret:
            return False, "API keys não podem estar vazias"
            
        # Valida formato da API key (Binance: 64 chars hex)
        if len(api_key) != 64 or not re.match(r'^[a-fA-F0-9]+$', api_key):
            return False, "API key inválida - formato incorreto"
            
        # Valida formato da secret key
        if len(api_secret) < 32:
            return False, "API secret muito curta"
            
        # Verifica se não são valores de exemplo
        forbidden_patterns = [
            'example', 'test', 'demo', 'placeholder',
            '123456', 'abcdef', '000000', 'xxxxxx'
        ]
        
        api_key_lower = api_key.lower()
        api_secret_lower = api_secret.lower()
        
        for pattern in forbidden_patterns:
            if pattern in api_key_lower or pattern in api_secret_lower:
                return False, f"API key contém padrão proibido: {pattern}"
                
        return True, "API keys válidas"
    
    @staticmethod
    def validate_trade_parameters(
        symbol: str,
        quantity: Decimal,
        price: Decimal,
        side: str,
        capital_available: Decimal
    ) -> Tuple[bool, str]:
        """
        Valida parâmetros de trade com regras quantitativas.
        
        Args:
            symbol: Par de trading (ex: DOGEUSDT)
            quantity: Quantidade a negociar
            price: Preço unitário
            side: 'BUY' ou 'SELL'
            capital_available: Capital disponível em USDT
            
        Returns:
            Tuple[bool, str]: (valido, mensagem_erro)
        """
        errors = []
        
        # Valida símbolo
        if not symbol or 'USDT' not in symbol:
            errors.append("Símbolo inválido. Deve conter USDT")
            
        # Valida side
        if side not in ['BUY', 'SELL']:
            errors.append(f"Side inválido: {side}. Use 'BUY' ou 'SELL'")
            
        # Valida quantidade
        try:
            if quantity < TradingValidators.MIN_TRADE_AMOUNT:
                errors.append(f"Quantidade mínima: {TradingValidators.MIN_TRADE_AMOUNT}")
                
            # Verifica casas decimais
            qty_str = str(quantity)
            if '.' in qty_str:
                decimals = len(qty_str.split('.')[1])
                if decimals > TradingValidators.MAX_QTY_DECIMALS:
                    errors.append(f"Máximo {TradingValidators.MAX_QTY_DECIMALS} casas decimais na quantidade")
                    
        except (InvalidOperation, TypeError):
            errors.append("Quantidade inválida")
            
        # Valida preço
        try:
            if price <= Decimal('0'):
                errors.append("Preço deve ser positivo")
                
            # Verifica casas decimais do preço
            price_str = str(price)
            if '.' in price_str:
                decimals = len(price_str.split('.')[1])
                if decimals > TradingValidators.MAX_PRICE_DECIMALS:
                    errors.append(f"Máximo {TradingValidators.MAX_PRICE_DECIMALS} casas decimais no preço")
                    
        except (InvalidOperation, TypeError):
            errors.append("Preço inválido")
            
        # Valida capital vs trade size (apenas para BUY)
        if side == 'BUY':
            try:
                trade_value = quantity * price
                max_allowed = capital_available * Decimal('0.7')  # 70% do capital
                
                if trade_value > max_allowed:
                    errors.append(f"Trade size ({trade_value:.2f}) excede 70% do capital disponível")
                    
            except (InvalidOperation, TypeError):
                errors.append("Erro ao calcular tamanho do trade")
                
        if errors:
            return False, " | ".join(errors)
            
        return True, "Parâmetros válidos"
    
    @staticmethod
    def validate_market_data(data: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Valida dados de mercado recebidos da API.
        
        Args:
            data: Dicionário com dados de mercado
            
        Returns:
            Tuple[bool, str]: (valido, mensagem_erro)
        """
        required_fields = ['open', 'high', 'low', 'close', 'volume', 'timestamp']
        
        for field in required_fields:
            if field not in data:
                return False, f"Campo obrigatório ausente: {field}"
                
        # Valida valores numéricos
        try:
            for field in ['open', 'high', 'low', 'close']:
                value = Decimal(str(data[field]))
                if value <= Decimal('0'):
                    return False, f"{field} deve ser positivo: {value}"
                    
            volume = Decimal(str(data['volume']))
            if volume < Decimal('0'):
                return False, f"Volume negativo: {volume}"
                
            # Valida timestamp
            timestamp = data['timestamp']
            if not isinstance(timestamp, (int, float)):
                return False, "Timestamp inválido"
                
            # Verifica se timestamp é razoável (não no futuro e não muito antigo)
            current_time = datetime.now().timestamp() * 1000
            if timestamp > current_time + 60000:  # 1 minuto no futuro
                return False, "Timestamp no futuro"
                
            if timestamp < current_time - 86400000 * 30:  # 30 dias atrás
                return False, "Timestamp muito antigo"
                
        except (ValueError, InvalidOperation, TypeError) as e:
            return False, f"Erro na validação numérica: {str(e)}"
            
        # Valida high >= low
        if Decimal(str(data['high'])) < Decimal(str(data['low'])):
            return False, "High menor que Low"
            
        # Valida close entre high e low
        close = Decimal(str(data['close']))
        high = Decimal(str(data['high']))
        low = Decimal(str(data['low']))
        
        if not (low <= close <= high):
            return False, "Close fora do range High-Low"
            
        return True, "Dados de mercado válidos"
    
    @staticmethod
    def validate_risk_parameters(
        stop_loss: Decimal,
        take_profit: Decimal,
        entry_price: Decimal,
        atr: Optional[Decimal] = None
    ) -> Tuple[bool, str]:
        """
        Valida parâmetros de risco com base em regras quantitativas.
        
        Args:
            stop_loss: Preço de stop loss
            take_profit: Preço de take profit
            entry_price: Preço de entrada
            atr: Average True Range atual (opcional)
            
        Returns:
            Tuple[bool, str]: (valido, mensagem_erro)
        """
        errors = []
        
        try:
            # Valida preços positivos
            if stop_loss <= Decimal('0'):
                errors.append("Stop loss deve ser positivo")
            if take_profit <= Decimal('0'):
                errors.append("Take profit deve ser positivo")
            if entry_price <= Decimal('0'):
                errors.append("Preço de entrada deve ser positivo")
                
            # Para compra: SL < Entry < TP
            if stop_loss >= entry_price:
                errors.append(f"Stop loss ({stop_loss}) deve ser menor que entrada ({entry_price}) para compra")
                
            if take_profit <= entry_price:
                errors.append(f"Take profit ({take_profit}) deve ser maior que entrada ({entry_price}) para compra")
                
            # Calcula ratios de risco
            risk = entry_price - stop_loss
            reward = take_profit - entry_price
            
            if risk <= Decimal('0'):
                errors.append("Risco deve ser positivo")
                
            # Risk/Reward mínimo 1:1.5
            risk_reward_ratio = reward / risk if risk > Decimal('0') else Decimal('0')
            if risk_reward_ratio < Decimal('1.5'):
                errors.append(f"Risk/Reward ratio muito baixo: {risk_reward_ratio:.2f}. Mínimo 1:1.5")
                
            # Valida com ATR se disponível
            if atr and atr > Decimal('0'):
                sl_distance = entry_price - stop_loss
                tp_distance = take_profit - entry_price
                
                # SL deve ser pelo menos 1.5x ATR
                if sl_distance < atr * Decimal('1.5'):
                    errors.append(f"Stop loss muito apertado: {sl_distance:.6f} < {atr * Decimal('1.5'):.6f}")
                    
                # TP deve ser pelo menos 2x ATR
                if tp_distance < atr * Decimal('2.0'):
                    errors.append(f"Take profit muito conservador: {tp_distance:.6f} < {atr * Decimal('2.0'):.6f}")
                    
                # Máximo 5x ATR para TP
                if tp_distance > atr * Decimal('5.0'):
                    errors.append(f"Take profit muito agressivo: {tp_distance:.6f} > {atr * Decimal('5.0'):.6f}")
                    
        except (InvalidOperation, TypeError, ZeroDivisionError) as e:
            errors.append(f"Erro no cálculo de risco: {str(e)}")
            
        if errors:
            return False, " | ".join(errors)
            
        return True, "Parâmetros de risco válidos"
    
    @staticmethod
    def validate_strategy_parameters(params: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Valida parâmetros da estratégia de trading.
        
        Args:
            params: Dicionário com parâmetros da estratégia
            
        Returns:
            Tuple[bool, str]: (valido, mensagem_erro)
        """
        required_params = [
            'timeframe', 'ema_fast', 'ema_slow', 'rsi_period',
            'rsi_oversold', 'rsi_overbought', 'min_signal_score'
        ]
        
        errors = []
        
        # Verifica parâmetros obrigatórios
        for param in required_params:
            if param not in params:
                errors.append(f"Parâmetro obrigatório ausente: {param}")
                
        if errors:
            return False, " | ".join(errors)
            
        # Valida timeframe
        if params['timeframe'] not in TradingValidators.ALLOWED_TIMEFRAMES:
            errors.append(f"Timeframe inválido: {params['timeframe']}")
            
        # Valida EMAs
        if params['ema_fast'] >= params['ema_slow']:
            errors.append(f"EMA fast ({params['ema_fast']}) deve ser menor que EMA slow ({params['ema_slow']})")
            
        if params['ema_fast'] < 3 or params['ema_fast'] > 50:
            errors.append(f"EMA fast ({params['ema_fast']}) fora do range 3-50")
            
        if params['ema_slow'] < 10 or params['ema_slow'] > 200:
            errors.append(f"EMA slow ({params['ema_slow']}) fora do range 10-200")
            
        # Valida RSI
        if params['rsi_period'] < 5 or params['rsi_period'] > 30:
            errors.append(f"RSI period ({params['rsi_period']}) fora do range 5-30")
            
        if params['rsi_oversold'] >= params['rsi_overbought']:
            errors.append(f"RSI oversold ({params['rsi_oversold']}) deve ser menor que overbought ({params['rsi_overbought']})")
            
        if params['rsi_oversold'] < 10 or params['rsi_oversold'] > 40:
            errors.append(f"RSI oversold ({params['rsi_oversold']}) fora do range 10-40")
            
        if params['rsi_overbought'] < 60 or params['rsi_overbought'] > 90:
            errors.append(f"RSI overbought ({params['rsi_overbought']}) fora do range 60-90")
            
        # Valida score mínimo
        if params['min_signal_score'] < Decimal('0.5') or params['min_signal_score'] > Decimal('0.9'):
            errors.append(f"Score mínimo ({params['min_signal_score']}) fora do range 0.5-0.9")
            
        if errors:
            return False, " | ".join(errors)
            
        return True, "Parâmetros da estratégia válidos"
    
    @staticmethod
    def calculate_position_size(
        capital: Decimal,
        entry_price: Decimal,
        stop_loss: Decimal,
        risk_per_trade: Decimal = Decimal('0.02')  # 2% por trade
    ) -> Tuple[Decimal, str]:
        """
        Calcula tamanho da posição usando Kelly Criterion modificada.
        
        Args:
            capital: Capital total disponível
            entry_price: Preço de entrada
            stop_loss: Preço de stop loss
            risk_per_trade: Percentual de risco por trade (padrão 2%)
            
        Returns:
            Tuple[Decimal, str]: (quantidade, mensagem)
        """
        try:
            # Calcula risco absoluto
            risk_amount = capital * risk_per_trade
            
            # Calcula distância do stop loss
            risk_per_share = entry_price - stop_loss
            
            if risk_per_share <= Decimal('0'):
                return Decimal('0'), "Stop loss inválido (>= preço de entrada)"
                
            # Calcula quantidade base
            quantity = risk_amount / risk_per_share
            
            # Aplica Kelly Criterion modificada (fraction = 0.5)
            kelly_fraction = Decimal('0.5')
            quantity = quantity * kelly_fraction
            
            # Limita a 70% do capital
            max_trade_value = capital * Decimal('0.7')
            max_quantity = max_trade_value / entry_price
            
            quantity = min(quantity, max_quantity)
            
            # Arredonda para quantidade mínima da exchange
            quantity = max(quantity, TradingValidators.MIN_TRADE_AMOUNT)
            
            # Arredonda para casas decimais permitidas
            quantity = quantity.quantize(
                Decimal('1.' + '0' * TradingValidators.MAX_QTY_DECIMALS),
                rounding=ROUND_DOWN
            )
            
            # Valida se tem capital suficiente
            trade_value = quantity * entry_price
            if trade_value > capital:
                return Decimal('0'), "Capital insuficiente para o trade"
                
            return quantity, "Position size calculado com sucesso"
            
        except (InvalidOperation, TypeError, ZeroDivisionError) as e:
            return Decimal('0'), f"Erro no cálculo: {str(e)}"
    
    @staticmethod
    def validate_timestamp_freshness(
        timestamp: int,
        max_age_ms: int = 60000  # 1 minuto
    ) -> bool:
        """
        Valida se timestamp está fresco.
        
        Args:
            timestamp: Timestamp em milissegundos
            max_age_ms: Idade máxima permitida em ms
            
        Returns:
            bool: True se timestamp está fresco
        """
        current_time = datetime.now().timestamp() * 1000
        age = current_time - timestamp
        return age <= max_age_ms
    
    @staticmethod
    def sanitize_input(input_str: str, max_length: int = 100) -> str:
        """
        Sanitiza input do usuário para prevenir injection.
        
        Args:
            input_str: String de input
            max_length: Comprimento máximo
            
        Returns:
            str: String sanitizada
        """
        if not input_str:
            return ""
            
        # Remove caracteres perigosos
        sanitized = re.sub(r'[<>"\'\`;\\]', '', input_str)
        
        # Limita comprimento
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
            
        return sanitized.strip()


class SignatureValidator:
    """Validador de assinaturas para comunicação segura."""
    
    @staticmethod
    def generate_signature(api_secret: str, payload: str) -> str:
        """
        Gera assinatura HMAC-SHA256.
        
        Args:
            api_secret: Secret key da API
            payload: String para assinar
            
        Returns:
            str: Assinatura em base64
        """
        try:
            signature = hmac.new(
                api_secret.encode('utf-8'),
                payload.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            return signature
        except Exception as e:
            raise ValueError(f"Erro ao gerar assinatura: {str(e)}")
    
    @staticmethod
    def validate_signature(
        api_secret: str,
        payload: str,
        received_signature: str
    ) -> bool:
        """
        Valida assinatura recebida.
        
        Args:
            api_secret: Secret key da API
            payload: Payload original
            received_signature: Assinatura recebida
            
        Returns:
            bool: True se assinatura é válida
        """
        try:
            expected_signature = SignatureValidator.generate_signature(
                api_secret, payload
            )
            return hmac.compare_digest(expected_signature, received_signature)
        except Exception:
            return False


# Singleton para acesso global
validators = TradingValidators()