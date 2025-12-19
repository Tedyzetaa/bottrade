"""
Dashboard para monitoramento de Twitter em tempo real
"""
import tkinter as tk
from tkinter import ttk, scrolledtext
import asyncio
from datetime import datetime
import threading

class TwitterDashboard:
    """Dashboard para monitoramento de sentimentos do Twitter"""
    
    def __init__(self, root, twitter_monitor):
        self.root = root
        self.twitter_monitor = twitter_monitor
        
        self.setup_ui()
        self.update_interval = 5000  # ms
        self.update_dashboard()
    
    def setup_ui(self):
        """Configura interface do dashboard"""
        self.root.title("Twitter Sentiment Dashboard")
        self.root.geometry("1200x800")
        
        # Frame principal
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Topo - Métricas principais
        metrics_frame = ttk.LabelFrame(main_frame, text="Métricas de Sentimento", padding="10")
        metrics_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Score de sentimento
        ttk.Label(metrics_frame, text="Score Atual:").grid(row=0, column=0, sticky=tk.W)
        self.sentiment_score_var = tk.StringVar(value="0.00")
        ttk.Label(metrics_frame, textvariable=self.sentiment_score_var, 
                 font=("Arial", 24, "bold")).grid(row=0, column=1, sticky=tk.W, padx=(10, 0))
        
        # Nível de sentimento
        ttk.Label(metrics_frame, text="Nível:").grid(row=1, column=0, sticky=tk.W)
        self.sentiment_level_var = tk.StringVar(value="NEUTRAL")
        sentiment_label = ttk.Label(metrics_frame, textvariable=self.sentiment_level_var,
                                   font=("Arial", 18, "bold"))
        sentiment_label.grid(row=1, column=1, sticky=tk.W, padx=(10, 0))
        
        # Frame de eventos
        events_frame = ttk.LabelFrame(main_frame, text="Eventos Detectados", padding="10")
        events_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # Lista de eventos
        self.events_text = scrolledtext.ScrolledText(events_frame, height=10, width=50)
        self.events_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Frame de tweets
        tweets_frame = ttk.LabelFrame(main_frame, text="Tweets Relevantes", padding="10")
        tweets_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10), padx=(10, 0))
        
        # Lista de tweets
        self.tweets_text = scrolledtext.ScrolledText(tweets_frame, height=10, width=70)
        self.tweets_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Frame de estatísticas
        stats_frame = ttk.LabelFrame(main_frame, text="Estatísticas", padding="10")
        stats_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Estatísticas
        stats_grid = ttk.Frame(stats_frame)
        stats_grid.grid(row=0, column=0, sticky=(tk.W, tk.E))
        
        stats_labels = [
            ("Volume de Tweets:", "tweet_volume"),
            ("Tweets Relevantes:", "relevant_tweets"),
            ("Ratio Bullish:", "bullish_ratio"),
            ("Momentum:", "momentum"),
            ("Confiança:", "confidence"),
            ("Última Atualização:", "last_update")
        ]
        
        self.stats_vars = {}
        for i, (label, key) in enumerate(stats_labels):
            ttk.Label(stats_grid, text=label).grid(row=i, column=0, sticky=tk.W, pady=2)
            var = tk.StringVar(value="---")
            ttk.Label(stats_grid, textvariable=var, font=("Arial", 10, "bold")).grid(
                row=i, column=1, sticky=tk.W, padx=(10, 20), pady=2)
            self.stats_vars[key] = var
        
        # Botões de controle
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E))
        
        ttk.Button(control_frame, text="Atualizar Agora", 
                  command=self.force_update).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(control_frame, text="Exportar Dados",
                  command=self.export_data).pack(side=tk.LEFT)
        
        # Configurar expansão
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=2)
        main_frame.rowconfigure(1, weight=1)
        
        events_frame.columnconfigure(0, weight=1)
        events_frame.rowconfigure(0, weight=1)
        tweets_frame.columnconfigure(0, weight=1)
        tweets_frame.rowconfigure(0, weight=1)
    
    def update_dashboard(self):
        """Atualiza o dashboard com dados mais recentes"""
        try:
            # Obter dados do monitor
            if hasattr(self.twitter_monitor, 'get_sentiment_for_trading'):
                sentiment_data = self.twitter_monitor.get_sentiment_for_trading()
                
                # Atualizar métricas
                self.sentiment_score_var.set(f"{sentiment_data.get('sentiment_score', 0):.3f}")
                
                level = sentiment_data.get('sentiment_level', 'NEUTRAL')
                self.sentiment_level_var.set(level)
                
                # Atualizar estatísticas
                self.stats_vars['tweet_volume'].set(
                    f"{len(self.twitter_monitor.tweet_history)}"
                )
                self.stats_vars['relevant_tweets'].set(
                    f"{sum(1 for t in self.twitter_monitor.tweet_history if t.relevance_score > 0.3)}"
                )
                self.stats_vars['bullish_ratio'].set(
                    f"{self.calculate_bullish_ratio():.1%}"
                )
                self.stats_vars['momentum'].set(
                    f"{sentiment_data.get('momentum', 0):.4f}"
                )
                self.stats_vars['confidence'].set(
                    f"{sentiment_data.get('confidence', 0):.1%}"
                )
                self.stats_vars['last_update'].set(
                    datetime.now().strftime("%H:%M:%S")
                )
                
                # Atualizar eventos
                self.update_events_display()
                
                # Atualizar tweets
                self.update_tweets_display()
                
        except Exception as e:
            print(f"Erro ao atualizar dashboard: {e}")
        
        # Agendar próxima atualização
        self.root.after(self.update_interval, self.update_dashboard)
    
    def calculate_bullish_ratio(self) -> float:
        """Calcula ratio de tweets bullish"""
        if not hasattr(self.twitter_monitor, 'tweet_history'):
            return 0.5
        
        tweets = list(self.twitter_monitor.tweet_history)[-100:]  # Últimos 100 tweets
        if not tweets:
            return 0.5
        
        bullish = sum(1 for t in tweets if t.sentiment_score > 0.1)
        bearish = sum(1 for t in tweets if t.sentiment_score < -0.1)
        total = bullish + bearish
        
        return bullish / total if total > 0 else 0.5
    
    def update_events_display(self):
        """Atualiza display de eventos"""
        self.events_text.delete(1.0, tk.END)
        
        if hasattr(self.twitter_monitor, 'detected_events'):
            events = list(self.twitter_monitor.detected_events)[-10:]  # Últimos 10 eventos
            
            for event in reversed(events):
                timestamp = event.get('timestamp', datetime.now()).strftime("%H:%M:%S")
                message = event.get('message', '')
                severity = event.get('severity', 'INFO')
                
                self.events_text.insert(tk.END, f"[{timestamp}] [{severity}] {message}\n\n")
    
    def update_tweets_display(self):
        """Atualiza display de tweets"""
        self.tweets_text.delete(1.0, tk.END)
        
        if hasattr(self.twitter_monitor, 'get_top_tweets'):
            # Obter tweets do histórico
            tweets = list(self.twitter_monitor.tweet_history)[-50:]  # Últimos 50 tweets
            
            # Obter top 5
            top_tweets = self.twitter_monitor.get_top_tweets(tweets, top_n=5)
            
            for i, tweet in enumerate(top_tweets, 1):
                sentiment_emoji = "📈" if tweet['sentiment'] > 0 else "📉" if tweet['sentiment'] < 0 else "➖"
                
                self.tweets_text.insert(tk.END, 
                    f"{i}. {sentiment_emoji} @{tweet['user']}:\n"
                    f"   {tweet['text']}\n"
                    f"   👍 {tweet['likes']} | 🔁 {tweet['retweets']} | "
                    f"Score: {tweet['sentiment']:.3f}\n\n"
                )
    
    def force_update(self):
        """Força atualização imediata"""
        if hasattr(self.twitter_monitor, 'monitor'):
            # Executar em thread separada para não bloquear UI
            threading.Thread(target=self._run_monitor_async, daemon=True).start()
    
    def _run_monitor_async(self):
        """Executa monitoramento assíncrono em thread separada"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            loop.run_until_complete(self.twitter_monitor.monitor())
        except Exception as e:
            print(f"Erro no monitoramento: {e}")
        finally:
            loop.close()
    
    def export_data(self):
        """Exporta dados para arquivo"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"twitter_sentiment_{timestamp}.json"
            
            data = {
                'timestamp': datetime.now().isoformat(),
                'sentiment': self.twitter_monitor.get_sentiment_for_trading(),
                'recent_tweets': [
                    {
                        'text': t.text[:200],
                        'user': t.user,
                        'sentiment': float(t.sentiment_score),
                        'timestamp': t.timestamp.isoformat()
                    }
                    for t in list(self.twitter_monitor.tweet_history)[-20:]
                ],
                'events': [
                    {
                        'type': e.get('type'),
                        'message': e.get('message'),
                        'timestamp': e.get('timestamp').isoformat() if e.get('timestamp') else None
                    }
                    for e in list(self.twitter_monitor.detected_events)[-10:]
                ]
            }
            
            import json
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            print(f"✅ Dados exportados para: {filename}")
            
        except Exception as e:
            print(f"❌ Erro ao exportar dados: {e}")