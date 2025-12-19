"""
INTERFACE MODERNA DE TRADING - Interface gráfica principal
"""
import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import threading
import queue
import time
import sys
import io
from contextlib import redirect_stdout
import logging
import asyncio
import json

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
        """Para a thread de trading"""
        self.running = False
        if hasattr(self.trading_engine, 'stop'):
            try:
                if self.loop and not self.loop.is_closed():
                    self.loop.run_until_complete(self.trading_engine.stop())
            except:
                pass
        self.update_queue.put(('status', 'Thread de trading parando...'))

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
        
        # Thread de trading (iniciada posteriormente)
        self.trading_thread = None
        
        # Dados para gráficos
        self.score_history = []
        self.factor_contributions = {}
        self.risk_metrics = {}
        
        # Configurar UI
        self.setup_modern_ui()
        self.setup_console_redirect()
        
        # Iniciar threads
        self.start_threads()
        
        # Iniciar processamento de updates
        self.process_updates()
        
        # Iniciar atualização de dados e gráfico
        self.update_data_and_chart()
        
        # Configurar fechamento seguro
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        logger.info("Interface de trading inicializada com otimização dinâmica")
    
    def start_threads(self):
        """Inicia todas as threads necessárias"""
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
    
    def update_data_and_chart(self):
        """Atualiza dados e gráfico periodicamente"""
        try:
            # Obter klines para o gráfico
            klines = []
            if hasattr(self.data_fetcher, 'get_klines'):
                klines = self.data_fetcher.get_klines(self.config.SYMBOL, '1m', 100)
            elif hasattr(self.data_fetcher, 'fetch_ohlcv'):
                # Tentar método assíncrono
                import asyncio
                try:
                    loop = asyncio.new_event_loop()
                    klines = loop.run_until_complete(
                        self.data_fetcher.fetch_ohlcv(self.config.SYMBOL, '1m', 100)
                    )
                    loop.close()
                except:
                    pass
            
            if klines:
                self.update_queue.put(('chart_data', klines))
            
            # Executar análise avançada a cada 30 segundos
            current_time = time.time()
            if current_time - self.last_analysis_time > 30:
                analysis = self.run_advanced_analysis_async()
                if analysis:
                    self.update_queue.put(('market_analysis', analysis))
                    self.update_queue.put(('score_data', analysis.get('score', 0)))
                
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
        
        # Agendar próxima atualização
        self.root.after(5000, self.update_data_and_chart)
    
    def run_advanced_analysis_async(self):
        """Executa análise avançada de forma assíncrona"""
        try:
            analysis = {}
            
            # Obter dados básicos
            if hasattr(self.market_analyzer, 'analyze_market_conditions'):
                analysis = self.market_analyzer.analyze_market_conditions()
            
            # Adicionar fatores avançados
            if self.advanced_factors:
                # Simular dados de fatores (em produção, obter dados reais)
                factors = {
                    'RSI': 0.7,
                    'BB': 0.5,
                    'VOL': 0.8,
                    'MOM': 0.6,
                    'VWAP': 0.4,
                    'OFI': 0.3,
                    'SENT': 0.5
                }
                analysis['factors'] = factors
            
            return analysis
            
        except Exception as e:
            logger.error(f"Erro na análise avançada: {e}")
            return {}
    
    def optimize_factors(self):
        """Executa otimização de fatores"""
        try:
            print("\n" + "="*60)
            print("INICIANDO OTIMIZAÇÃO DE FATORES")
            print("="*60)
            
            if self.factor_optimizer:
                # Em produção, usar dados históricos reais
                # Por enquanto, mostrar mensagem
                print("📊 Otimização configurada. Em produção, use dados históricos.")
                print("✅ Para otimização real, execute:")
                print("   python -m core.factor_optimizer")
                
                # Carregar pesos otimizados existentes
                weights = self.factor_optimizer.load_optimized_weights()
                if weights:
                    print(f"📊 Pesos otimizados carregados:")
                    for factor, weight in weights.items():
                        print(f"   {factor}: {weight:.3f}")
            
            else:
                print("❌ Otimizador de fatores não disponível")
                
        except Exception as e:
            print(f"❌ Erro na otimização: {e}")
    
    def update_factor_weights(self):
        """Atualiza pesos dos fatores dinamicamente"""
        try:
            print("\n🔄 Atualizando pesos dos fatores...")
            
            if hasattr(self.trading_engine, 'strategy') and self.trading_engine.strategy:
                # Obter métricas recentes
                metrics = self.trading_engine.strategy.get_strategy_metrics()
                win_rate = metrics.get('recent_win_rate', 0)
                
                print(f"📊 Win rate recente: {win_rate:.1%}")
                
                # Ajustar pesos baseado em performance
                if win_rate > 0.6:
                    print("🎯 Performance boa - mantendo pesos atuais")
                elif win_rate < 0.4:
                    print("⚠️ Performance baixa - considerando reotimização")
                else:
                    print("📈 Performance estável")
            
            else:
                print("❌ Estratégia não disponível")
                
        except Exception as e:
            print(f"❌ Erro ao atualizar pesos: {e}")
    
    def run_advanced_analysis(self):
        """Executa análise avançada"""
        try:
            print("\n🔍 Executando análise avançada...")
            
            # Análise de mercado
            analysis = self.run_advanced_analysis_async()
            
            if analysis:
                print(f"📊 Score: {analysis.get('score', 0):.2f}")
                print(f"📈 Tendência: {analysis.get('trend', '---')}")
                print(f"⚡ Volatilidade: {analysis.get('volatility', '---')}")
                print(f"🎯 Recomendação: {analysis.get('recommendation', '---')}")
                
                if 'factors' in analysis:
                    print("\n📊 Contribuição dos fatores:")
                    for factor, value in analysis['factors'].items():
                        print(f"   {factor}: {value:.2f}")
            
            # Análise de risco
            if hasattr(self.trading_engine, 'risk_manager'):
                risk_metrics = self.trading_engine.risk_manager.get_risk_metrics()
                print(f"\n📉 Drawdown atual: {risk_metrics.get('current_drawdown_percent', 0):.1f}%")
                print(f"⚠️ VaR atual: {risk_metrics.get('current_var_percent', 0):.1f}%")
                print(f"📊 Sharpe Ratio: {risk_metrics.get('sharpe_ratio', 0):.2f}")
                
        except Exception as e:
            print(f"❌ Erro na análise avançada: {e}")
    
    def show_risk_report(self):
        """Mostra relatório de risco detalhado"""
        try:
            print("\n" + "="*60)
            print("RELATÓRIO DE RISCO DETALHADO")
            print("="*60)
            
            if hasattr(self.trading_engine, 'risk_manager'):
                risk_metrics = self.trading_engine.risk_manager.get_risk_metrics()
                recommendation = self.trading_engine.risk_manager.get_recommendation()
                
                print(f"\n📊 MÉTRICAS DE RISCO:")
                print(f"   Total Trades: {risk_metrics.get('total_trades', 0)}")
                print(f"   Win Rate: {risk_metrics.get('win_rate', 0):.1f}%")
                print(f"   Perdas Consecutivas: {risk_metrics.get('consecutive_losses', 0)}")
                print(f"   Drawdown Atual: {risk_metrics.get('current_drawdown_percent', 0):.1f}%")
                print(f"   Drawdown Máximo: {risk_metrics.get('max_drawdown_percent', 0):.1f}%")
                print(f"   Value at Risk (95%): {risk_metrics.get('current_var_percent', 0):.1f}%")
                print(f"   Sharpe Ratio: {risk_metrics.get('sharpe_ratio', 0):.2f}")
                print(f"   Fator de Lucro: {risk_metrics.get('profit_factor', 0):.2f}")
                
                print(f"\n🎯 RECOMENDAÇÕES:")
                print(f"   Nível de Risco: {recommendation.get('risk_level', '---')}")
                print(f"   Multiplicador Posição: {recommendation.get('position_size_multiplier', 1.0):.2f}")
                print(f"   Risco por Trade Sugerido: {recommendation.get('suggested_risk_per_trade', 2):.1f}%")
                
                if recommendation.get('should_stop', False):
                    print(f"\n🚨 ALERTA: {recommendation.get('reason', '---')}")
                else:
                    print(f"\n✅ Status: {recommendation.get('reason', 'OK')}")
            
            else:
                print("❌ Gerenciador de risco não disponível")
                
        except Exception as e:
            print(f"❌ Erro no relatório de risco: {e}")
    
    def emergency_sell(self):
        """Venda de emergência"""
        if not hasattr(self.trading_engine, 'position_opened') or not self.trading_engine.position_opened:
            messagebox.showwarning("Sem Posicao", "Nao ha posicao aberta para venda de emergencia.")
            return
        
        confirm = messagebox.askyesno(
            "VENDA DE EMERGENCIA",
            "ATENCAO: VENDA DE EMERGENCIA!\n\n"
            "Deseja fechar a posicao IMEDIATAMENTE?\n"
            "Esta acao NAO considera P&L.\n\n"
            f"Simbolo: {getattr(self.trading_engine, 'current_symbol', 'N/A')}\n"
            f"Quantidade: {getattr(self.trading_engine, 'position_size', 0)} DOGE\n\n"
            "CONFIRMAR VENDA DE EMERGENCIA?"
        )
        
        if confirm:
            success = False
            if hasattr(self.trading_engine, 'emergency_sell_all'):
                try:
                    import asyncio
                    loop = asyncio.new_event_loop()
                    success = loop.run_until_complete(self.trading_engine.emergency_sell_all())
                    loop.close()
                except:
                    pass
            
            if success:
                messagebox.showinfo("Sucesso", "Venda de emergencia executada!")
            else:
                messagebox.showerror("Erro", "Falha na venda de emergencia!")
    
    def manual_close_position(self):
        """Fecha posição manualmente"""
        if not hasattr(self.trading_engine, 'position_opened') or not self.trading_engine.position_opened:
            messagebox.showinfo("Sem Posicao", "Nao ha posicao aberta para fechar.")
            return
        
        current_price = 0
        if hasattr(self.data_fetcher, 'get_current_price'):
            try:
                import asyncio
                loop = asyncio.new_event_loop()
                current_price = loop.run_until_complete(
                    self.data_fetcher.get_current_price(
                        getattr(self.trading_engine, 'current_symbol', self.config.SYMBOL)
                    )
                )
                loop.close()
            except:
                pass
        
        confirm = messagebox.askyesno(
            "Fechar Posicao",
            f"Deseja fechar a posicao manualmente?\n\n"
            f"Simbolo: {getattr(self.trading_engine, 'current_symbol', 'N/A')}\n"
            f"Quantidade: {getattr(self.trading_engine, 'position_size', 0)}\n"
            f"Preco Entrada: ${getattr(self.trading_engine, 'entry_price', 0):.6f}\n"
            f"Preco Atual: ${current_price:.6f if current_price else 0}\n\n"
            "Esta e uma venda NORMAL."
        )
        
        if confirm and current_price:
            if hasattr(self.trading_engine, '_close_position'):
                try:
                    import asyncio
                    loop = asyncio.new_event_loop()
                    loop.run_until_complete(
                        self.trading_engine._close_position("MANUAL", current_price)
                    )
                    loop.close()
                except:
                    pass
    
    def toggle_auto_trading(self):
        """Alterna trading automático"""
        if not self.auto_trading_enabled:
            if hasattr(self.trading_engine, 'set_auto_trading'):
                self.trading_engine.set_auto_trading(True)
            self.auto_trading_enabled = True
            self.auto_trade_btn.config(text="PARAR TRADING AUTOMATICO", bg='#55aa55')
            self.auto_status_var.set("Trading: ATIVADO")
            print("\n" + "="*60)
            print("TRADING AUTOMATICO INICIADO!")
            print("="*60 + "\n")
        else:
            if hasattr(self.trading_engine, 'set_auto_trading'):
                self.trading_engine.set_auto_trading(False)
            self.auto_trading_enabled = False
            self.auto_trade_btn.config(text="INICIAR TRADING AUTOMATICO", bg='#aa5555')
            self.auto_status_var.set("Trading: DESATIVADO")
            print("\nTRADING AUTOMATICO PARADO!\n")
    
    def clear_console(self):
        """Limpa o console"""
        self.console_output.delete(1.0, tk.END)
        print("Console limpo!")
    
    def refresh_all_data(self):
        """Atualiza todos os dados"""
        print("Atualizando todos os dados...")
        if hasattr(self.data_fetcher, 'clear_cache'):
            self.data_fetcher.clear_cache()
        self.update_data_and_chart()
    
    def run_market_analysis(self):
        """Executa análise de mercado"""
        print("Executando analise de mercado...")
        analysis = self.run_advanced_analysis_async()
        self.update_market_analysis(analysis)
        
        # Exibir resumo no console
        print(f"Tendencia: {analysis.get('trend', '---')}")
        print(f"Score: {analysis.get('score', 0):.2f}")
        print(f"Recomendacao: {analysis.get('recommendation', '---')}")
    
    def on_closing(self):
        """Lida com o fechamento da aplicação"""
        if messagebox.askokcancel("Sair", "Deseja realmente sair?"):
            # Restaurar stdout
            sys.stdout = sys.__stdout__
            
            print("Encerrando a aplicacao...")
            
            # Parar threads
            if self.trading_thread:
                self.trading_thread.stop()
                self.trading_thread.join(timeout=3)
            
            print("Aplicacao encerrada.")
            self.root.destroy()
    
    def cleanup(self):
        """Limpeza antes de sair"""
        try:
            if self.trading_thread:
                self.trading_thread.stop()
                self.trading_thread.join(timeout=2)
        except:
            pass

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