"""
FUNÇÕES AUXILIARES - Utilitários gerais para o sistema
"""
import os
import sys
import json
import time
import hashlib
import random
import string
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
import pandas as pd
import numpy as np
from decimal import Decimal, ROUND_DOWN, ROUND_UP
import logging

logger = logging.getLogger(__name__)

def format_currency(value: float, symbol: str = '$', decimals: int = 6) -> str:
    """Formata valor como moeda"""
    if value is None:
        return f"{symbol}---"
    
    if abs(value) >= 1000:
        return f"{symbol}{value:,.2f}"
    elif abs(value) >= 1:
        return f"{symbol}{value:.4f}"
    else:
        return f"{symbol}{value:.{decimals}f}"

def format_percentage(value: float, decimals: int = 2) -> str:
    """Formata valor como porcentagem"""
    if value is None:
        return "---%"
    
    sign = '+' if value > 0 else ''
    return f"{sign}{value:.{decimals}f}%"

def format_quantity(quantity: float, symbol: str = '') -> str:
    """Formata quantidade"""
    if quantity is None:
        return f"--- {symbol}"
    
    if quantity >= 1000:
        return f"{quantity:,.0f} {symbol}"
    elif quantity >= 1:
        return f"{quantity:.2f} {symbol}"
    else:
        return f"{quantity:.6f} {symbol}"

def calculate_pnl(entry_price: float, exit_price: float, 
                 quantity: float, fee_rate: float = 0.001) -> Dict[str, float]:
    """
    Calcula P&L incluindo taxas
    
    Args:
        entry_price: Preço de entrada
        exit_price: Preço de saída
        quantity: Quantidade
        fee_rate: Taxa por trade (default 0.1%)
    
    Returns:
        Dict com pnl_bruto, taxas, pnl_liquido, percentual
    """
    try:
        # Valor total
        entry_value = entry_price * quantity
        exit_value = exit_price * quantity
        
        # Taxas
        entry_fee = entry_value * fee_rate
        exit_fee = exit_value * fee_rate
        total_fees = entry_fee + exit_fee
        
        # P&L
        gross_pnl = exit_value - entry_value
        net_pnl = gross_pnl - total_fees
        
        # Percentual
        if entry_value > 0:
            pnl_percent = (net_pnl / entry_value) * 100
        else:
            pnl_percent = 0.0
        
        return {
            'gross_pnl': gross_pnl,
            'entry_fee': entry_fee,
            'exit_fee': exit_fee,
            'total_fees': total_fees,
            'net_pnl': net_pnl,
            'pnl_percent': pnl_percent,
            'entry_value': entry_value,
            'exit_value': exit_value
        }
        
    except Exception as e:
        logger.error(f"❌ Erro ao calcular P&L: {e}")
        return {
            'gross_pnl': 0.0,
            'entry_fee': 0.0,
            'exit_fee': 0.0,
            'total_fees': 0.0,
            'net_pnl': 0.0,
            'pnl_percent': 0.0,
            'entry_value': 0.0,
            'exit_value': 0.0
        }

def calculate_risk_reward_ratio(entry_price: float, stop_loss: float, 
                               take_profit: float) -> float:
    """Calcula razão risco/recompensa"""
    try:
        risk = abs(entry_price - stop_loss)
        reward = abs(take_profit - entry_price)
        
        if risk > 0:
            return reward / risk
        else:
            return 0.0
    except:
        return 0.0

def adjust_to_tick_size(value: float, tick_size: float) -> float:
    """Ajusta valor para o tick size"""
    try:
        tick_dec = Decimal(str(tick_size))
        value_dec = Decimal(str(value))
        
        # Arredondar para múltiplo do tick size
        adjusted = (value_dec / tick_dec).quantize(Decimal('1.'), rounding=ROUND_DOWN) * tick_dec
        
        return float(adjusted)
    except:
        return value

def adjust_to_lot_size(quantity: float, lot_size: float) -> float:
    """Ajusta quantidade para o lot size"""
    try:
        lot_dec = Decimal(str(lot_size))
        qty_dec = Decimal(str(quantity))
        
        # Arredondar para múltiplo do lot size
        adjusted = (qty_dec / lot_dec).quantize(Decimal('1.'), rounding=ROUND_DOWN) * lot_dec
        
        return float(adjusted)
    except:
        return quantity

