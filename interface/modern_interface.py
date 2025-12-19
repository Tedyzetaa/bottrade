"""
INTERFACE MODERNA DE TRADING - Interface gráfica principal
"""
import asyncio
import io
import json
import logging
import os
import queue
import sys
import threading
import time
import tkinter as tk
import warnings
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from tkinter import ttk, messagebox

# Ignorar warnings comuns de layout do matplotlib e outros
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=RuntimeWarning)

# Configurar matplotlib para evitar warnings de layout e garantir backend correto
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

matplotlib.use('TkAgg')
matplotlib.rcParams['figure.autolayout'] = True

# Importações CORRIGIDAS - usando caminhos relativos corretos
from core.config import TradingConfig
from core.binance_client import BinanceClient
from core.trading_engine import TradingEngine
from data.data_fetcher import DataFetcher
from data.technical_analysis import TechnicalAnalyzer
from data.market_analyzer import MarketAnalyzer
from data.advanced_factors import AdvancedMarketFactors
from core.factor_optimizer import FactorOptimizer

logger = logging.getLogger(__name__)

class ConsoleRedirector(io.StringIO):
    """Redireciona stdout para o console da interface"""
    def __init__(self, text_widget, log_queue):
        super().__init__()
        self.text_widget = text_widget
        self.log_queue = log_queue
        
    def write(self, message):
        if message.strip():
            self.log_queue.put(('log', message))
        
    def flush(self):
        pass

class AsyncioThread(threading.Thread):
    """Thread para gerenciar um loop de eventos asyncio dedicado."""
    def __init__(self):
        super().__init__(daemon=True)
        self.loop = asyncio.new_event_loop()

    def run(self):
        """Executa o loop de eventos."""
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def run_coroutine(self, coro):
        """Executa uma corrotina de forma segura na thread do loop."""
        return asyncio.run_coroutine_threadsafe(coro, self.loop)

    def stop(self):
        """Para o loop de eventos de forma segura."""
        # Submete uma chamada para parar o loop
        self.loop.call_soon_threadsafe(self.loop.stop)
        # Espera a thread terminar
        self.join(timeout=5)


class TradingThread(threading.Thread):
    """Thread separada para operações de trading"""
    def __init__(self, trading_engine, update_queue, client):
        super().__init__(daemon=True)  # Daemon para fechar com o programa
        self.trading_engine = trading_engine
        self.update_queue = update_queue
        self.client = client
        self.running = False
        self.loop = None
        
    def run(self):
        """Executa o loop de trading em uma thread separada"""
        self.running = True
        self.update_queue.put(('status', 'Thread de trading iniciada'))
        
        # Criar novo loop de eventos para esta thread
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        try:
            # Iniciar motor de trading de forma assíncrona
            self.loop.run_until_complete(self.trading_engine.start())
            
            # Executar loop principal do trading engine
            while self.running:
                try:
                    # Processar atualizações do trading engine
                    if hasattr(self.trading_engine, 'update_queue'):
                        try:
                            while not self.trading_engine.update_queue.empty():
                                update = self.trading_engine.update_queue.get_nowait()
                                self.update_queue.put(update)
                        except:
                            pass
                    
                    # Executar um ciclo do trading engine
                    if self.trading_engine.auto_trading:
                        self.loop.run_until_complete(self.trading_engine.analyze_and_trade())
                    
                    # Monitorar posição
                    if hasattr(self.trading_engine, 'position_opened') and self.trading_engine.position_opened:
                        self.loop.run_until_complete(self.trading_engine.monitor_position())
                    
                    # Pequena pausa
                    time.sleep(5)
                    
                except Exception as e:
                    logger.error(f"Erro no loop de trading: {e}")
                    time.sleep(10)
                    
        except Exception as e:
            logger.error(f"Erro na thread de trading: {e}")
            self.update_queue.put(('error', f"Erro na thread de trading: {e}"))
        finally:
            if self.loop and not self.loop.is_closed():
                self.loop.close()
    
    def stop(self):
        """Para a thread de trading de forma segura"""
        self.running = False
        self.update_queue.put(('status', 'Thread de trading parando...'))
        
        # Parar trading engine de forma assíncrona
        if hasattr(self.trading_engine, 'stop'):
            try:
                if self.loop and not self.loop.is_closed():
                    # Executar stop do trading engine no loop correto
                    future = asyncio.run_coroutine_threadsafe(
                        self.trading_engine.stop(), 
                        self.loop
                    )
                    future.result(timeout=10)  # Timeout de 10 segundos
                    
                    # Parar o loop de eventos
                    self.loop.call_soon_threadsafe(self.loop.stop)
            except Exception as e:
                print(f"⚠️  Erro ao parar trading engine: {e}")

