"""
Script para iniciar monitoramento de Twitter independente
"""
import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.twitter_monitor import TwitterMonitor

async def main():
    """Executa monitoramento de Twitter em tempo real"""
    print("🚀 Iniciando Twitter Monitor...")
    
    monitor = TwitterMonitor()
    
    print(f"🔍 Monitorando: {', '.join(monitor.keywords)}")
    print(f"👥 Contas importantes: {', '.join(monitor.important_accounts[:3])}...")
    
    try:
        # Executar monitoramento contínuo
        await monitor.continuous_monitoring()
    except KeyboardInterrupt:
        print("\n🛑 Monitoramento interrompido pelo usuário")
    except Exception as e:
        print(f"❌ Erro: {e}")

if __name__ == "__main__":
    asyncio.run(main())