def generate_order_id(prefix: str = '') -> str:
    """Gera ID único para ordem"""
    timestamp = int(time.time() * 1000)
    random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    
    if prefix:
        return f"{prefix}_{timestamp}_{random_str}"
    else:
        return f"ORD_{timestamp}_{random_str}"

def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Divisão segura (evita divisão por zero)"""
    if denominator == 0:
        return default
    return numerator / denominator

def normalize(value: float, min_val: float, max_val: float) -> float:
    """Normaliza valor para escala 0-1"""
    if max_val == min_val:
        return 0.5
    return (value - min_val) / (max_val - min_val)

def denormalize(normalized: float, min_val: float, max_val: float) -> float:
    """Desnormaliza valor de escala 0-1"""
    return min_val + (normalized * (max_val - min_val))

def calculate_compound_return(returns: List[float]) -> float:
    """Calcula retorno composto"""
    if not returns:
        return 0.0
    
    compound = 1.0
    for ret in returns:
        compound *= (1 + ret/100)
    
    return (compound - 1) * 100

def calculate_sharpe_ratio(returns: List[float], risk_free_rate: float = 0.02) -> float:
    """Calcula Sharpe Ratio"""
    if not returns or len(returns) < 2:
        return 0.0
    
    returns_array = np.array(returns)
    excess_returns = returns_array - (risk_free_rate / 252)  # Taxa diária
    
    if returns_array.std() == 0:
        return 0.0
    
    sharpe = np.sqrt(252) * excess_returns.mean() / returns_array.std()
    return sharpe

def calculate_max_drawdown(values: List[float]) -> float:
    """Calcula maximum drawdown"""
    if not values:
        return 0.0
    
    peak = values[0]
    max_dd = 0.0
    
    for value in values:
        if value > peak:
            peak = value
        
        dd = (peak - value) / peak * 100
        if dd > max_dd:
            max_dd = dd
    
    return max_dd

def calculate_win_rate(trades: List[Dict]) -> Dict[str, float]:
    """Calcula estatísticas de win rate"""
    if not trades:
        return {'win_rate': 0.0, 'avg_win': 0.0, 'avg_loss': 0.0, 'profit_factor': 0.0}
    
    wins = []
    losses = []
    
    for trade in trades:
        pnl = trade.get('pnl', 0)
        if pnl > 0:
            wins.append(pnl)
        elif pnl < 0:
            losses.append(abs(pnl))
    
    win_rate = len(wins) / len(trades) * 100 if trades else 0.0
    avg_win = np.mean(wins) if wins else 0.0
    avg_loss = np.mean(losses) if losses else 0.0
    
    total_profit = sum(wins) if wins else 0.0
    total_loss = sum(losses) if losses else 0.0
    
    profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')
    
    return {
        'win_rate': win_rate,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': profit_factor,
        'total_trades': len(trades),
        'winning_trades': len(wins),
        'losing_trades': len(losses),
        'total_profit': total_profit,
        'total_loss': total_loss
    }

def format_timestamp(timestamp: Union[int, float, datetime], 
                    format_str: str = '%Y-%m-%d %H:%M:%S') -> str:
    """Formata timestamp para string"""
    if isinstance(timestamp, datetime):
        return timestamp.strftime(format_str)
    elif isinstance(timestamp, (int, float)):
        if timestamp > 1e12:  # Milissegundos
            timestamp = timestamp / 1000
        return datetime.fromtimestamp(timestamp).strftime(format_str)
    else:
        return str(timestamp)

def parse_timestamp(timestamp_str: str, 
                   format_str: str = '%Y-%m-%d %H:%M:%S') -> datetime:
    """Converte string para datetime"""
    try:
        return datetime.strptime(timestamp_str, format_str)
    except:
        return datetime.now()

def time_ago(timestamp: datetime) -> str:
    """Retorna tempo relativo (ex: "há 2 minutos")"""
    now = datetime.now()
    diff = now - timestamp
    
    if diff.days > 365:
        years = diff.days // 365
        return f"há {years} ano{'s' if years > 1 else ''}"
    elif diff.days > 30:
        months = diff.days // 30
        return f"há {months} mês{'es' if months > 1 else ''}"
    elif diff.days > 0:
        return f"há {diff.days} dia{'s' if diff.days > 1 else ''}"
    elif diff.seconds > 3600:
        hours = diff.seconds // 3600
        return f"há {hours} hora{'s' if hours > 1 else ''}"
    elif diff.seconds > 60:
        minutes = diff.seconds // 60
        return f"há {minutes} minuto{'s' if minutes > 1 else ''}"
    else:
        return "agora mesmo"

def create_dataframe_from_dict(data: Dict, index_key: str = None) -> pd.DataFrame:
    """Cria DataFrame a partir de dicionário"""
    try:
        df = pd.DataFrame(data)
        
        if index_key and index_key in df.columns:
            df.set_index(index_key, inplace=True)
        
        return df
    except Exception as e:
        logger.error(f"❌ Erro ao criar DataFrame: {e}")
        return pd.DataFrame()

def save_to_json(data: Any, filename: str, indent: int = 2):
    """Salva dados em arquivo JSON"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=indent, default=str)
        logger.debug(f"💾 Dados salvos em {filename}")
    except Exception as e:
        logger.error(f"❌ Erro ao salvar JSON: {e}")

