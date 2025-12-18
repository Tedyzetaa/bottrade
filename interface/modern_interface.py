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

# Importações CORRIGIDAS - usando caminhos relativos corretos
from core.config import TradingConfig
from core.binance_client import BinanceClient
from core.trading_engine import TradingEngine
from data.data_fetcher import DataFetcher
from data.technical_analysis import TechnicalAnalyzer
from data.market_analyzer import MarketAnalyzer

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
        except Exception as e:
            logger.error(f"Erro ao inicializar componentes: {e}")
            # Criar mocks em caso de erro
            self.client = None
            self.trading_engine = MockTradingEngine()
            self.data_fetcher = MockDataFetcher()
            self.technical_analyzer = MockTechnicalAnalyzer()
            self.market_analyzer = MockMarketAnalyzer()
        
        # Fila para comunicação entre threads
        self.update_queue = queue.Queue()
        
        # Thread de trading (iniciada posteriormente)
        self.trading_thread = None
        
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
        
        logger.info("Interface de trading inicializada")
    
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
        
        ttk.Label(header_frame, text="QUANTUM DOGE TRADER", style='Title.TLabel').pack(side=tk.LEFT)
        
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
        controls_frame = ttk.LabelFrame(left_panel, text="CONTROLES", 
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
        
        # Chart
        chart_frame = ttk.LabelFrame(right_panel, text="GRAFICO - DOGE/USDT", 
                                    padding=15, style='Card.TLabelframe')
        chart_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        self.setup_candlestick_chart(chart_frame)
        
        # Console Output
        console_frame = ttk.LabelFrame(right_panel, text="LOGS DO SISTEMA", 
                                      padding=15, style='Card.TLabelframe')
        console_frame.pack(fill=tk.BOTH, expand=True)
        self.console_frame = console_frame
        
        # Inicializar variáveis de estado
        self.auto_trading_enabled = False
        self.last_analysis_time = 0
    
    def setup_portfolio_info(self, parent):
        """Configura display do portfólio"""
        info_grid = ttk.Frame(parent, style='Dark.TFrame')
        info_grid.pack(fill=tk.X)
        
        labels = [
            ('Saldo USDT:', '#00ffcc'),
            ('Saldo DOGE:', '#00aaff'),
            ('Posicao:', '#ffff00'),
            ('Simbolo:', '#ffffff'),
            ('Preco Entrada:', '#ffffff'),
            ('P&L Atual:', '#00ff88'),
            ('Win Rate:', '#ffaa00'),
            ('Total Trades:', '#ffffff'),
            ('Taxas Totais:', '#ff4444'),
            ('Lucro Total:', '#00ff88')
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
            
            key = label.lower().replace(' ', '_').replace(':', '').replace('&', '').replace('ç', 'c')
            self.portfolio_vars[key] = var
    
    def setup_trading_controls(self, parent):
        """Configura controles de trading"""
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
        
        # Controles Adicionais
        extra_controls = ttk.Frame(controls_frame, style='Dark.TFrame')
        extra_controls.pack(pady=5)
        
        buttons = [
            ("Limpar Console", self.clear_console, '#ffaa00'),
            ("Atualizar Dados", self.refresh_all_data, '#00aa55'),
            ("Venda Manual", self.manual_close_position, '#aa5555'),
            ("Analise", self.run_market_analysis, '#4ECDC4')
        ]
        
        for text, command, color in buttons:
            btn = tk.Button(
                extra_controls,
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
        """Configura display de análise de mercado"""
        # Container para métricas
        metrics_frame = ttk.Frame(parent, style='Dark.TFrame')
        metrics_frame.pack(fill=tk.BOTH, expand=True)
        
        # Labels para métricas
        self.metrics_vars = {}
        metrics_labels = [
            ('Tendencia:', 'tendencia'),
            ('Score:', 'score'),
            ('Volatilidade:', 'volatilidade'),
            ('Momentum:', 'momentum'),
            ('Sentimento:', 'sentimento'),
            ('Recomendacao:', 'recomendacao')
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
    
    def setup_candlestick_chart(self, parent):
        """Configura gráfico de candles"""
        self.fig = Figure(figsize=(10, 6), facecolor='#0f0f23')
        self.ax = self.fig.add_subplot(111)
        self.ax.set_facecolor('#1a1a2e')
        
        # Configurar cores dos eixos
        self.ax.tick_params(colors='#00ffcc')
        self.ax.xaxis.label.set_color('#00ffcc')
        self.ax.yaxis.label.set_color('#00ffcc')
        self.ax.title.set_color('#00ffcc')
        
        # Grid
        self.ax.grid(True, color='#2a2a3e', alpha=0.3)
        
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
            'info': ('#cccccc', None)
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
        # Implementação simplificada sem emojis
        if 'EMERGENCIA' in line or 'VENDIDO' in line:
            self.console_output.tag_add("emergency", start_index, f"{start_index} lineend")
        elif 'ERRO' in line or 'Falha' in line:
            self.console_output.tag_add("error", start_index, f"{start_index} lineend")
        elif 'SUCESSO' in line or 'EXECUTADA' in line:
            self.console_output.tag_add("success", start_index, f"{start_index} lineend")
        elif 'COMPRA' in line or 'VENDA' in line:
            self.console_output.tag_add("trade", start_index, f"{start_index} lineend")
        elif 'SALDO' in line or 'LUCRO' in line:
            self.console_output.tag_add("money", start_index, f"{start_index} lineend")
        elif 'ANALISANDO' in line or 'SINAL' in line:
            self.console_output.tag_add("analysis", start_index, f"{start_index} lineend")
        elif 'AVISO' in line or 'CUIDADO' in line:
            self.console_output.tag_add("warning", start_index, f"{start_index} lineend")
    
    def process_updates(self):
        """Processa atualizações da fila - CORRIGIDO para evitar recursão"""
        try:
            # Processar todas as mensagens pendentes
            processed = 0
            while not self.update_queue.empty() and processed < 50:  # Limite por ciclo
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
        
        # Agendar próxima verificação - SEM parênteses!
        self.root.after(100, self.process_updates)
    
    def update_portfolio_display(self, portfolio):
        """Atualiza display do portfólio"""
        try:
            for key, var in self.portfolio_vars.items():
                if key in portfolio:
                    var.set(str(portfolio[key]))
                elif key == 'saldo_usdt' and 'usdt_balance' in portfolio:
                    var.set(f"${portfolio['usdt_balance']:.6f}")
                elif key == 'saldo_doge' and 'doge_balance' in portfolio:
                    var.set(f"{portfolio['doge_balance']:.2f} DOGE")
                    
        except Exception as e:
            logger.error(f"Erro ao atualizar portfolio: {e}")
    
    def update_candlestick_chart(self, klines):
        """Atualiza gráfico de candles"""
        try:
            self.ax.clear()
            
            if not klines or len(klines) < 20:
                self.ax.text(0.5, 0.5, 'Aguardando dados...', 
                           horizontalalignment='center', verticalalignment='center',
                           transform=self.ax.transAxes, color='yellow', fontsize=14)
                self.ax.set_title('DOGE/USDT - Aguardando Dados', color='#00ffcc')
                self.ax.set_facecolor('#1a1a2e')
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
                self.ax.plot([i, i], [lows[i], highs[i]], color='white', 
                           linewidth=0.8, alpha=0.5)
                
                # Corpo
                body_bottom = min(opens[i], closes[i])
                body_top = max(opens[i], closes[i])
                body_height = body_top - body_bottom
                
                if body_height > 0:
                    rect = Rectangle((i - 0.3, body_bottom), 0.6, body_height,
                                   facecolor=color, edgecolor=color, alpha=0.8)
                    self.ax.add_patch(rect)
                else:
                    self.ax.plot([i - 0.3, i + 0.3], [body_bottom, body_bottom], 
                               color=color, linewidth=2)
            
            # Adicionar médias móveis se tiver dados suficientes
            if len(closes) >= 50:
                sma_20 = pd.Series(closes).rolling(window=20).mean()
                ema_9 = pd.Series(closes).ewm(span=9, adjust=False).mean()
                
                self.ax.plot(range(len(sma_20)), sma_20, color='#4ECDC4', 
                           linewidth=2, alpha=0.8, label='SMA 20')
                self.ax.plot(range(len(ema_9)), ema_9, color='#FF6B6B', 
                           linewidth=2, alpha=0.8, label='EMA 9')
            
            # Configurações do gráfico
            current_price = closes[-1] if closes else 0
            self.ax.set_title(f'DOGE/USDT - Candlestick (1m) | Preco: ${current_price:.6f}', 
                            color='#00ffcc', fontsize=14)
            
            # Legenda e grid
            if len(closes) >= 50:
                self.ax.legend(facecolor='#1a1a2e', edgecolor='#00ffcc',
                             labelcolor='#00ffcc', fontsize=10)
            self.ax.grid(True, color='#2a2a3e', alpha=0.3)
            
            # Ajustar limites
            if highs and lows:
                y_min = min(lows) * 0.999
                y_max = max(highs) * 1.001
                self.ax.set_ylim(y_min, y_max)
            
            self.ax.set_facecolor('#1a1a2e')
            self.fig.tight_layout()
            self.canvas.draw()
            
        except Exception as e:
            logger.error(f"Erro no grafico: {e}")
    
    def update_market_analysis(self, analysis):
        """Atualiza análise de mercado"""
        try:
            if not analysis:
                return
            
            self.metrics_vars['tendencia'].set(analysis.get('trend', {}).get('consolidated_trend', '---'))
            self.metrics_vars['score'].set(f"{analysis.get('overall_score', 0):.2f}/1.0")
            self.metrics_vars['volatilidade'].set(analysis.get('volatility', {}).get('level', '---'))
            self.metrics_vars['momentum'].set(analysis.get('momentum', {}).get('strength', '---'))
            self.metrics_vars['sentimento'].set(analysis.get('sentiment', {}).get('sentiment', '---'))
            self.metrics_vars['recomendacao'].set(analysis.get('trading_recommendation', '---'))
            
        except Exception as e:
            logger.error(f"Erro ao atualizar analise: {e}")
    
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
            
            # Executar análise de mercado a cada 30 segundos
            current_time = time.time()
            if current_time - self.last_analysis_time > 30:
                analysis = {}
                if hasattr(self.market_analyzer, 'analyze_market_conditions'):
                    analysis = self.market_analyzer.analyze_market_conditions()
                self.update_queue.put(('market_analysis', analysis))
                self.last_analysis_time = current_time
            
            # Obter portfólio atualizado
            portfolio = {}
            if hasattr(self.trading_engine, 'get_portfolio_info'):
                portfolio = self.trading_engine.get_portfolio_info()
            self.update_queue.put(('portfolio', portfolio))
            
        except Exception as e:
            logger.error(f"Erro na atualizacao: {e}")
        
        # Agendar próxima atualização
        self.root.after(5000, self.update_data_and_chart)
    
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
        analysis = {}
        if hasattr(self.market_analyzer, 'analyze_market_conditions'):
            analysis = self.market_analyzer.analyze_market_conditions()
        self.update_market_analysis(analysis)
        
        # Exibir resumo no console
        print(f"Tendencia: {analysis.get('trend', {}).get('consolidated_trend', '---')}")
        print(f"Score: {analysis.get('overall_score', 0):.2f}")
        print(f"Recomendacao: {analysis.get('trading_recommendation', '---')}")
    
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
            'production_mode': False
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