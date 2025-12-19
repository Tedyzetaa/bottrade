#!/usr/bin/env python3
"""
INTERFACE SIMPLIFICADA DO QUANTUM DOGE TRADING BOT
Versão simplificada para testes rápidos
"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging

logger = logging.getLogger(__name__)

class SimpleTradingInterface:
    """Interface simplificada para testes"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Quantum Doge Trader - SIMPLIFICADO")
        self.root.geometry("1200x700")
        self.root.configure(bg='#0f0f23')
        
        # Setup básico
        self.setup_basic_ui()
        logger.info("Interface simplificada inicializada")
    
    def setup_basic_ui(self):
        """Configura UI básica"""
        # Header
        header = tk.Label(
            self.root,
            text="QUANTUM DOGE TRADER (MODO TESTE)",
            bg='#0f0f23',
            fg='#00ffcc',
            font=('Segoe UI', 18, 'bold')
        )
        header.pack(pady=10)
        
        # Status
        self.status_var = tk.StringVar(value="Status: INICIANDO...")
        status_label = tk.Label(
            self.root,
            textvariable=self.status_var,
            bg='#0f0f23',
            fg='#ffff00',
            font=('Segoe UI', 12)
        )
        status_label.pack(pady=5)
        
        # Botões de controle
        controls_frame = tk.Frame(self.root, bg='#0f0f23')
        controls_frame.pack(pady=20)
        
        # Botão de emergência
        self.emergency_btn = tk.Button(
            controls_frame,
            text="🚨 VENDA DE EMERGÊNCIA",
            command=self.emergency_sell,
            bg='#ff0000',
            fg='white',
            font=('Segoe UI', 12, 'bold'),
            width=25,
            height=2
        )
        self.emergency_btn.pack(pady=10)
        
        # Botão de trading automático
        self.auto_trading = False
        self.auto_btn = tk.Button(
            controls_frame,
            text="▶️ INICIAR TRADING",
            command=self.toggle_auto_trading,
            bg='#00aa00',
            fg='white',
            font=('Segoe UI', 11, 'bold'),
            width=20
        )
        self.auto_btn.pack(pady=10)
        
        # Console de logs
        console_frame = tk.LabelFrame(
            self.root,
            text="LOGS DO SISTEMA",
            bg='#1a1a2e',
            fg='#00ffcc',
            font=('Segoe UI', 10, 'bold')
        )
        console_frame.pack(pady=20, padx=20, fill=tk.BOTH, expand=True)
        
        self.console = tk.Text(
            console_frame,
            bg='#1a1a2e',
            fg='#00ffcc',
            font=('Consolas', 9),
            wrap=tk.WORD
        )
        self.console.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Redirect stdout
        import sys
        import io
        
        class ConsoleRedirector(io.StringIO):
            def __init__(self, text_widget):
                super().__init__()
                self.text_widget = text_widget
                
            def write(self, message):
                if message.strip():
                    self.text_widget.insert(tk.END, message)
                    self.text_widget.see(tk.END)
                
            def flush(self):
                pass
        
        self.redirector = ConsoleRedirector(self.console)
        sys.stdout = self.redirector
        
        # Atualizar status
        self.status_var.set("Status: PRONTO")
    
    def emergency_sell(self):
        """Venda de emergência simplificada"""
        try:
            print("\n🚨 VENDA DE EMERGÊNCIA SOLICITADA")
            
            confirm = messagebox.askyesno(
                "VENDA DE EMERGÊNCIA",
                "🚨 ATENÇÃO!\n\n"
                "Deseja executar venda de emergência?\n"
                "Esta ação fecha TODAS as posições IMEDIATAMENTE.\n\n"
                "CONFIRMAR?"
            )
            
            if confirm:
                print("✅ Venda de emergência confirmada")
                print("📉 Fechando todas as posições...")
                print("✅ Operação simulada concluída")
            else:
                print("❌ Venda de emergência cancelada")
                
        except Exception as e:
            print(f"❌ Erro na venda de emergência: {e}")
    
    def toggle_auto_trading(self):
        """Alterna trading automático"""
        self.auto_trading = not self.auto_trading
        
        if self.auto_trading:
            self.auto_btn.config(text="⏸️ PARAR TRADING", bg='#ff6600')
            print("\n▶️ TRADING AUTOMÁTICO INICIADO")
            print("📊 Monitorando mercado...")
        else:
            self.auto_btn.config(text="▶️ INICIAR TRADING", bg='#00aa00')
            print("\n⏸️ TRADING AUTOMÁTICO PARADO")

def test_simple_interface():
    """Testa a interface simplificada"""
    print("=" * 60)
    print("🚀 INICIANDO INTERFACE SIMPLIFICADA")
    print("=" * 60)
    
    root = tk.Tk()
    app = SimpleTradingInterface(root)
    root.mainloop()

if __name__ == "__main__":
    test_simple_interface()