def load_from_json(filename: str) -> Any:
    """Carrega dados de arquivo JSON"""
    try:
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            logger.warning(f"⚠️ Arquivo {filename} não encontrado")
            return {}
    except Exception as e:
        logger.error(f"❌ Erro ao carregar JSON: {e}")
        return {}

def validate_config(config: Dict) -> List[str]:
    """Valida configuração e retorna lista de erros"""
    errors = []
    
    required_fields = ['BINANCE_API_KEY', 'BINANCE_SECRET_KEY']
    
    for field in required_fields:
        if field not in config or not config[field]:
            errors.append(f"Campo obrigatório faltando: {field}")
    
    if 'INITIAL_CAPITAL' in config:
        capital = config['INITIAL_CAPITAL']
        if not isinstance(capital, (int, float)) or capital <= 0:
            errors.append("Capital inicial deve ser um número positivo")
    
    if 'MAX_POSITION_PERCENT' in config:
        percent = config['MAX_POSITION_PERCENT']
        if not isinstance(percent, (int, float)) or percent <= 0 or percent > 1:
            errors.append("Percentual de posição deve estar entre 0 e 1")
    
    return errors

def generate_report(trades: List[Dict], initial_capital: float) -> Dict:
    """Gera relatório de performance"""
    if not trades:
        return {
            'total_trades': 0,
            'win_rate': 0.0,
            'total_pnl': 0.0,
            'total_fees': 0.0,
            'net_pnl': 0.0,
            'roi': 0.0,
            'sharpe_ratio': 0.0,
            'max_drawdown': 0.0,
            'profit_factor': 0.0
        }
    
    # Estatísticas básicas
    stats = calculate_win_rate(trades)
    
    # P&L total
    total_pnl = sum(t.get('pnl', 0) for t in trades)
    total_fees = sum(t.get('fees', 0) for t in trades if 'fees' in t)
    net_pnl = total_pnl - total_fees
    
    # ROI
    if initial_capital > 0:
        roi = (net_pnl / initial_capital) * 100
    else:
        roi = 0.0
    
    # Sharpe Ratio (simplificado)
    returns = [t.get('pnl_percent', 0) for t in trades if 'pnl_percent' in t]
    sharpe = calculate_sharpe_ratio(returns) if returns else 0.0
    
    # Maximum Drawdown
    cumulative_values = []
    cumulative = initial_capital
    
    for trade in trades:
        cumulative += trade.get('pnl', 0)
        cumulative_values.append(cumulative)
    
    max_dd = calculate_max_drawdown(cumulative_values)
    
    return {
        'total_trades': len(trades),
        'winning_trades': stats['winning_trades'],
        'losing_trades': stats['losing_trades'],
        'win_rate': stats['win_rate'],
        'avg_win': stats['avg_win'],
        'avg_loss': stats['avg_loss'],
        'total_profit': stats['total_profit'],
        'total_loss': stats['total_loss'],
        'profit_factor': stats['profit_factor'],
        'total_pnl': total_pnl,
        'total_fees': total_fees,
        'net_pnl': net_pnl,
        'roi': roi,
        'sharpe_ratio': sharpe,
        'max_drawdown': max_dd,
        'initial_capital': initial_capital,
        'final_capital': initial_capital + net_pnl
    }

