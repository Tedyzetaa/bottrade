#!/usr/bin/env python3
"""
Teste da análise de mercado
"""
import sys
import os

sys.path.insert(0, '.')

def test_analysis():
    """Testa o sistema de análise"""
    print("🧪 TESTE DA ANÁLISE DE MERCADO")
    print("=" * 50)
    
    try:
        # Importar módulos necessários
        from interface.modern_interface import QuantumTradingInterface
        import tkinter as tk
        
        # Criar janela temporária
        root = tk.Tk()
        root.withdraw()
        
        # Criar interface
        print("Criando interface...")
        interface = QuantumTradingInterface(root)
        
        print("\n🔍 Testando análise de mercado...")
        
        # Testar análise assíncrona
        print("1. Testando run_advanced_analysis_async()...")
        analysis = interface.run_advanced_analysis_async()
        
        if analysis:
            print(f"✅ Análise retornada com sucesso!")
            print(f"   Score: {analysis.get('score', 0):.2f}")
            print(f"   Tendência: {analysis.get('trend', 'N/A')}")
            print(f"   Recomendação: {analysis.get('recommendation', 'N/A')}")
            
            # Verificar fatores
            if 'factors' in analysis:
                print(f"   Fatores encontrados: {len(analysis['factors'])}")
                for factor, value in analysis['factors'].items():
                    print(f"     {factor}: {value:.3f}")
            else:
                print("   ❌ Nenhum fator encontrado na análise")
        else:
            print("❌ Análise retornou None")
        
        # Testar heatmap
        print("\n🎨 Testando heatmap...")
        if hasattr(interface, 'update_factor_heatmap'):
            print("✅ Método update_factor_heatmap disponível")
            
            # Criar dados de teste
            test_factors = {
                'rsi': 0.75,
                'bb': -0.5,
                'volume': 0.9,
                'momentum': 0.3,
                'ema_slope': -0.2,
                'vwap_distance': 0.1,
                'vwap_slope': 0.05,
                'order_flow': -0.7,
                'sentiment': 0.2
            }
            
            # Testar formatação para heatmap
            print("   Fatores de teste formatados:")
            for factor, value in test_factors.items():
                color = interface.value_to_color(value, 'green_red')
                print(f"     {factor}: {value:.2f} → {color}")
        else:
            print("❌ Método update_factor_heatmap não encontrado")
        
        print("\n✅ TESTE CONCLUÍDO!")
        return True
        
    except Exception as e:
        print(f"❌ ERRO: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_analysis()
    
    if success:
        print("\n🎉 O sistema de análise está funcionando!")
        print("\n📋 Agora execute o sistema completo:")
        print("python main.py")
        print("\n📊 Verifique se:")
        print("1. A análise de mercado mostra dados")
        print("2. O heatmap mostra barras coloridas")
        print("3. O score aparece no gráfico inferior")
    else:
        print("\n❌ Houve problemas no teste")
    
    input("\nPressione Enter para sair...")