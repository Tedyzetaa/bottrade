import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from core.strategy_quant import QuantumDogeStrategy
    print("✅ QuantumDogeStrategy importada com sucesso!")
    
    # Tente instanciar
    strategy = QuantumDogeStrategy()
    print("✅ QuantumDogeStrategy instanciada com sucesso!")
    
except Exception as e:
    print(f"❌ Erro: {e}")
    import traceback
    traceback.print_exc()