import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("Testando importações básicas...")

try:
    from core.config import TradingConfig
    print("✅ TradingConfig importado")
    
    config = TradingConfig()
    print(f"✅ Config criada: {config.SYMBOL}")
    
    # Testar importação da interface
    try:
        from interface.modern_interface import QuantumTradingInterface
        print("✅ QuantumTradingInterface importado")
    except ImportError as e:
        print(f"⚠️  Interface não importada: {e}")
        
except ImportError as e:
    print(f"❌ Erro: {e}")
    import traceback
    traceback.print_exc()