def format_report(report: Dict) -> str:
    """Formata relatório para exibição"""
    lines = [
        "=" * 50,
        "📊 RELATÓRIO DE PERFORMANCE",
        "=" * 50,
        f"📈 Total de Trades: {report['total_trades']}",
        f"✅ Trades Vencedores: {report['winning_trades']}",
        f"❌ Trades Perdedores: {report['losing_trades']}",
        f"🎯 Win Rate: {report['win_rate']:.1f}%",
        f"💰 Lucro Total: ${report['total_profit']:.4f}",
        f"📉 Prejuízo Total: ${report['total_loss']:.4f}",
        f"📊 Fator de Lucro: {report['profit_factor']:.2f}",
        f"📈 P&L Bruto: ${report['total_pnl']:.4f}",
        f"💸 Taxas Totais: ${report['total_fees']:.4f}",
        f"📈 P&L Líquido: ${report['net_pnl']:.4f}",
        f"📊 ROI: {report['roi']:.2f}%",
        f"⚡ Sharpe Ratio: {report['sharpe_ratio']:.2f}",
        f"📉 Max Drawdown: {report['max_drawdown']:.2f}%",
        f"💰 Capital Inicial: ${report['initial_capital']:.2f}",
        f"💰 Capital Final: ${report['final_capital']:.2f}",
        "=" * 50
    ]
    
    return "\n".join(lines)

def retry_on_failure(func, max_retries: int = 3, delay: float = 1.0, 
                    exceptions: tuple = (Exception,)):
    """
    Decorador para retry em caso de falha
    
    Args:
        func: Função a ser executada
        max_retries: Número máximo de tentativas
        delay: Delay entre tentativas (segundos)
        exceptions: Exceções que devem triggerar retry
    """
    def wrapper(*args, **kwargs):
        last_exception = None
        
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except exceptions as e:
                last_exception = e
                logger.warning(f"⚠️ Tentativa {attempt + 1}/{max_retries} falhou: {e}")
                
                if attempt < max_retries - 1:
                    time.sleep(delay * (attempt + 1))  # Backoff exponencial
        
        raise last_exception
    
    return wrapper

@retry_on_failure
def safe_api_call(func, *args, **kwargs):
    """Wrapper seguro para chamadas de API"""
    return func(*args, **kwargs)

class PerformanceTimer:
    """Classe para medição de performance"""
    
    def __init__(self, name: str = "Operation"):
        self.name = name
        self.start_time = None
        self.end_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = time.time()
        elapsed = self.end_time - self.start_time
        
        if elapsed > 1.0:
            logger.debug(f"⏱️ {self.name} levou {elapsed:.2f} segundos")
        elif elapsed > 0.1:
            logger.debug(f"⏱️ {self.name} levou {elapsed*1000:.0f} ms")
        else:
            logger.debug(f"⏱️ {self.name} levou {elapsed*1000:.1f} ms")
    
    def elapsed(self) -> float:
        """Retorna tempo decorrido"""
        if self.start_time is None:
            return 0.0
        
        if self.end_time is None:
            return time.time() - self.start_time
        else:
            return self.end_time - self.start_time

def measure_performance(func):
    """Decorador para medir performance de função"""
    def wrapper(*args, **kwargs):
        timer = PerformanceTimer(func.__name__)
        
        with timer:
            result = func(*args, **kwargs)
        
        return result
    return wrapper

if __name__ == "__main__":
    # Exemplos de uso
    print(format_currency(1234.5678))
    print(format_percentage(5.6789))
    print(format_quantity(12345.6789, "DOGE"))
    
    pnl = calculate_pnl(100, 105, 10)
    print(f"P&L: ${pnl['net_pnl']:.2f} ({pnl['pnl_percent']:.2f}%)")
    
    # Teste de relatório
    trades = [
        {'pnl': 50, 'pnl_percent': 5.0, 'fees': 1.0},
        {'pnl': -20, 'pnl_percent': -2.0, 'fees': 0.5},
        {'pnl': 30, 'pnl_percent': 3.0, 'fees': 0.8}
    ]
    
    report = generate_report(trades, 1000)
    print(format_report(report))