"""
DASHBOARD WEB - Dashboard quantitativo usando Dash
"""
import dash
from dash import dcc, html, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import threading
import queue
import logging

from config import Config
from core.trading_engine import TradingEngine
from data.data_fetcher import DataFetcher
from data.market_analyzer import MarketAnalyzer

logger = logging.getLogger(__name__)

class TradingDashboard:
    """Dashboard web para monitoramento quantitativo"""
    
    def __init__(self):
        self.app = dash.Dash(__name__, external_stylesheets=[dbc.themes.DARKLY])
        self.trading_engine = TradingEngine()
        self.data_fetcher = DataFetcher()
        self.market_analyzer = MarketAnalyzer(self.data_fetcher)
        
        # Dados em tempo real
        self.market_data = {}
        self.portfolio_data = {}
        self.signals_history = []
        
        # Configurar layout
        self.setup_layout()
        self.setup_callbacks()
        
        # Iniciar threads
        self.running = False
        self.data_thread = None
        
        logger.info("🌐 Dashboard web inicializado")
    
    def setup_layout(self):
        """Configura layout do dashboard"""
        self.app.layout = dbc.Container([
            # Header
            dbc.Row([
                dbc.Col([
                    html.H1("📊 Quantum Doge Trading Dashboard", 
                           className="text-center mb-4",
                           style={'color': '#00ffcc'})
                ], width=12)
            ]),
            
            # Status Row
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("🎯 Status do Sistema"),
                        dbc.CardBody([
                            html.H4("🟢 ONLINE", id="system-status", 
                                   className="text-success"),
                            html.P("Modo: " + ("TESTNET" if Config.TESTNET_MODE else "PRODUÇÃO"),
                                  id="trading-mode"),
                            html.P("Última atualização: ", id="last-update")
                        ])
                    ])
                ], width=3),
                
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("💰 Portfólio"),
                        dbc.CardBody([
                            html.H4(id="usdt-balance", className="text-info"),
                            html.P(id="doge-balance"),
                            html.P(id="total-pnl", className="text-success")
                        ])
                    ])
                ], width=3),
                
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("📊 Posição Atual"),
                        dbc.CardBody([
                            html.H4(id="position-status", className="text-warning"),
                            html.P(id="position-size"),
                            html.P(id="current-pnl")
                        ])
                    ])
                ], width=3),
                
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("⚡ Estatísticas"),
                        dbc.CardBody([
                            html.P(id="win-rate"),
                            html.P(id="total-trades"),
                            html.P(id="daily-pnl")
                        ])
                    ])
                ], width=3)
            ], className="mb-4"),
            
            # Gráficos
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("📈 Preço DOGE/USDT"),
                        dbc.CardBody([
                            dcc.Graph(id="price-chart"),
                            dcc.Interval(id="price-update", interval=5000)
                        ])
                    ])
                ], width=8),
                
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("📊 Análise Técnica"),
                        dbc.CardBody([
                            dcc.Graph(id="indicators-chart"),
                            html.Div(id="technical-signals")
                        ])
                    ])
                ], width=4)
            ], className="mb-4"),
            
            # Análise de Mercado
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("🎯 Análise de Mercado"),
                        dbc.CardBody([
                            html.Div(id="market-analysis"),
                            dcc.Interval(id="analysis-update", interval=10000)
                        ])
                    ])
                ], width=6),
                
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("📋 Sinais Recentes"),
                        dbc.CardBody([
                            html.Div(id="recent-signals"),
                            dcc.Interval(id="signals-update", interval=3000)
                        ])
                    ])
                ], width=6)
            ]),
            
            # Controles
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader("🎮 Controles"),
                        dbc.CardBody([
                            dbc.Button("🚨 Venda de Emergência", 
                                      id="emergency-sell", 
                                      color="danger",
                                      className="me-2"),
                            dbc.Button("🔄 Atualizar Dados", 
                                      id="refresh-data",
                                      color="info",
                                      className="me-2"),
                            dbc.Switch(
                                id="auto-trading-switch",
                                label="Trading Automático",
                                value=False
                            )
                        ])
                    ])
                ], width=12)
            ], className="mt-4")
        ], fluid=True, style={'backgroundColor': '#0f0f23'})
    
    def setup_callbacks(self):
        """Configura callbacks do Dash"""
        
        @self.app.callback(
            [Output("system-status", "children"),
             Output("trading-mode", "children"),
             Output("last-update", "children")],
            [Input("price-update", "n_intervals")]
        )
        def update_system_status(n):
            mode = "TESTNET" if Config.TESTNET_MODE else "PRODUÇÃO"
            mode_color = "🟡" if Config.TESTNET_MODE else "🔴"
            last_update = datetime.now().strftime("%H:%M:%S")
            
            return [
                f"🟢 ONLINE {mode_color}",
                f"Modo: {mode}",
                f"Última atualização: {last_update}"
            ]
        
        @self.app.callback(
            [Output("usdt-balance", "children"),
             Output("doge-balance", "children"),
             Output("total-pnl", "children"),
             Output("position-status", "children"),
             Output("position-size", "children"),
             Output("current-pnl", "children"),
             Output("win-rate", "children"),
             Output("total-trades", "children"),
             Output("daily-pnl", "children")],
            [Input("price-update", "n_intervals")]
        )
        def update_portfolio(n):
            try:
                portfolio = self.trading_engine.get_portfolio_info()
                
                usdt_balance = f"${portfolio.get('usdt_balance', 0):.2f}"
                doge_balance = f"{portfolio.get('doge_balance', 0):.1f} DOGE"
                total_pnl = f"${portfolio.get('total_net_pnl', 0):.2f}"
                
                if portfolio.get('position_opened'):
                    position_status = "🟢 ABERTA"
                    position_size = f"{portfolio.get('position_size', 0):.1f} DOGE"
                    current_pnl = f"{portfolio.get('current_pnl_percent', 0):.2f}%"
                else:
                    position_status = "⚫ FECHADA"
                    position_size = "0 DOGE"
                    current_pnl = "0%"
                
                win_rate = f"Win Rate: {portfolio.get('win_rate', 0):.1f}%"
                total_trades = f"Trades: {portfolio.get('total_trades', 0)}"
                daily_pnl = f"P&L Hoje: ${portfolio.get('total_net_pnl', 0):.2f}"
                
                return [
                    usdt_balance, doge_balance, total_pnl,
                    position_status, position_size, current_pnl,
                    win_rate, total_trades, daily_pnl
                ]
                
            except Exception as e:
                logger.error(f"❌ Erro ao atualizar portfólio: {e}")
                return ["---"] * 9
        
        @self.app.callback(
            Output("price-chart", "figure"),
            [Input("price-update", "n_intervals")]
        )
        def update_price_chart(n):
            try:
                klines = self.data_fetcher.get_klines(Config.SYMBOL, '1m', 50)
                
                if not klines:
                    return self._create_empty_figure("Aguardando dados...")
                
                # Processar dados
                times = []
                opens, highs, lows, closes = [], [], [], []
                
                for kline in klines:
                    times.append(datetime.fromtimestamp(kline[0] / 1000))
                    opens.append(float(kline[1]))
                    highs.append(float(kline[2]))
                    lows.append(float(kline[3]))
                    closes.append(float(kline[4]))
                
                # Criar gráfico de candles
                fig = go.Figure(data=[
                    go.Candlestick(
                        x=times,
                        open=opens,
                        high=highs,
                        low=lows,
                        close=closes,
                        name="DOGE/USDT"
                    )
                ])
                
                # Adicionar média móvel
                if len(closes) >= 20:
                    sma_20 = pd.Series(closes).rolling(window=20).mean()
                    fig.add_trace(go.Scatter(
                        x=times,
                        y=sma_20,
                        mode='lines',
                        name='SMA 20',
                        line=dict(color='orange', width=2)
                    ))
                
                # Configurar layout
                fig.update_layout(
                    title="DOGE/USDT - Candlestick Chart",
                    xaxis_title="Tempo",
                    yaxis_title="Preço (USDT)",
                    template="plotly_dark",
                    plot_bgcolor='#1a1a2e',
                    paper_bgcolor='#0f0f23',
                    font=dict(color='#00ffcc'),
                    height=400
                )
                
                return fig
                
            except Exception as e:
                logger.error(f"❌ Erro no gráfico de preço: {e}")
                return self._create_empty_figure(f"Erro: {str(e)[:50]}")
    
    def _create_empty_figure(self, message):
        """Cria figura vazia com mensagem"""
        fig = go.Figure()
        fig.add_annotation(
            text=message,
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=16, color="white")
        )
        fig.update_layout(
            template="plotly_dark",
            plot_bgcolor='#1a1a2e',
            paper_bgcolor='#0f0f23',
            height=400
        )
        return fig
    
    def start(self, host='127.0.0.1', port=8050):
        """Inicia o servidor do dashboard"""
        try:
            # Iniciar componentes
            self.data_fetcher.start()
            self.trading_engine.start()
            
            # Iniciar thread de dados
            self.running = True
            self.data_thread = threading.Thread(target=self._data_update_loop, daemon=True)
            self.data_thread.start()
            
            logger.info(f"🌐 Dashboard iniciado em http://{host}:{port}")
            self.app.run_server(host=host, port=port, debug=False)
            
        except Exception as e:
            logger.error(f"❌ Erro ao iniciar dashboard: {e}")
    
    def stop(self):
        """Para o dashboard"""
        self.running = False
        self.trading_engine.stop()
        self.data_fetcher.stop()
        
        if self.data_thread:
            self.data_thread.join(timeout=3)
        
        logger.info("🛑 Dashboard parado")
    
    def _data_update_loop(self):
        """Loop de atualização de dados em background"""
        while self.running:
            try:
                # Atualizar dados de mercado
                self.market_data = self.market_analyzer.analyze_market_conditions()
                
                # Atualizar portfólio
                self.portfolio_data = self.trading_engine.get_portfolio_info()
                
                # Coletar sinais recentes
                if hasattr(self.trading_engine, 'last_analysis'):
                    if self.trading_engine.last_analysis:
                        self.signals_history.append({
                            'timestamp': datetime.now(),
                            'signal': self.trading_engine.last_analysis.get('signal', {}),
                            'indicators': self.trading_engine.last_analysis.get('indicators', {})
                        })
                
                # Manter apenas últimos 50 sinais
                if len(self.signals_history) > 50:
                    self.signals_history = self.signals_history[-50:]
                
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"❌ Erro no loop de dados: {e}")
                time.sleep(5)

# Para executar o dashboard
if __name__ == "__main__":
    dashboard = TradingDashboard()
    dashboard.start()