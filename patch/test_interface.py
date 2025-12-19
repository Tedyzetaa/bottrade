#!/usr/bin/env python3
"""
Teste rápido da interface gráfica
"""
import tkinter as tk
import sys
import os

# Configurar encoding
if sys.platform == "win32":
    os.environ['PYTHONIOENCODING'] = 'utf-8'

# Adicionar path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from interface.modern_interface import QuantumTradingInterface
    
    print("🚀 TESTANDO INTERFACE GRÁFICA")
    print("=" * 50)
    
    # Criar janela
    root = tk.Tk()
    root.title("Teste Interface - Quantum Doge Trader")
    
    # Criar interface
    print("📦 Inicializando QuantumTradingInterface...")
    app = QuantumTradingInterface(root)
    
    print("✅ Interface criada com sucesso!")
    print("\n📋 TESTES DISPONÍVEIS:")
    print("1. Verifique se a janela principal abriu")
    print("2. Verifique se há gráficos (candlestick + score)")
    print("3. Teste botões:")
    print("   • VENDA DE EMERGENCIA")
    print("   • INICIAR TRADING AUTOMATICO")
    print("   • OTIMIZAR FATORES")
    print("4. Verifique console de logs (painel direito)")
    print("5. Verifique métricas de portfólio")
    
    # Configurar fechamento
    def on_closing():
        print("\n🔌 Fechando teste...")
        root.destroy()
        sys.exit(0)
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    print("\n🖥️ Interface pronta para uso!")
    print("=" * 50)
    
    # Iniciar loop principal
    root.mainloop()
    
except Exception as e:
    print(f"❌ ERRO: {e}")
    import traceback
    traceback.print_exc()
    input("\nPressione Enter para sair...")