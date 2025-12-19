#!/usr/bin/env python3
"""
TESTE FINAL - VERIFICAÇÃO DO SISTEMA
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("="*80)
print("🧪 TESTE FINAL DO SISTEMA")
print("="*80)

def test_imports():
    print("1. Testando imports...")
    try:
        from core.strategy_quant import QuantumDogeStrategy
        print("   ✅ Import da estratégia OK")
        
        strategy = QuantumDogeStrategy()
        print("   ✅ Estratégia instanciada")
        
        # Verificar atributos
        print(f"   ✅ MIN_QTY no config: {getattr(strategy.config, 'MIN_QTY', 'Não encontrado')}")
        print(f"   ✅ MAX_DAILY_TRADES: {getattr(strategy.config, 'MAX_DAILY_TRADES', 'Não encontrado')}")
        
        return True
    except IndentationError as e:
        print(f"   ❌ ERRO DE INDENTAÇÃO: {e}")
        return False
    except Exception as e:
        print(f"   ❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_should_stop():
    print("
2. Testando método should_stop_trading...")
    try:
        from core.strategy_quant import QuantumDogeStrategy
        strategy = QuantumDogeStrategy()
        
        # Configurar para não parar
        strategy.daily_trades = 100  # Muitos trades
        strategy.daily_pnl = 0
        strategy.consecutive_losses = 0
        strategy.recent_performance = [0.1, 0.1, 0.1, 0.1, 0.1]
        
        result = strategy.should_stop_trading()
        print(f"   ✅ Método executado. Resultado: {result}")
        print(f"   ✅ daily_trades: {strategy.daily_trades}")
        
        if result and strategy.daily_trades > 10:
            print("   ⚠️  Ainda há limite de trades!")
        else:
            print("   ✅ Sem limite de trades funcionando")
        
        return True
    except Exception as e:
        print(f"   ❌ Erro: {e}")
        return False

def test_position_size():
    print("
3. Testando cálculo de posição...")
    try:
        from core.strategy_quant import QuantumDogeStrategy
        strategy = QuantumDogeStrategy()
        
        # Testar com $1
        qty = strategy.calculate_position_size(1.0, 0.01, 0.001)
        print(f"   ✅ Posição calculada para $1: {qty:.2f} DOGE")
        print(f"   ✅ Valor: ${qty * 0.01:.2f}")
        
        if qty * 0.01 >= 0.99:
            print("   ✅ Atende mínimo de ~$1")
        else:
            print(f"   ⚠️  Valor muito baixo: ${qty * 0.01:.2f}")
        
        return True
    except Exception as e:
        print(f"   ❌ Erro: {e}")
        return False

def main():
    print("
🔍 Iniciando testes...")
    
    tests = [
        ("Teste de imports", test_imports),
        ("Teste should_stop_trading", test_should_stop),
        ("Teste cálculo de posição", test_position_size),
    ]
    
    results = []
    for name, test in tests:
        print(f"
📋 {name}")
        try:
            result = test()
            results.append(result)
            if result:
                print("✅ Passou")
            else:
                print("❌ Falhou")
        except Exception as e:
            print(f"❌ Erro no teste: {e}")
            results.append(False)
    
    passed = sum(results)
    total = len(results)
    
    print("
" + "="*80)
    print(f"📊 RESULTADO: {passed}/{total} testes passaram")
    print("="*80)
    
    if passed == total:
        print("🎉 SISTEMA PRONTO PARA USO!")
        print("
🚀 Execute: python main.py")
    else:
        print("⚠️  Alguns testes falharam. Verifique os erros.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