class QuantumTradingInterface:
    """Interface gráfica moderna para trading"""
    
    def __init__(self, root):
        self.root = root
        
        # Carregar configuração
        self.config = TradingConfig()
        
        # Inicializar componentes
        try:
            self.client = BinanceClient()
            self.trading_engine = TradingEngine()
            self.data_fetcher = DataFetcher()
            self.technical_analyzer = TechnicalAnalyzer()
            self.market_analyzer = MarketAnalyzer(self.data_fetcher)
            self.advanced_factors = AdvancedMarketFactors(self.client)
            self.factor_optimizer = FactorOptimizer()
        except Exception as e:
            logger.error(f"Erro ao inicializar componentes: {e}")
            # Criar mocks em caso de erro
            self.client = None
            self.trading_engine = MockTradingEngine()
            self.data_fetcher = MockDataFetcher()
            self.technical_analyzer = MockTechnicalAnalyzer()
            self.market_analyzer = MockMarketAnalyzer()
            self.advanced_factors = None
            self.factor_optimizer = None
        
        # Fila para comunicação entre threads
        self.update_queue = queue.Queue()
        
        # Thread para tarefas asyncio
        self.asyncio_thread = None
        
        # Thread de trading (iniciada posteriormente)
        self.trading_thread = None
        
        # Dados para gráficos
        self.score_history = []
        self.factor_contributions = {}
        self.risk_metrics = {}
        
        # Configurar UI
        self.setup_modern_ui()
        
        # Iniciar threads
        self.start_threads()
        self.setup_console_redirect() # Mover para depois de iniciar as threads
        
        # Iniciar processamento de updates
        self.process_updates()
        
        # Iniciar atualização de dados e gráfico
        self.update_data_and_chart()
        
        # Configurar fechamento seguro
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        logger.info("Interface de trading inicializada com otimização dinâmica")
    
    def start_threads(self):
        """Inicia todas as threads necessárias"""
        # Thread para o loop asyncio
        self.asyncio_thread = AsyncioThread()
        self.asyncio_thread.start()
        
        # Thread de trading
        self.trading_thread = TradingThread(
            self.trading_engine, 
            self.update_queue, 
            self.client
        )
        self.trading_thread.start()
        
        # Data fetcher
        if hasattr(self.data_fetcher, 'start'):
            try:
                self.data_fetcher.start()
            except:
                pass
    
    def setup_modern_ui(self):
        """Configura interface gráfica moderna"""
        self.root.title("Quantum Doge Trader - Binance")
        self.root.geometry("1400x900")
        self.root.configure(bg='#0f0f23')
        
        # Estilo moderno
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configurar cores
        style.configure('Dark.TFrame', background='#0f0f23')
        style.configure('Dark.TLabel', background='#0f0f23', foreground='#00ffcc', font=('Segoe UI', 10))
        style.configure('Title.TLabel', background='#0f0f23', foreground='#00ffcc', font=('Segoe UI', 18, 'bold'))
        style.configure('Card.TLabelframe', background='#1a1a2e', foreground='#00ffcc')
        style.configure('Card.TLabelframe.Label', background='#1a1a2e', foreground='#00ffcc')
        
        # Header
        header_frame = ttk.Frame(self.root, style='Dark.TFrame')
        header_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Label(header_frame, text="QUANTUM DOGE TRADER PRO", style='Title.TLabel').pack(side=tk.LEFT)
        
        self.mode_var = tk.StringVar(value="TESTNET" if self.config.TESTNET_MODE else "PRODUCTION")
        mode_label = ttk.Label(header_frame, textvariable=self.mode_var, 
                              style='Dark.TLabel', font=('Segoe UI', 12, 'bold'),
                              foreground='#ffff00' if self.config.TESTNET_MODE else '#ff4444')
        mode_label.pack(side=tk.RIGHT)
        
        # Main container
        main_container = ttk.Frame(self.root, style='Dark.TFrame')
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Left panel (Portfólio e Controles)
        left_panel = ttk.Frame(main_container, style='Dark.TFrame')
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Portfolio Info
        portfolio_frame = ttk.LabelFrame(left_panel, text="PORTFOLIO", 
                                        padding=15, style='Card.TLabelframe')
        portfolio_frame.pack(fill=tk.X, pady=(0, 10))
        self.setup_portfolio_info(portfolio_frame)
        
        # Trading Controls
        controls_frame = ttk.LabelFrame(left_panel, text="CONTROLES AVANÇADOS", 
                                       padding=15, style='Card.TLabelframe')
        controls_frame.pack(fill=tk.X, pady=(0, 10))
        self.setup_trading_controls(controls_frame)
        
        # Market Analysis
        analysis_frame = ttk.LabelFrame(left_panel, text="ANALISE DE MERCADO", 
                                       padding=15, style='Card.TLabelframe')
        analysis_frame.pack(fill=tk.BOTH, expand=True)
        self.setup_market_analysis(analysis_frame)
        
        # Right panel (Gráficos e Logs)
        right_panel = ttk.Frame(main_container, style='Dark.TFrame')
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        # Chart Frame com múltiplos gráficos
        chart_frame = ttk.LabelFrame(right_panel, text="ANALISE GRAFICA", 
                                    padding=15, style='Card.TLabelframe')
        chart_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        self.setup_multi_chart(chart_frame)
        
        # Console Output
        console_frame = ttk.LabelFrame(right_panel, text="LOGS DO SISTEMA", 
                                      padding=15, style='Card.TLabelframe')
        console_frame.pack(fill=tk.BOTH, expand=True)
        self.console_frame = console_frame
        
        # Inicializar variáveis de estado
        self.auto_trading_enabled = False
        self.last_analysis_time = 0
        self.heatmap_data = {}
    
    def setup_portfolio_info(self, parent):
        """Configura display do portfólio"""
        info_grid = ttk.Frame(parent, style='Dark.TFrame')
        info_grid.pack(fill=tk.X)
        
        labels = [
            ('Saldo USDT:', '#00ffcc'),
            ('Posicao:', '#ffff00'),
            ('P&L Atual:', '#00ff88'),
            ('Win Rate:', '#ffaa00'),
            ('Total Trades:', '#ffffff'),
            ('Drawdown:', '#ff4444'),
            ('VaR:', '#ff8800'),
            ('Sharpe:', '#4ECDC4'),
            ('Fator Lucro:', '#00aaff'),
            ('Perdas Consec:', '#ff6666')
        ]
        
        self.portfolio_vars = {}
        
        for i, (label, color) in enumerate(labels):
            row = i // 2
            col = (i % 2) * 2
            
            ttk.Label(info_grid, text=label, style='Dark.TLabel').grid(
                row=row, column=col, sticky=tk.W, padx=(0, 5), pady=3)
            
            var = tk.StringVar(value="---")
            
            value_label = ttk.Label(info_grid, textvariable=var, 
                                  style='Dark.TLabel', font=('Segoe UI', 9, 'bold'),
                                  foreground=color)
            value_label.grid(row=row, column=col+1, sticky=tk.W, padx=(0, 15), pady=3)
            
            key = label.lower().replace(' ', '_').replace(':', '').replace('&', '').replace('ç', 'c').replace('consec', 'consecutive')
            self.portfolio_vars[key] = var
    
    def setup_trading_controls(self, parent):
        """Configura controles de trading avançados"""
        controls_frame = ttk.Frame(parent, style='Dark.TFrame')
        controls_frame.pack(fill=tk.X, pady=10)
        
        # Botão de Emergência
        self.emergency_btn = tk.Button(
            controls_frame,
            text="VENDA DE EMERGENCIA",
            command=self.emergency_sell,
            bg='#ff0000',
            fg='white',
            font=('Segoe UI', 12, 'bold'),
            relief=tk.RAISED,
            bd=2,
            cursor='hand2',
            width=30,
            height=2
        )
        self.emergency_btn.pack(pady=5)
        
        # Status da Posição
        self.position_status_var = tk.StringVar(value="Posicao: Nenhuma")
        position_status = tk.Label(
            controls_frame,
            textvariable=self.position_status_var,
            bg='#1a1a2e',
            fg='#ffff00',
            font=('Segoe UI', 11, 'bold')
        )
        position_status.pack(pady=2)
        
        # Botão de Trading Automático
        self.auto_trade_btn = tk.Button(
            controls_frame,
            text="INICIAR TRADING AUTOMATICO",
            command=self.toggle_auto_trading,
            bg='#aa5555',
            fg='white',
            font=('Segoe UI', 10, 'bold'),
            relief=tk.RAISED,
            bd=2,
            cursor='hand2',
            width=30
        )
        self.auto_trade_btn.pack(pady=5)
        
        self.auto_status_var = tk.StringVar(value="Trading: DESATIVADO")
        status_label = tk.Label(
            controls_frame,
            textvariable=self.auto_status_var,
            bg='#1a1a2e',
            fg='#ff4444',
            font=('Segoe UI', 10, 'bold')
        )
        status_label.pack(pady=5)
        
        # Controles Avançados
        advanced_controls = ttk.Frame(controls_frame, style='Dark.TFrame')
        advanced_controls.pack(pady=5)
        
        buttons = [
            ("Otimizar Fatores", self.optimize_factors, '#4ECDC4'),
            ("Atualizar Pesos", self.update_factor_weights, '#FF6B6B'),
            ("Analise Avancada", self.run_advanced_analysis, '#00aa55'),
            ("Relatorio Risco", self.show_risk_report, '#ffaa00'),
            ("Limpar Console", self.clear_console, '#aa5555'),
            ("Venda Manual", self.manual_close_position, '#ff4444')
        ]
        
        for text, command, color in buttons:
            btn = tk.Button(
                advanced_controls,
                text=text,
                command=command,
                bg=color,
                fg='white' if color != '#ffaa00' else 'black',
                font=('Segoe UI', 9),
                relief=tk.RAISED,
                bd=1,
                cursor='hand2',
                width=15
            )
            btn.pack(side=tk.LEFT, padx=2)
    
    def setup_market_analysis(self, parent):
        """Configura display de análise de mercado avançada"""
        # Container principal
        main_frame = ttk.Frame(parent, style='Dark.TFrame')
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Frame superior para métricas
        metrics_frame = ttk.Frame(main_frame, style='Dark.TFrame')
        metrics_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Labels para métricas
        self.metrics_vars = {}
        metrics_labels = [
            ('Tendencia:', 'tendencia'),
            ('Score:', 'score'),
            ('Volatilidade:', 'volatilidade'),
            ('Momentum:', 'momentum'),
            ('Order Flow:', 'order_flow'),
            ('VWAP Slope:', 'vwap_slope'),
            ('Recomendacao:', 'recomendacao'),
            ('Nivel Risco:', 'risk_level')
        ]
        
        for i, (label, key) in enumerate(metrics_labels):
            frame = ttk.Frame(metrics_frame, style='Dark.TFrame')
            frame.pack(fill=tk.X, pady=2)
            
            ttk.Label(frame, text=label, style='Dark.TLabel').pack(side=tk.LEFT)
            
            var = tk.StringVar(value="---")
            metric_label = ttk.Label(frame, textvariable=var, 
                                   style='Dark.TLabel', font=('Segoe UI', 9, 'bold'))
            metric_label.pack(side=tk.LEFT, padx=5)
            
            self.metrics_vars[key] = var
        
        # Frame inferior para heatmap de fatores
        heatmap_frame = ttk.LabelFrame(main_frame, text="HEATMAP DE FATORES", 
                                      style='Card.TLabelframe')
        heatmap_frame.pack(fill=tk.BOTH, expand=True)
        
        # Canvas para heatmap
        self.heatmap_canvas = tk.Canvas(heatmap_frame, bg='#1a1a2e', 
                                       highlightthickness=0, height=100)
        self.heatmap_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    def setup_multi_chart(self, parent):
        """Configura múltiplos gráficos (candlestick + score)"""
        self.fig = Figure(figsize=(10, 8), facecolor='#0f0f23')
        
        # Gráfico 1: Candlestick (2/3 da altura)
        self.ax1 = self.fig.add_subplot(211)
        self.ax1.set_facecolor('#1a1a2e')
        
        # Gráfico 2: Entry Score (1/3 da altura)
        self.ax2 = self.fig.add_subplot(212)
        self.ax2.set_facecolor('#1a1a2e')
        
        # Configurar cores dos eixos
        for ax in [self.ax1, self.ax2]:
            ax.tick_params(colors='#00ffcc')
            ax.xaxis.label.set_color('#00ffcc')
            ax.yaxis.label.set_color('#00ffcc')
            ax.title.set_color('#00ffcc')
            ax.grid(True, color='#2a2a3e', alpha=0.3)
        
        # Canvas
        self.canvas = FigureCanvasTkAgg(self.fig, parent)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def setup_console_redirect(self):
        """Configura redirecionamento do console"""
        self.console_output = tk.Text(
            self.console_frame,
            bg='#1a1a2e',
            fg='#00ffcc',
            font=('Consolas', 9),
            wrap=tk.WORD,
            height=12
        )
        self.console_output.pack(fill=tk.BOTH, expand=True)
        
        # Configurar tags de cores
        color_tags = {
            'emergency': ('#ff0000', '#330000'),
            'error': ('#ff4444', None),
            'success': ('#00ff88', None),
            'trade': ('#ffff00', None),
            'money': ('#00aaff', None),
            'analysis': ('#ffaa00', None),
            'warning': ('#ffaa00', None),
            'info': ('#cccccc', None),
            'optimization': ('#4ECDC4', None),
            'risk': ('#FF6B6B', None)
        }
        
        for tag, (fg, bg) in color_tags.items():
            self.console_output.tag_config(tag, foreground=fg, background=bg)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(self.console_frame, orient=tk.VERTICAL, 
                                 command=self.console_output.yview)
        self.console_output.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Redirecionar stdout
        self.redirector = ConsoleRedirector(self.console_output, self.update_queue)
        # Armazenar o stdout original antes de redirecionar
        self._original_stdout = sys.stdout
        sys.stdout = self.redirector
    
    def apply_colors(self, line, start_index="end-2l"):
        """Aplica cores baseadas no conteúdo da linha"""
        line_lower = line.lower()
        
        if 'emergencia' in line_lower or 'vendido' in line_lower:
            self.console_output.tag_add("emergency", start_index, f"{start_index} lineend")
        elif 'erro' in line_lower or 'falha' in line_lower:
            self.console_output.tag_add("error", start_index, f"{start_index} lineend")
        elif 'sucesso' in line_lower or 'executada' in line_lower or 'concluida' in line_lower:
            self.console_output.tag_add("success", start_index, f"{start_index} lineend")
        elif 'compra' in line_lower or 'venda' in line_lower or 'trade' in line_lower:
            self.console_output.tag_add("trade", start_index, f"{start_index} lineend")
        elif 'saldo' in line_lower or 'lucro' in line_lower or 'capital' in line_lower:
            self.console_output.tag_add("money", start_index, f"{start_index} lineend")
        elif 'analis' in line_lower or 'sinal' in line_lower or 'score' in line_lower:
            self.console_output.tag_add("analysis", start_index, f"{start_index} lineend")
        elif 'aviso' in line_lower or 'cuidado' in line_lower or 'limite' in line_lower:
            self.console_output.tag_add("warning", start_index, f"{start_index} lineend")
        elif 'otimiz' in line_lower or 'pesos' in line_lower or 'fator' in line_lower:
            self.console_output.tag_add("optimization", start_index, f"{start_index} lineend")
        elif 'risco' in line_lower or 'var' in line_lower or 'drawdown' in line_lower:
            self.console_output.tag_add("risk", start_index, f"{start_index} lineend")
    
    def process_updates(self):
        """Processa atualizações da fila"""
        try:
            # Processar todas as mensagens pendentes
            processed = 0
            while not self.update_queue.empty() and processed < 50:
                try:
                    msg_type, data = self.update_queue.get_nowait()
                    
                    if msg_type == 'portfolio':
                        self.update_portfolio_display(data)
                    elif msg_type == 'log':
                        self.update_console_display(data)
                    elif msg_type == 'chart_data':
                        self.update_candlestick_chart(data)
                    elif msg_type == 'market_analysis':
                        self.update_market_analysis(data)
                    elif msg_type == 'score_data':
                        self.update_score_chart(data)
                    elif msg_type == 'factor_data':
                        self.update_factor_heatmap(data)
                    elif msg_type == 'risk_data':
                        self.update_risk_display(data)
                    elif msg_type == 'status':
                        self.console_output.insert(tk.END, f"STATUS: {data}\n", "info")
                    elif msg_type == 'error':
                        self.console_output.insert(tk.END, f"ERRO: {data}\n", "error")
                    
                    self.console_output.see(tk.END)
                    processed += 1
                    
                except queue.Empty:
                    break
                except Exception as e:
                    logger.error(f"Erro ao processar mensagem: {e}")
                    
        except Exception as e:
            logger.error(f"Erro ao processar atualizacoes: {e}")
        
        # Agendar próxima verificação
        self.root.after(100, self.process_updates)
    
    def update_portfolio_display(self, portfolio):
        """Atualiza display do portfólio"""
        try:
            for key, var in self.portfolio_vars.items():
                if key in portfolio:
                    var.set(str(portfolio[key]))
                elif key == 'saldo_usdt' and 'usdt_balance' in portfolio:
                    var.set(f"${portfolio['usdt_balance']:.2f}")
                elif key == 'posicao' and 'position_opened' in portfolio:
                    var.set("ABERTA" if portfolio['position_opened'] else "NENHUMA")
                elif key == 'pnl_atual' and 'total_net_pnl' in portfolio:
                    var.set(f"${portfolio['total_net_pnl']:.2f}")
                elif key == 'win_rate' and 'win_rate' in portfolio:
                    var.set(f"{portfolio['win_rate']:.1f}%")
                elif key == 'total_trades' and 'total_trades' in portfolio:
                    var.set(str(portfolio['total_trades']))
                elif key == 'drawdown' and 'risk_metrics' in portfolio:
                    var.set(f"{portfolio['risk_metrics'].get('current_drawdown_percent', 0):.1f}%")
                elif key == 'var' and 'risk_metrics' in portfolio:
                    var.set(f"{portfolio['risk_metrics'].get('current_var_percent', 0):.1f}%")
                elif key == 'sharpe' and 'risk_metrics' in portfolio:
                    var.set(f"{portfolio['risk_metrics'].get('sharpe_ratio', 0):.2f}")
                elif key == 'fator_lucro' and 'risk_metrics' in portfolio:
                    var.set(f"{portfolio['risk_metrics'].get('profit_factor', 0):.2f}")
                elif key == 'perdas_consecutive' and 'consecutive_losses' in portfolio:
                    var.set(str(portfolio['consecutive_losses']))
                    
        except Exception as e:
            logger.error(f"Erro ao atualizar portfolio: {e}")
    
    def update_candlestick_chart(self, klines):
        """Atualiza gráfico de candles"""
        try:
            self.ax1.clear()
            
            if not klines or len(klines) < 20:
                self.ax1.text(0.5, 0.5, 'Aguardando dados...', 
                           horizontalalignment='center', verticalalignment='center',
                           transform=self.ax1.transAxes, color='yellow', fontsize=14)
                self.ax1.set_title('DOGE/USDT - Aguardando Dados', color='#00ffcc')
                self.ax1.set_facecolor('#1a1a2e')
                self.canvas.draw()
                return
            
            # Processar dados
            dates = []
            opens, highs, lows, closes = [], [], [], []
            
            for i, kline in enumerate(klines):
                if isinstance(kline, dict):
                    opens.append(float(kline.get('open', 0)))
                    highs.append(float(kline.get('high', 0)))
                    lows.append(float(kline.get('low', 0)))
                    closes.append(float(kline.get('close', 0)))
                else:
                    opens.append(float(kline[1]))
                    highs.append(float(kline[2]))
                    lows.append(float(kline[3]))
                    closes.append(float(kline[4]))
                dates.append(i)
            
            # Plotar candles
            for i in range(len(dates)):
                color = '#00ff88' if closes[i] >= opens[i] else '#ff4444'
                
                # Mecha
                self.ax1.plot([i, i], [lows[i], highs[i]], color='white', 
                           linewidth=0.8, alpha=0.5)
                
                # Corpo
                body_bottom = min(opens[i], closes[i])
                body_top = max(opens[i], closes[i])
                body_height = body_top - body_bottom
                
                if body_height > 0:
                    rect = Rectangle((i - 0.3, body_bottom), 0.6, body_height,
                                   facecolor=color, edgecolor=color, alpha=0.8)
                    self.ax1.add_patch(rect)
                else:
                    self.ax1.plot([i - 0.3, i + 0.3], [body_bottom, body_bottom], 
                               color=color, linewidth=2)
            
            # Adicionar médias móveis se tiver dados suficientes
            if len(closes) >= 50:
                sma_20 = pd.Series(closes).rolling(window=20).mean()
                ema_9 = pd.Series(closes).ewm(span=9, adjust=False).mean()
                
                self.ax1.plot(range(len(sma_20)), sma_20, color='#4ECDC4', 
                           linewidth=2, alpha=0.8, label='SMA 20')
                self.ax1.plot(range(len(ema_9)), ema_9, color='#FF6B6B', 
                           linewidth=2, alpha=0.8, label='EMA 9')
            
            # Configurações do gráfico
            current_price = closes[-1] if closes else 0
            self.ax1.set_title(f'DOGE/USDT - Candlestick (1m) | Preco: ${current_price:.6f}', 
                            color='#00ffcc', fontsize=14)
            
            # Legenda e grid
            if len(closes) >= 50:
                self.ax1.legend(facecolor='#1a1a2e', edgecolor='#00ffcc',
                             labelcolor='#00ffcc', fontsize=10)
            self.ax1.grid(True, color='#2a2a3e', alpha=0.3)
            
            # Ajustar limites
            if highs and lows:
                y_min = min(lows) * 0.999
                y_max = max(highs) * 1.001
                self.ax1.set_ylim(y_min, y_max)
            
            self.ax1.set_facecolor('#1a1a2e')
            self.fig.tight_layout()
            self.canvas.draw()
            
        except Exception as e:
            logger.error(f"Erro no grafico: {e}")
    
    def update_score_chart(self, scores):
        """Atualiza gráfico de score"""
        try:
            self.ax2.clear()
            
            if scores:
                # Adicionar novo score ao histórico
                self.score_history.append(scores[-1] if isinstance(scores, list) else scores)
                
                # Manter histórico limitado
                if len(self.score_history) > 100:
                    self.score_history = self.score_history[-100:]
                
                # Plotar histórico
                self.ax2.plot(self.score_history, color='#4ECDC4', linewidth=2, label='Entry Score')
                
                # Linha do threshold
                self.ax2.axhline(y=self.config.ENTRY_SCORE_THRESHOLD, 
                               color='#ff4444', linestyle='--', alpha=0.7, 
                               label=f'Threshold ({self.config.ENTRY_SCORE_THRESHOLD})')
                
                # Área preenchida
                self.ax2.fill_between(range(len(self.score_history)), 
                                    0, self.score_history, alpha=0.3, color='#4ECDC4')
                
                # Configurações
                self.ax2.set_ylim(0, 1)
                self.ax2.set_ylabel('Entry Score', color='#00ffcc')
                self.ax2.set_xlabel('Tempo', color='#00ffcc')
                self.ax2.set_title('Evolucao do Score de Entrada', color='#00ffcc', fontsize=12)
                
                # Legenda
                self.ax2.legend(facecolor='#1a1a2e', edgecolor='#00ffcc',
                              labelcolor='#00ffcc', fontsize=9)
            
            self.ax2.grid(True, color='#2a2a3e', alpha=0.3)
            self.ax2.set_facecolor('#1a1a2e')
            self.fig.tight_layout()
            self.canvas.draw()
            
        except Exception as e:
            logger.error(f"Erro no grafico de score: {e}")
    
    def update_factor_heatmap(self, factors):
        """Atualiza heatmap de fatores"""
        try:
            self.heatmap_canvas.delete("all")
            
            if not factors:
                return
            
            # Converter fatores para visualização
            factor_names = []
            factor_values = []
            
            for name, value in factors.items():
                factor_names.append(name)
                factor_values.append(value)
            
            # Configurações
            canvas_width = self.heatmap_canvas.winfo_width()
            canvas_height = self.heatmap_canvas.winfo_height()
            
            if canvas_width <= 1 or canvas_height <= 1:
                return
            
            num_factors = len(factor_names)
            bar_width = canvas_width / max(num_factors, 1)
            max_value = max(abs(v) for v in factor_values) if factor_values else 1
            
            for i, (name, value) in enumerate(zip(factor_names, factor_values)):
                # Normalizar valor para altura
                normalized = abs(value) / max_value if max_value > 0 else 0
                
                # Determinar cor baseada no valor e tipo
                if 'rsi' in name.lower() or 'score' in name.lower():
                    color = self.value_to_color(value, 'green_red')
                elif 'vol' in name.lower() or 'momentum' in name.lower():
                    color = self.value_to_color(value, 'blue_yellow')
                else:
                    color = self.value_to_color(value, 'purple_green')
                
                # Calcular posições
                x0 = i * bar_width + 2
                x1 = (i + 1) * bar_width - 2
                y0 = canvas_height / 2
                y_height = (canvas_height / 2) * normalized
                
                if value >= 0:
                    y1 = y0 - y_height
                    self.heatmap_canvas.create_rectangle(x0, y1, x1, y0, 
                                                       fill=color, outline='')
                else:
                    y1 = y0 + y_height
                    self.heatmap_canvas.create_rectangle(x0, y0, x1, y1, 
                                                       fill=color, outline='')
                
                # Texto do fator
                self.heatmap_canvas.create_text(
                    x0 + bar_width/2, 
                    canvas_height - 15,
                    text=f"{name[:8]}",
                    fill='white',
                    font=('Segoe UI', 7)
                )
                
                # Valor
                self.heatmap_canvas.create_text(
                    x0 + bar_width/2, 
                    10,
                    text=f"{value:.2f}",
                    fill='white',
                    font=('Segoe UI', 8, 'bold')
                )
            
        except Exception as e:
            logger.error(f"Erro no heatmap: {e}")
    
    def value_to_color(self, value, palette='green_red'):
        """Converte valor para cor"""
        # Normalizar para 0-1
        if palette == 'green_red':
            # Verde (positivo) -> Vermelho (negativo)
            if value >= 0:
                normalized = min(value, 1)
                red = int(255 * (1 - normalized))
                green = 255
            else:
                normalized = min(abs(value), 1)
                red = 255
                green = int(255 * (1 - normalized))
            blue = 50
        elif palette == 'blue_yellow':
            # Azul (baixo) -> Amarelo (alto)
            normalized = (value + 1) / 2  # Converter -1 a 1 para 0 a 1
            red = int(255 * normalized)
            green = int(255 * normalized)
            blue = int(255 * (1 - normalized))
        else:  # purple_green
            # Roxo (negativo) -> Verde (positivo)
            normalized = (value + 1) / 2
            red = int(128 * (1 - normalized))
            green = int(255 * normalized)
            blue = int(128 * (1 + normalized))
        
        return f'#{red:02x}{green:02x}{blue:02x}'
    
    def update_market_analysis(self, analysis):
        """Atualiza análise de mercado"""
        try:
            if not analysis:
                return
            
            self.metrics_vars['tendencia'].set(analysis.get('trend', '---'))
            self.metrics_vars['score'].set(f"{analysis.get('score', 0):.2f}")
            self.metrics_vars['volatilidade'].set(analysis.get('volatility', '---'))
            self.metrics_vars['momentum'].set(analysis.get('momentum', '---'))
            self.metrics_vars['order_flow'].set(f"{analysis.get('order_flow', 0):.2f}")
            self.metrics_vars['vwap_slope'].set(f"{analysis.get('vwap_slope', 0):.4f}")
            self.metrics_vars['recomendacao'].set(analysis.get('recommendation', '---'))
            self.metrics_vars['risk_level'].set(analysis.get('risk_level', '---'))
            
            # Atualizar heatmap se houver fatores
            if 'factors' in analysis:
                self.update_queue.put(('factor_data', analysis['factors']))
            
        except Exception as e:
            logger.error(f"Erro ao atualizar analise: {e}")
    
    def update_risk_display(self, risk_data):
        """Atualiza display de risco"""
        try:
            self.risk_metrics = risk_data
            
            # Atualizar métricas relevantes
            if 'current_drawdown_percent' in risk_data:
                self.portfolio_vars['drawdown'].set(f"{risk_data['current_drawdown_percent']:.1f}%")
            
            if 'current_var_percent' in risk_data:
                self.portfolio_vars['var'].set(f"{risk_data['current_var_percent']:.1f}%")
            
            if 'sharpe_ratio' in risk_data:
                self.portfolio_vars['sharpe'].set(f"{risk_data['sharpe_ratio']:.2f}")
            
            if 'profit_factor' in risk_data:
                self.portfolio_vars['fator_lucro'].set(f"{risk_data['profit_factor']:.2f}")
            
        except Exception as e:
            logger.error(f"Erro ao atualizar risco: {e}")
    
    def update_console_display(self, message):
        """Atualiza console com formatação"""
        try:
            self.console_output.insert(tk.END, message)
            self.apply_colors(message)
            self.console_output.see(tk.END)
        except Exception as e:
            logger.error(f"Erro ao atualizar console: {e}")
    
    def validate_emergency_button(self):
        """Valida estado do botão de emergência"""
        if hasattr(self.trading_engine, 'position_opened') and self.trading_engine.position_opened:
            self.emergency_btn.config(state=tk.NORMAL, bg='#ff0000')
        else:
            self.emergency_btn.config(state=tk.DISABLED, bg='#555555')
    
    def update_data_and_chart(self):
        """Atualiza dados e gráfico periodicamente"""
        try:
            # Obter klines para o gráfico
            klines = []
            
            # Método 1: Usar data_fetcher se disponível
            if hasattr(self, 'data_fetcher') and self.data_fetcher:
                if hasattr(self.data_fetcher, 'get_klines'):
                    klines = self.data_fetcher.get_klines(self.config.SYMBOL, '1m', 100)
                elif hasattr(self.data_fetcher, 'fetch_ohlcv'):
                    # Tentar método assíncrono
                    try:
                        future = self.asyncio_thread.run_coroutine(
                            self.data_fetcher.fetch_ohlcv(self.config.SYMBOL, '1m', 100)
                        )
                        klines = future.result(timeout=5) # Espera o resultado com timeout
                    except Exception as e:
                        logger.warning(f"Não foi possível buscar dados: {e}")
                        # Gerar dados simulados para demonstração
                        klines = self.generate_sample_klines()
            else:
                # Gerar dados simulados
                klines = self.generate_sample_klines()
            
            if klines:
                self.update_queue.put(('chart_data', klines))
            
            # Executar análise avançada a cada 30 segundos
            current_time = time.time()
            if current_time - self.last_analysis_time > 30:
                print("🔄 Atualizando análise de mercado...")
                
                # Executar análise de forma síncrona
                try:
                    analysis = self.run_advanced_analysis_async()
                    
                    if analysis:
                        # Atualizar métricas
                        self.update_queue.put(('market_analysis', analysis))
                        
                        # Atualizar gráfico de score
                        if 'score' in analysis:
                            self.update_queue.put(('score_data', analysis['score']))
                        
                        # Atualizar heatmap de fatores
                        if 'factors' in analysis:
                            self.update_queue.put(('factor_data', analysis['factors']))
                        
                        print(f"✅ Análise atualizada - Score: {analysis.get('score', 0):.2f}")
                    else:
                        print("⚠️  Análise retornou None")
                        
                except Exception as e:
                    print(f"❌ Erro na atualização da análise: {e}")
                
                self.last_analysis_time = current_time
            
            # Obter portfólio atualizado
            portfolio = {}
            if hasattr(self.trading_engine, 'get_portfolio_info'):
                portfolio = self.trading_engine.get_portfolio_info()
                self.update_queue.put(('portfolio', portfolio))
                
                # Atualizar dados de risco
                if 'risk_metrics' in portfolio:
                    self.update_queue.put(('risk_data', portfolio['risk_metrics']))
            
        except Exception as e:
            logger.error(f"Erro na atualizacao: {e}")
            # Forçar atualização do gráfico com dados simulados
            klines = self.generate_sample_klines()
            if klines:
                self.update_queue.put(('chart_data', klines))
        
        # Agendar próxima atualização
        self.root.after(5000, self.update_data_and_chart)
    
    def generate_sample_klines(self):
        """Gera klines de exemplo para demonstração"""
        import random
        import time
        
        klines = []
        base_price = 0.0815
        current_time = int(time.time() * 1000) - (100 * 60000)  # 100 minutos atrás
        
        for i in range(100):
            open_price = base_price * (1 + random.uniform(-0.001, 0.001))
            close_price = open_price * (1 + random.uniform(-0.002, 0.002))
            high_price = max(open_price, close_price) * (1 + random.uniform(0, 0.001))
            low_price = min(open_price, close_price) * (1 - random.uniform(0, 0.001))
            volume = random.uniform(1000000, 5000000)
            
            kline = [
                current_time + (i * 60000),  # timestamp
                open_price,                  # open
                high_price,                  # high
                low_price,                   # low
                close_price,                 # close
                volume,                      # volume
                current_time + (i * 60000) + 59999,  # close time
                volume * close_price,        # quote asset volume
                100,                         # number of trades
                volume * 0.5,                # taker buy base asset volume
                volume * close_price * 0.5,  # taker buy quote asset volume
                '0'                          # ignore
            ]
            
            klines.append(kline)
        
        return klines

    def generate_sample_analysis(self):
        """Gera análise de exemplo quando dados reais não estão disponíveis"""
        import random
        import time
        
        print("📊 Gerando análise de exemplo...")
        
        # Fatores de exemplo com valores realistas
        factors = {
            'rsi': random.uniform(-0.8, 0.8),
            'bb': random.uniform(-0.7, 0.7),
            'volume': random.uniform(0.2, 1.0),
            'momentum': random.uniform(-0.6, 0.6),
            'ema_slope': random.uniform(-0.3, 0.3),
            'vwap_distance': random.uniform(-0.2, 0.2),
            'vwap_slope': random.uniform(-0.1, 0.1),
            'order_flow': random.uniform(-0.4, 0.4),
            'sentiment': random.uniform(-0.2, 0.2)
        }
        
        # Calcular score baseado nos fatores
        weights = {
            'rsi': 0.25,
            'bb': 0.20,
            'volume': 0.20,
            'momentum': 0.15,
            'ema_slope': 0.10,
            'vwap_distance': 0.05,
            'vwap_slope': 0.02,
            'order_flow': 0.02,
            'sentiment': 0.01
        }
        
        total_score = 0.5  # Score base
        for factor, weight in weights.items():
            if factor in factors:
                total_score += factors[factor] * weight
        
        # Garantir que o score está entre 0 e 1
        total_score = max(0, min(1, total_score))
        
        # Determinar tendência baseada no score
        if total_score > 0.7:
            trend = "ALTA"
            recommendation = "COMPRA"
            risk = "BAIXO"
        elif total_score < 0.3:
            trend = "BAIXA"
            recommendation = "VENDA"
            risk = "ALTO"
        else:
            trend = "NEUTRA"
            recommendation = "AGUARDAR"
            risk = "MÉDIO"
        
        analysis = {
            'timestamp': datetime.now().isoformat(),
            'score': float(total_score),
            'trend': trend,
            'volatility': random.choice(['BAIXA', 'MÉDIA', 'ALTA']),
            'momentum': random.choice(['POSITIVO', 'NEUTRO', 'NEGATIVO']),
            'order_flow': float(factors['order_flow']),
            'vwap_slope': float(factors['vwap_slope']),
            'recommendation': recommendation,
            'risk_level': risk,
            'factors': factors
        }
        
        return analysis

    def log_emergency_action(self, reason, details):
        """Registra ações de emergência para auditoria"""
        try:
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'action': 'EMERGENCY_SELL',
                'reason': reason,
                'details': details,
                'balance_before': float(getattr(self.trading_engine, 'current_capital', 0)),
                'position_before': float(getattr(self.trading_engine, 'position_size', 0))
            }
            
            log_dir = 'logs'
            if not os.path.exists(log_dir):
                os.makedirs(log_dir)
                
            with open(os.path.join(log_dir, 'emergency_audit.log'), 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            print(f"❌ Erro ao registrar log de auditoria: {e}")

    def emergency_sell(self):
        """Venda de emergência - fecha tudo imediatamente"""
        try:
            print("\n🚨 INICIANDO VENDA DE EMERGÊNCIA...")
            
            if not hasattr(self.trading_engine, 'position_opened') or not self.trading_engine.position_opened:
                print("✅ Nenhuma posição aberta para venda de emergência")
                return
            
            import tkinter.messagebox as messagebox
            confirm = messagebox.askyesno(
                "VENDA DE EMERGÊNCIA",
                "🚨 ATENÇÃO: VENDA DE EMERGÊNCIA!\n\n"
                "Deseja fechar TODAS as posições IMEDIATAMENTE?\n"
                "Esta ação NÃO considera P&L.\n\n"
                f"Símbolo: {getattr(self.trading_engine, 'symbol', 'DOGEUSDT')}\n"
                f"Capital: ${getattr(self.trading_engine, 'current_capital', 0):.2f}\n\n"
                "CONFIRMAR VENDA DE EMERGÊNCIA?"
            )
            
            if confirm:
                # Modificar emergency_sell para pedir confirmação dupla
                confirm2 = messagebox.askyesno(
                    "CONFIRMAÇÃO FINAL",
                    "ULTIMA CHANCE: Esta ação é IRREVERSÍVEL!\n"
                    "Deseja realmente executar a venda de emergência?"
                )

                if confirm2:
                    print("🚨 Confirmada venda de emergência...")
                    self.log_emergency_action(
                        reason="USER_TRIGGERED",
                        details="Botão de venda de emergência pressionado na interface."
                    )

                    timeout_triggered = threading.Event()

                    def emergency_timeout():
                        """Força o fechamento se o trading engine não responder."""
                        if not timeout_triggered.is_set():
                            timeout_triggered.set()
                            print("⚠️ Timeout de segurança ativado - Forçando fechamento via API direta!")
                            self.log_emergency_action(
                                reason="EMERGENCY_TIMEOUT",
                                details="O trading engine não respondeu em 10 segundos. Forçando fechamento."
                            )

                            try:
                                # Tenta fechar a posição diretamente via cliente
                                if self.client and hasattr(self.client, 'emergency_close_position'):
                                    future = self.asyncio_thread.run_coroutine(
                                        self.client.emergency_close_position(self.trading_engine.symbol)
                                    )
                                    success = future.result(timeout=10)
                                    if success:
                                        print("✅ Fechamento forçado via API enviado.")
                                    else:
                                        print("❌ Falha no fechamento forçado via API.")
                            except Exception as e:
                                print(f"❌ Erro no timeout de emergência: {e}")
                    
                    # Iniciar timer de segurança
                    timeout_timer = threading.Timer(10.0, emergency_timeout)
                    timeout_timer.start()

                    # Verificar se o método existe no trading engine
                    if hasattr(self.trading_engine, 'emergency_sell_all'):
                        try:
                            future = self.asyncio_thread.run_coroutine(self.trading_engine.emergency_sell_all())
                            success = future.result(timeout=10)
                            
                            if success and not timeout_triggered.is_set():
                                print("✅ Venda de emergência concluída com sucesso!")
                            elif not timeout_triggered.is_set():
                                print("❌ Falha na venda de emergência")
                        except Exception as e:
                            if not timeout_triggered.is_set():
                                print(f"❌ Erro na venda de emergência: {e}")
                    else:
                        if not timeout_triggered.is_set():
                            print("❌ Método emergency_sell_all não disponível no trading engine")
                    
                    # Cancelar o timer se a operação foi concluída
                    timeout_timer.cancel()
                    timeout_triggered.set() # Marcar como concluído para evitar execução do timer
                else:
                    print("❌ Venda de emergência cancelada na confirmação final.")
        except Exception as e:
            print(f"❌ Erro na venda de emergência: {e}")

    def toggle_auto_trading(self):
        """Ativa/desativa trading automático"""
        if self.trading_engine.position_opened:
            response = messagebox.askyesno(
                "Posição Aberta",
                "Existe uma posição aberta. Deseja continuar?\n"
                "Recomenda-se fechar a posição primeiro."
            )
            if not response:
                return
        
        self.auto_trading_enabled = not self.auto_trading_enabled
        
        if hasattr(self.trading_engine, 'set_auto_trading'):
            self.trading_engine.set_auto_trading(self.auto_trading_enabled)
        
        if self.auto_trading_enabled:
            self.auto_trade_btn.config(text="PARAR TRADING AUTOMATICO", bg='#55aa55')
            self.auto_status_var.set("Trading: ATIVADO")
            print("✅ Trading automático ATIVADO")
        else:
            self.auto_trade_btn.config(text="INICIAR TRADING AUTOMATICO", bg='#aa5555')
            self.auto_status_var.set("Trading: DESATIVADO")
            print("⏸️ Trading automático DESATIVADO")

    # ============================================
    # MÉTODOS FALTANTES - ADICIONAR ANTES DAS CLASSES MOCK
    # ============================================

    def optimize_factors(self):
        """Otimiza os pesos dos fatores usando otimização bayesiana"""
        try:
            print("\n⚙️  Iniciando otimização de fatores...")
            
            if not hasattr(self, 'factor_optimizer') or self.factor_optimizer is None:
                print("❌ Otimizador de fatores não disponível")
                return
            
            # Executar otimização
            if hasattr(self.factor_optimizer, 'run_optimization'):
                results = self.factor_optimizer.run_optimization()
                
                if results and 'best_params' in results:
                    print("✅ Otimização concluída!")
                    print(f"🎯 Melhores parâmetros: {results['best_params']}")
                    
                    # Atualizar pesos na estratégia
                    if hasattr(self.trading_engine, 'strategy'):
                        self.trading_engine.strategy.update_factor_weights(results['best_params'])
                        print("📊 Pesos dos fatores atualizados na estratégia")
                    
                    # Mostrar resultados
                    messagebox.showinfo(
                        "Otimização Concluída",
                        f"Otimização bayesiana concluída!\n\n"
                        f"Melhor score: {results.get('best_score', 0):.3f}\n"
                        f"Parâmetros otimizados aplicados."
                    )
                else:
                    print("❌ Nenhum resultado válido da otimização")
            else:
                print("❌ Método de otimização não disponível")
                
        except Exception as e:
            print(f"❌ Erro na otimização de fatores: {e}")

    def update_factor_weights(self):
        """Atualiza os pesos dos fatores na interface"""
        try:
            print("\n📊 Atualizando pesos dos fatores...")
            
            if hasattr(self.trading_engine, 'strategy'):
                weights = self.trading_engine.strategy.get_factor_weights()
                
                if weights:
                    print("✅ Pesos atuais dos fatores:")
                    for factor, weight in weights.items():
                        print(f"  {factor}: {weight:.3f}")
                    
                    # Atualizar display se disponível
                    if hasattr(self, 'portfolio_vars'):
                        self.update_queue.put(('log', "\n📊 Fatores atualizados\n"))
                else:
                    print("❌ Não foi possível obter pesos dos fatores")
            else:
                print("❌ Estratégia não disponível")
                
        except Exception as e:
            print(f"❌ Erro ao atualizar pesos: {e}")

    def run_advanced_analysis(self):
        """Executa análise avançada do mercado"""
        try:
            print("\n🔍 Executando análise avançada...")
            
            analysis = self.run_advanced_analysis_async()
            
            if analysis:
                # Atualizar interface com resultados
                self.update_queue.put(('market_analysis', analysis))
                self.update_queue.put(('score_data', analysis.get('score', 0)))
                
                print("✅ Análise concluída!")
                print(f"📈 Score atual: {analysis.get('score', 0):.2f}")
                print(f"📊 Tendência: {analysis.get('trend', 'N/A')}")
                print(f"⚡ Momentum: {analysis.get('momentum', 'N/A')}")
                
                return analysis
            else:
                print("❌ Não foi possível executar a análise")
                return None
                
        except Exception as e:
            print(f"❌ Erro na análise avançada: {e}")
            return None

    def run_advanced_analysis_async(self):
        """Versão assíncrona da análise avançada - CORRIGIDA E SIMPLIFICADA"""
        try:
            print("🔍 Executando análise de mercado em tempo real...")
            
            # Obter dados em tempo real
            klines = []
            
            # Se não conseguir obter dados, usar análise de exemplo
            try:
                if hasattr(self, 'trading_engine') and self.trading_engine:
                    if hasattr(self.trading_engine, 'data_fetcher'):
                        future = self.asyncio_thread.run_coroutine(
                            self.trading_engine.data_fetcher.fetch_ohlcv(
                                self.config.SYMBOL, 
                                self.config.FAST_TIMEFRAME, 
                                100
                            ))
                        klines = future.result(timeout=5)
            except Exception as e:
                print(f"⚠️  Não foi possível buscar dados: {e}")
            
            # Se ainda não tem dados, gerar dados simulados
            if not klines or len(klines) < 20:
                print("⚠️  Dados insuficientes, usando análise de exemplo")
                return self.generate_sample_analysis()
            
            # Converter para DataFrame
            import pandas as pd
            
            try:
                # Formato Binance padrão
                df = pd.DataFrame(klines, columns=[
                    'timestamp', 'open', 'high', 'low', 'close', 'volume',
                    'close_time', 'quote_asset_volume', 'trades',
                    'taker_buy_base', 'taker_buy_quote', 'ignore'
                ])
                
                # Converter tipos numéricos
                for col in ['open', 'high', 'low', 'close', 'volume']:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                
                df = df.dropna(subset=['open', 'high', 'low', 'close', 'volume'])
                
                if len(df) < 20:
                    print("⚠️  Dados insuficientes após limpeza")
                    return self.generate_sample_analysis()
                
                # Extrair valores escalares para evitar problemas com Series
                current_close = float(df['close'].iloc[-1])
                current_high = float(df['high'].iloc[-1])
                current_low = float(df['low'].iloc[-1])
                current_open = float(df['open'].iloc[-1])
                current_volume = float(df['volume'].iloc[-1])
                
                # Calcular fatores técnicos com valores escalares
                factors = {}
                
                # 1. RSI (simplificado)
                if len(df) >= 14:
                    try:
                        # Cálculo manual do RSI para evitar problemas com pandas
                        gains = []
                        losses = []
                        
                        for i in range(1, min(15, len(df))):
                            change = df['close'].iloc[-i] - df['close'].iloc[-(i+1)]
                            gains.append(max(change, 0))
                            losses.append(max(-change, 0))
                        
                        avg_gain = sum(gains) / len(gains) if gains else 1
                        avg_loss = sum(losses) / len(losses) if losses else 1
                        
                        if avg_loss == 0:
                            rsi = 100
                        else:
                            rs = avg_gain / avg_loss
                            rsi = 100 - (100 / (1 + rs))
                        
                        factors['rsi'] = ((rsi - 50) / 20)  # Normalizar para -1 a 1
                    except:
                        factors['rsi'] = 0.0
                
                # 2. Bollinger Bands (simplificado)
                if len(df) >= 20:
                    try:
                        # Calcular SMA dos últimos 20 preços
                        recent_prices = df['close'].tail(20).values
                        sma = np.mean(recent_prices)
                        std = np.std(recent_prices)
                        
                        upper_band = sma + (std * 2)
                        lower_band = sma - (std * 2)
                        
                        if upper_band != lower_band:
                            bb_position = (current_close - lower_band) / (upper_band - lower_band)
                            factors['bb'] = (bb_position - 0.5) * 2  # Normalizar para -1 a 1
                        else:
                            factors['bb'] = 0.0
                    except:
                        factors['bb'] = 0.0
                
                # 3. Volume
                try:
                    avg_volume = df['volume'].tail(20).mean()
                    if avg_volume > 0:
                        volume_ratio = min(current_volume / avg_volume, 3) / 3
                        factors['volume'] = float(volume_ratio)
                    else:
                        factors['volume'] = 0.5
                except:
                    factors['volume'] = 0.5
                
                # 4. Momentum
                if len(df) >= 10:
                    try:
                        price_10_bars_ago = float(df['close'].iloc[-10])
                        momentum = (current_close / price_10_bars_ago - 1) * 100
                        # Normalizar para -1 a 1
                        factors['momentum'] = max(min(momentum / 10, 1), -1)
                    except:
                        factors['momentum'] = 0.0
                
                # 5. EMA Slope (simplificado)
                if len(df) >= 9:
                    try:
                        # EMA manual
                        span = 9
                        alpha = 2 / (span + 1)
                        ema_values = []
                        ema_prev = float(df['close'].iloc[0])
                        
                        for price in df['close'].values[1:]:
                            ema = alpha * float(price) + (1 - alpha) * ema_prev
                            ema_values.append(ema)
                            ema_prev = ema
                        
                        if len(ema_values) >= 5:
                            current_ema = ema_values[-1]
                            ema_5_bars_ago = ema_values[-5]
                            ema_slope = (current_ema - ema_5_bars_ago) / ema_5_bars_ago * 100
                            factors['ema_slope'] = max(min(ema_slope / 5, 1), -1)
                        else:
                            factors['ema_slope'] = 0.0
                    except:
                        factors['ema_slope'] = 0.0
                
                # 6. VWAP (simplificado)
                try:
                    typical_price = (current_high + current_low + current_close) / 3
                    # Usar apenas dados recentes
                    typical_prices = []
                    volumes = []
                    
                    for i in range(min(20, len(df))):
                        idx = -(i+1)
                        tp = (float(df['high'].iloc[idx]) + float(df['low'].iloc[idx]) + float(df['close'].iloc[idx])) / 3
                        vol = float(df['volume'].iloc[idx])
                        typical_prices.append(tp)
                        volumes.append(vol)
                    
                    vwap_numerator = sum(tp * vol for tp, vol in zip(typical_prices, volumes))
                    vwap_denominator = sum(volumes)
                    
                    if vwap_denominator > 0:
                        vwap = vwap_numerator / vwap_denominator
                        vwap_distance = (current_close - vwap) / vwap * 100
                        factors['vwap_distance'] = max(min(vwap_distance / 5, 1), -1)
                        
                        # VWAP Slope (simplificado)
                        if len(typical_prices) >= 5:
                            recent_vwap = sum(typical_prices[:5] * volumes[:5]) / sum(volumes[:5]) if sum(volumes[:5]) > 0 else vwap
                            vwap_slope = (vwap - recent_vwap) / recent_vwap * 100
                            factors['vwap_slope'] = max(min(vwap_slope / 2, 1), -1)
                        else:
                            factors['vwap_slope'] = 0.0
                    else:
                        factors['vwap_distance'] = 0.0
                        factors['vwap_slope'] = 0.0
                except:
                    factors['vwap_distance'] = 0.0
                    factors['vwap_slope'] = 0.0
                
                # 7. Order Flow (simulado)
                factors['order_flow'] = 0.0
                
                # 8. Sentiment do Twitter
                sentiment_score = 0.0
                if hasattr(self, 'trading_engine') and hasattr(self.trading_engine, 'strategy'):
                    if hasattr(self.trading_engine.strategy, 'get_current_sentiment'):
                        try:
                            sentiment_data = self.trading_engine.strategy.get_current_sentiment()
                            sentiment_score = float(sentiment_data.get('weighted_score', 0))
                        except:
                            pass
                factors['sentiment'] = sentiment_score
                
                # Calcular score total baseado nos fatores
                weights = {
                    'rsi': 0.25,
                    'bb': 0.20,
                    'volume': 0.20,
                    'momentum': 0.15,
                    'ema_slope': 0.10,
                    'vwap_distance': 0.05,
                    'vwap_slope': 0.02,
                    'order_flow': 0.02,
                    'sentiment': 0.01
                }
                
                total_score = 0.5  # Score base neutro
                for factor, weight in weights.items():
                    if factor in factors:
                        # GARANTIR que é um float
                        factor_value = float(factors[factor])
                        contribution = factor_value * weight
                        total_score += contribution
                
                # Garantir que o score está entre 0 e 1
                total_score = float(total_score)
                total_score = max(0.0, min(1.0, total_score))
                
                # Determinar tendência
                if total_score >= 0.7:
                    trend = "ALTA FORTE"
                    recommendation = "COMPRA FORTE"
                    risk_level = "BAIXO"
                elif total_score >= 0.6:
                    trend = "ALTA"
                    recommendation = "COMPRA"
                    risk_level = "BAIXO-MÉDIO"
                elif total_score <= 0.3:
                    trend = "BAIXA FORTE"
                    recommendation = "VENDA FORTE"
                    risk_level = "ALTO"
                elif total_score <= 0.4:
                    trend = "BAIXA"
                    recommendation = "VENDA"
                    risk_level = "MÉDIO-ALTO"
                else:
                    trend = "NEUTRA"
                    recommendation = "AGUARDAR"
                    risk_level = "MÉDIO"
                
                # Calcular volatilidade
                try:
                    recent_closes = df['close'].tail(20).values
                    if len(recent_closes) >= 2:
                        returns = np.diff(recent_closes) / recent_closes[:-1]
                        volatility = np.std(returns) * 100 if len(returns) > 0 else 3.0
                        
                        if volatility > 5:
                            vol_level = "ALTA"
                        elif volatility > 2:
                            vol_level = "MÉDIA"
                        else:
                            vol_level = "BAIXA"
                    else:
                        vol_level = "MÉDIA"
                except:
                    vol_level = "MÉDIA"
                
                # Resultado final
                analysis = {
                    'timestamp': datetime.now().isoformat(),
                    'score': total_score,
                    'trend': trend,
                    'volatility': vol_level,
                    'momentum': "POSITIVO" if factors.get('momentum', 0) > 0.1 else 
                               "NEGATIVO" if factors.get('momentum', 0) < -0.1 else "NEUTRO",
                    'order_flow': float(factors.get('order_flow', 0)),
                    'vwap_slope': float(factors.get('vwap_slope', 0)),
                    'recommendation': recommendation,
                    'risk_level': risk_level,
                    'factors': factors
                }
                
                print(f"✅ Análise concluída - Score: {total_score:.2f}, Tendência: {trend}")
                return analysis
                
            except Exception as e:
                print(f"❌ Erro no processamento dos dados: {e}")
                import traceback
                traceback.print_exc()
                return self.generate_sample_analysis()
                
        except Exception as e:
            print(f"❌ Erro na análise assíncrona: {e}")
            import traceback
            traceback.print_exc()
            return self.generate_sample_analysis()

    def show_risk_report(self):
        """Exibe relatório detalhado de risco"""
        try:
            print("\n📋 Gerando relatório de risco...")
            
            if not hasattr(self.trading_engine, 'risk_manager'):
                print("❌ Gerenciador de risco não disponível")
                return
            
            risk_report = {}
            if hasattr(self.trading_engine.risk_manager, 'generate_risk_report'):
                risk_report = self.trading_engine.risk_manager.generate_risk_report()
            
            if not risk_report:
                # Criar relatório básico
                portfolio = self.trading_engine.get_portfolio_info() if hasattr(self.trading_engine, 'get_portfolio_info') else {}
                risk_report = {
                    'current_capital': portfolio.get('usdt_balance', 0),
                    'position_size': portfolio.get('position_size', 0),
                    'current_drawdown': portfolio.get('risk_metrics', {}).get('current_drawdown_percent', 0),
                    'var_95': portfolio.get('risk_metrics', {}).get('current_var_percent', 0),
                    'sharpe_ratio': portfolio.get('risk_metrics', {}).get('sharpe_ratio', 0),
                    'profit_factor': portfolio.get('risk_metrics', {}).get('profit_factor', 0),
                    'consecutive_losses': portfolio.get('consecutive_losses', 0),
                    'max_daily_loss': self.config.MAX_DAILY_LOSS_PERCENT,
                    'risk_per_trade': self.config.RISK_PER_TRADE_PERCENT
                }
            
            # Exibir relatório em uma nova janela
            report_window = tk.Toplevel(self.root)
            report_window.title("Relatório de Risco - Quantum Doge Trader")
            report_window.geometry("600x400")
            report_window.configure(bg='#0f0f23')
            
            # Título
            title_label = tk.Label(
                report_window,
                text="📊 RELATÓRIO DE RISCO DETALHADO",
                bg='#0f0f23',
                fg='#00ffcc',
                font=('Segoe UI', 16, 'bold')
            )
            title_label.pack(pady=10)
            
            # Frame para conteúdo
            content_frame = tk.Frame(report_window, bg='#1a1a2e')
            content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
            
            # Criar texto do relatório
            report_text = tk.Text(
                content_frame,
                bg='#1a1a2e',
                fg='#00ffcc',
                font=('Consolas', 10),
                wrap=tk.WORD,
                height=20
            )
            report_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            
            # Adicionar conteúdo
            report_content = f"""
{'='*60}
RELATÓRIO DE RISCO - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{'='*60}

💰 CAPITAL E POSIÇÃO:
  • Capital Atual: ${risk_report.get('current_capital', 0):.2f}
  • Tamanho da Posição: {risk_report.get('position_size', 0):.6f}
  • Posição Aberta: {'SIM' if risk_report.get('position_size', 0) > 0 else 'NÃO'}

📉 MÉTRICAS DE RISCO:
  • Drawdown Atual: {risk_report.get('current_drawdown', 0):.1f}%
  • VaR (95%): {risk_report.get('var_95', 0):.1f}%
  • Sharpe Ratio: {risk_report.get('sharpe_ratio', 0):.2f}
  • Fator de Lucro: {risk_report.get('profit_factor', 0):.2f}

⚠️ LIMITES E CONTROLES:
  • Perdas Consecutivas: {risk_report.get('consecutive_losses', 0)}/{self.config.MAX_CONSECUTIVE_LOSSES}
  • Perda Diária Máxima: {risk_report.get('max_daily_loss', 0)}%
  • Risco por Trade: {risk_report.get('risk_per_trade', 0)}%
  • Posição Máxima: {self.config.MAX_POSITION_PERCENT*100:.0f}%

🔍 RECOMENDAÇÕES:
"""
            
            # Adicionar recomendações baseadas no risco
            if risk_report.get('current_drawdown', 0) > 10:
                report_content += "  • ⚠️ Drawdown alto - considerar reduzir posição\n"
            if risk_report.get('consecutive_losses', 0) >= self.config.MAX_CONSECUTIVE_LOSSES - 1:
                report_content += "  • ⚠️ Muitas perdas consecutivas - trading suspenso\n"
            if risk_report.get('profit_factor', 0) < 1.0:
                report_content += "  • ⚠️ Fator de lucro abaixo de 1 - revisar estratégia\n"
            
            report_content += f"\n{'='*60}\n"
            
            report_text.insert(tk.END, report_content)
            report_text.config(state=tk.DISABLED)  # Tornar somente leitura
            
            # Botão de fechar
            close_btn = tk.Button(
                report_window,
                text="FECHAR RELATÓRIO",
                command=report_window.destroy,
                bg='#ff4444',
                fg='white',
                font=('Segoe UI', 10, 'bold'),
                cursor='hand2'
            )
            close_btn.pack(pady=10)
            
            print("✅ Relatório de risco gerado")
            
        except Exception as e:
            print(f"❌ Erro ao gerar relatório de risco: {e}")

    def clear_console(self):
        """Limpa o console de logs"""
        try:
            self.console_output.delete(1.0, tk.END)
            print("🧹 Console limpo")
        except Exception as e:
            print(f"❌ Erro ao limpar console: {e}")

    def manual_close_position(self):
        """Fecha posição manualmente"""
        try:
            print("\n🔄 Fechando posição manualmente...")
            
            if not hasattr(self.trading_engine, 'position_opened') or not self.trading_engine.position_opened:
                print("✅ Nenhuma posição aberta para fechar")
                return
            
            confirm = messagebox.askyesno(
                "Fechar Posição",
                f"Deseja fechar a posição atual?\n\n"
                f"Símbolo: {getattr(self.trading_engine, 'symbol', 'DOGEUSDT')}\n"
                f"Tamanho: {getattr(self.trading_engine, 'position_size', 0):.6f}\n"
                f"Preço de Entrada: ${getattr(self.trading_engine, 'entry_price', 0):.6f}\n\n"
                f"Esta ação executará uma ordem de mercado."
            )
            
            if confirm:
                print("🚀 Executando fechamento manual...")
                
                if hasattr(self.trading_engine, 'close_position'):
                    try:
                        future = self.asyncio_thread.run_coroutine(self.trading_engine.close_position())
                        success = future.result(timeout=10)
                        
                        if success:
                            print("✅ Posição fechada com sucesso!")
                        else:
                            print("❌ Falha ao fechar posição")
                    except Exception as e:
                        print(f"❌ Erro ao fechar posição: {e}")
                else:
                    print("❌ Método close_position não disponível")
                    
        except Exception as e:
            print(f"❌ Erro no fechamento manual: {e}")

    def on_closing(self):
        """Gerencia o fechamento da janela principal"""
        try:
            if messagebox.askokcancel("Sair", "Deseja realmente sair do Quantum Doge Trader?"):
                print("\n🔌 Encerrando aplicação...")
                
                # Restaurar stdout original
                if hasattr(self, '_original_stdout'):
                    sys.stdout = self._original_stdout
                
                # Parar threads
                if hasattr(self, 'trading_thread') and self.trading_thread:
                    self.trading_thread.stop()

                # Parar thread asyncio
                if hasattr(self, 'asyncio_thread') and self.asyncio_thread:
                    self.asyncio_thread.stop()
                
                # Parar data fetcher
                if hasattr(self.data_fetcher, 'stop'):
                    try:
                        self.data_fetcher.stop()
                    except:
                        pass
                
                # Fechar conexões
                if hasattr(self.client, 'close'):
                    try:
                        self.client.close()
                    except:
                        pass
                
                print("✅ Aplicação encerrada corretamente")
                self.root.destroy()
                
        except Exception as e:
            print(f"❌ Erro ao encerrar: {e}")
            self.root.destroy()

    def cleanup(self):
        """Limpeza segura antes de encerrar - VERSÃO CORRIGIDA"""
        try:
            print("\n🧹 Iniciando limpeza segura...")
            
            # 1. Parar thread de trading
            if hasattr(self, 'trading_thread') and self.trading_thread:
                print("⏹️  Parando thread de trading...")
                self.trading_thread.stop()
                
                # Aguardar thread terminar
                for i in range(5):  # Tentar por 5 segundos
                    if not self.trading_thread.is_alive():
                        print("✅ Thread de trading parada")
                        break
                    time.sleep(1)
                else:
                    print("⚠️  Thread de trading não parou completamente")
            
            # 2. Parar data fetcher
            if hasattr(self, 'data_fetcher') and self.data_fetcher:
                print("⏹️  Parando data fetcher...")
                try:
                    if hasattr(self.data_fetcher, 'stop'):
                        self.data_fetcher.stop()
                except:
                    pass
            
            # 3. Restaurar stdout original
            if hasattr(self, '_original_stdout'):
                print("🔧 Restaurando stdout original...")
                sys.stdout = self._original_stdout
            
            # 4. Fechar janelas gráficas
            if hasattr(self, 'root') and self.root:
                print("🖼️  Fechando interface gráfica...")
                try:
                    self.root.quit()
                except:
                    pass
            
            print("✅ Limpeza concluída com sucesso!")
            
        except Exception as e:
            print(f"⚠️  Erro na limpeza: {e}")
# Classes mock para testes
class MockTradingEngine:
    def __init__(self):
        self.position_opened = False
        self.auto_trading = False
        self.update_queue = queue.Queue()
        
    async def start(self):
        pass
    
    async def stop(self):
        pass
    
    def set_auto_trading(self, enabled):
        self.auto_trading = enabled
    
    def get_portfolio_info(self):
        return {
            'usdt_balance': 4.0,
            'doge_balance': 0.0,
            'position_opened': False,
            'position_size': 0.0,
            'entry_price': 0.0,
            'current_symbol': 'DOGEUSDT',
            'current_pnl_percent': 0.0,
            'win_rate': 0.0,
            'total_trades': 0,
            'total_fees': 0.0,
            'total_net_pnl': 0.0,
            'production_mode': False,
            'risk_metrics': {},
            'strategy_metrics': {},
            'consecutive_losses': 0,
            'daily_trades': 0,
            'daily_pnl': 0.0
        }

class MockDataFetcher:
    def start(self):
        pass
    
    def get_klines(self, symbol, timeframe, limit):
        return []
    
    def clear_cache(self):
        pass

class MockTechnicalAnalyzer:
    pass

class MockMarketAnalyzer:
    def analyze_market_conditions(self):
        return {}