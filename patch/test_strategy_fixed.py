"""
Teste da estratégia Quantum Doge - Versão Corrigida
"""
import sys
import os

# Adiciona o diretório atual ao path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("🔍 Testando importações...")

# Primeiro teste o config
try:
    from core.config import config, TradingConfig
    print("✅ core.config importado com sucesso!")
    print(f"📊 Símbolo: {config.SYMBOL}")
    print(f"💰 Capital: ${config.INITIAL_CAPITAL}")
    print(f"🎯 Testnet: {config.TESTNET_MODE}")
except ImportError as e:
    print(f"❌ Erro ao importar core.config: {e}")
    sys.exit(1)

# Agora teste a estratégia
try:
    print("\n🔧 Testando QuantumDogeStrategy...")
    from core.strategy_quant import QuantumDogeStrategy
    
    # Teste de instanciação
    strategy = QuantumDogeStrategy()
    print("✅ Estratégia instanciada com sucesso!")
    
    # Teste métodos básicos
    print(f"🎯 Símbolo: {strategy.symbol}")
    print(f"📊 Configuração carregada: {type(strategy.config).__name__}")
    
    # Verifique alguns valores
    print(f"⚡ EMA Fast: {getattr(strategy.config, 'EMA_FAST', 'Não encontrado')}")
    print(f"📉 RSI Oversold: {getattr(strategy.config, 'RSI_OVERSOLD', 'Não encontrado')}")
    
    print("\n✅ Todos os testes básicos passaram!")
    
except Exception as e:
    print(f"\n❌ Erro durante o teste: {e}")
    import traceback
    traceback.print_exc()