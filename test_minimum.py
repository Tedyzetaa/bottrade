#!/usr/bin/env python3
"""
TESTE DE VALOR MÍNIMO $1
"""
import sys
import os

sys.path.append('.')

def test_minimum_config():
    """Testa configurações de valor mínimo"""
    print("🧪 TESTANDO CONFIGURAÇÕES DE VALOR MÍNIMO $1")
    print("="*60)
    
    try:
        from core.config import TradingConfig
        config = TradingConfig()
        
        print(f"✅ Configuração carregada")
        print(f"   Capital inicial: ${config.INITIAL_CAPITAL}")
        print(f"   MAX_POSITION_SIZE_PERCENT: {config.MAX_POSITION_SIZE_PERCENT}%")
        print(f"   MAX_DAILY_LOSS_PERCENT: {config.MAX_DAILY_LOSS_PERCENT}%")
        print(f"   RISK_PER_TRADE_PERCENT: {config.RISK_PER_TRADE_PERCENT}%")
        
        symbol_info = config.get_symbol_info()
        print(f"   min_notional: ${symbol_info.get('min_notional', 0)}")
        
        # Verificar se atende ao mínimo de $1
        if config.INITIAL_CAPITAL >= 1.0:
            print("✅ Capital inicial >= $1.00")
        else:
            print(f"❌ Capital inicial ${config.INITIAL_CAPITAL} < $1.00")
            
        if symbol_info.get('min_notional', 0) <= 1.0:
            print("✅ min_notional <= $1.00")
        else:
            print(f"❌ min_notional ${symbol_info.get('min_notional', 0)} > $1.00")
            
    except Exception as e:
        print(f"❌ Erro no teste: {e}")
        import traceback
        traceback.print_exc()

def test_position_size():
    """Testa cálculo de tamanho de posição"""
    print("
🧪 TESTANDO CÁLCULO DE POSIÇÃO")
    print("="*60)
    
    try:
        from core.strategy_quant import QuantumDogeStrategy
        strategy = QuantumDogeStrategy()
        
        # Testar com diferentes preços
        test_prices = [0.01, 0.05, 0.10, 0.20, 0.50]
        
        for price in test_prices:
            # Calcular quantidade mínima para $1
            min_qty_for_1usd = 1.0 / price
            
            print(f"
💰 Preço DOGE: ${price:.3f}")
            print(f"   Quantidade mínima para $1: {min_qty_for_1usd:.2f} DOGE")
            print(f"   Valor de 100 DOGE: ${100 * price:.2f}")
            
            # Testar cálculo com capital de $1
            quantity = strategy.calculate_position_size(
                available_capital=1.0,
                current_price=price,
                atr=0.001
            )
            
            print(f"   Posição calculada: {quantity:.2f} DOGE")
            print(f"   Valor da posição: ${quantity * price:.2f}")
            
            if quantity * price >= 0.95:  # Permitir pequena margem
                print("   ✅ ATENDE ao mínimo de ~$1")
            else:
                print(f"   ❌ NÃO ATENDE ao mínimo: ${quantity * price:.2f} < $1")
                
    except Exception as e:
        print(f"❌ Erro no teste: {e}")
        import traceback
        traceback.print_exc()

def main():
    print("="*80)
    print("🧾 TESTE DE CONFIGURAÇÃO - VALOR MÍNIMO $1")
    print("="*80)
    
    test_minimum_config()
    test_position_size()
    
    print("
" + "="*80)
    print("📋 RESUMO:")
    print("   O sistema deve:")
    print("   1. Aceitar capital inicial de $1.00")
    print("   2. Permitir posições de pelo menos $1.00")
    print("   3. Ter min_notional de $1.00 ou menos")
    print("   4. Calcular posições que atendam ao mínimo de $1")
    print("="*80)

if __name__ == "__main__":
    main()
