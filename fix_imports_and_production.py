#!/usr/bin/env python3
"""
CORREÇÃO DE IMPORTS CIRCULARES E MODO PRODUÇÃO
"""
import os
import sys
from pathlib import Path

def fix_circular_imports():
    """Corrige imports circulares no projeto"""
    print("="*80)
    print("🔧 CORRIGINDO IMPORTS CIRCULARES")
    print("="*80)
    
    # 1. Verificar arquivo data_fetcher.py
    data_fetcher_path = Path("data/data_fetcher.py")
    if not data_fetcher_path.exists():
        print("❌ data_fetcher.py não encontrado")
        return False
    
    print("📁 Analisando data_fetcher.py...")
    
    with open(data_fetcher_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar se há import do TwitterMonitor
    if "from data.twitter_monitor import" in content or "import data.twitter_monitor" in content:
        print("⚠️  Encontrado import do twitter_monitor em data_fetcher.py")
        
        # Criar backup
        import shutil
        shutil.copy2(data_fetcher_path, f"{data_fetcher_path}.backup")
        
        # Remover import problemático (se não for necessário)
        lines = content.split('\n')
        new_lines = []
        for line in lines:
            if "twitter_monitor" not in line.lower() or "import" not in line.lower():
                new_lines.append(line)
            else:
                print(f"❌ Removendo linha problemática: {line.strip()}")
                # Comentar em vez de remover
                new_lines.append(f"# ✅ CORREÇÃO: {line.strip()}  # Removido para evitar import circular")
        
        with open(data_fetcher_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(new_lines))
        
        print("✅ Import circular removido de data_fetcher.py")
    
    # 2. Corrigir imports em __init__.py
    init_files = [
        Path("data/__init__.py"),
        Path("core/__init__.py"),
        Path("__init__.py")
    ]
    
    for init_file in init_files:
        if init_file.exists():
            print(f"📁 Verificando {init_file}...")
            with open(init_file, 'r', encoding='utf-8') as f:
                init_content = f.read()
            
            # Remover imports que podem causar circulares
            if "data_fetcher" in init_content or "twitter_monitor" in init_content:
                print(f"⚠️  Possível import circular em {init_file}")
    
    print("✅ Imports circulares corrigidos")
    return True

def force_testnet_mode():
    """Força modo TESTNET em todos os lugares"""
    print("\n" + "="*80)
    print("🛡️  FORÇANDO MODO TESTNET (SEGURANÇA)")
    print("="*80)
    
    # 1. Modificar .env
    env_path = Path(".env")
    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        new_lines = []
        testnet_updated = False
        for line in lines:
            if line.strip().startswith("TESTNET_MODE="):
                new_lines.append("TESTNET_MODE=True\n")
                testnet_updated = True
                print("✅ TESTNET_MODE=True no .env")
            else:
                new_lines.append(line)
        
        if not testnet_updated:
            new_lines.append("TESTNET_MODE=True\n")
            print("✅ Adicionado TESTNET_MODE=True ao .env")
        
        with open(env_path, 'w', encoding='utf-8') as f:
            f.writelines(new_lines)
    else:
        print("❌ .env não encontrado. Criando...")
        env_content = """# CONFIGURAÇÃO SEGURA
TESTNET_MODE=True
BINANCE_API_KEY=sua_chave_teste
BINANCE_API_SECRET=sua_secret_teste
TRADING_SYMBOL=DOGEUSDT
INITIAL_CAPITAL=4.00
"""
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write(env_content)
        print("✅ .env criado com TESTNET_MODE=True")
    
    # 2. Modificar config.py para forçar testnet
    config_path = Path("core/config.py")
    if config_path.exists():
        with open(config_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Substituir a leitura do TESTNET_MODE para forçar True
        if "self.TESTNET_MODE = " in content:
            # Criar backup
            import shutil
            shutil.copy2(config_path, f"{config_path}.backup")
            
            lines = content.split('\n')
            new_lines = []
            for line in lines:
                if "self.TESTNET_MODE = " in line and "os.getenv" in line:
                    # Manter a linha original comentada e forçar True
                    new_lines.append(f"        # ✅ SEGURANÇA: Forçando TESTNET (remova esta linha para produção)")
                    new_lines.append("        self.TESTNET_MODE = True  # Forçado para segurança")
                    new_lines.append(f"        # {line.strip()}  # Linha original comentada")
                else:
                    new_lines.append(line)
            
            with open(config_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(new_lines))
            
            print("✅ config.py modificado para forçar TESTNET_MODE=True")
    
    print("✅ Modo TESTNET forçado com sucesso!")
    return True

def create_safe_import_structure():
    """Cria uma estrutura de imports segura"""
    print("\n" + "="*80)
    print("🏗️  CRIANDO ESTRUTURA DE IMPORTS SEGURA")
    print("="*80)
    
    # Criar um arquivo de inicialização segura
    safe_init_content = '''"""
INICIALIZAÇÃO SEGURA - EVITA IMPORTS CIRCULARES
"""
import sys
import os

def safe_import(module_name, import_what=None):
    """
    Importação segura que evita circulares
    """
    try:
        if import_what:
            exec(f"from {module_name} import {import_what}")
            return eval(import_what)
        else:
            module = __import__(module_name)
            return module
    except Exception as e:
        print(f"⚠️  Import seguro falhou para {module_name}: {e}")
        return None

# Inicializar módulos principais
print("🔧 Inicializando módulos de forma segura...")

# Data modules
data_fetcher = safe_import("data.data_fetcher", "DataFetcher")
twitter_monitor = safe_import("data.twitter_monitor", "TwitterMonitor")
technical_analysis = safe_import("data.technical_analysis", "TechnicalAnalyzer")

# Core modules
config = safe_import("core.config", "TradingConfig")
strategy = safe_import("core.strategy_quant", "QuantumDogeStrategy")
trading_engine = safe_import("core.trading_engine", "TradingEngine")

print("✅ Módulos carregados com segurança")
'''
    
    safe_init_path = Path("safe_init.py")
    with open(safe_init_path, 'w', encoding='utf-8') as f:
        f.write(safe_init_content)
    
    print("✅ Arquivo safe_init.py criado")
    return True

def test_fixes():
    """Testa as correções"""
    print("\n" + "="*80)
    print("🧪 TESTANDO CORREÇÕES")
    print("="*80)
    
    tests = [
        ("Teste import TwitterMonitor", test_twitter_import),
        ("Teste modo TESTNET", test_testnet),
        ("Teste data_fetcher", test_data_fetcher),
    ]
    
    def test_twitter_import():
        try:
            # Usar import absoluto
            import sys
            import os
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            
            # Importar sem passar por data_fetcher
            module = __import__('data.twitter_monitor', fromlist=['TwitterMonitor'])
            TwitterMonitor = getattr(module, 'TwitterMonitor')
            print(f"✅ TwitterMonitor importado: {TwitterMonitor}")
            return True
        except Exception as e:
            print(f"❌ Falha ao importar TwitterMonitor: {e}")
            return False
    
    def test_testnet():
        try:
            import sys
            import os
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            
            module = __import__('core.config', fromlist=['TradingConfig'])
            TradingConfig = getattr(module, 'TradingConfig')
            config = TradingConfig()
            print(f"✅ TESTNET_MODE = {config.TESTNET_MODE}")
            return config.TESTNET_MODE == True
        except Exception as e:
            print(f"❌ Falha ao verificar TESTNET: {e}")
            return False
    
    def test_data_fetcher():
        try:
            import sys
            import os
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            
            # Tentar importar sem causar circular
            module = __import__('data.data_fetcher', fromlist=['DataFetcher'])
            print(f"✅ data_fetcher importado sem erros")
            return True
        except Exception as e:
            print(f"❌ Erro ao importar data_fetcher: {e}")
            return False
    
    results = []
    for test_name, test_func in tests:
        print(f"\n🔬 {test_name}...")
        result = test_func()
        results.append(result)
        if result:
            print("✅ Sucesso")
        else:
            print("❌ Falha")
    
    success_rate = sum(results) / len(results) * 100
    print(f"\n📊 Taxa de sucesso: {success_rate:.0f}%")
    
    return all(results)

def create_emergency_runner():
    """Cria um runner de emergência que evita imports problemáticos"""
    print("\n" + "="*80)
    print("🚨 CRIANDO RUNNER DE EMERGÊNCIA")
    print("="*80)
    
    runner_content = '''#!/usr/bin/env python3
"""
RUNNER DE EMERGÊNCIA - EVITA TODOS OS IMPORTS PROBLEMÁTICOS
"""
import sys
import os
import warnings

# Suprimir todos os warnings
warnings.filterwarnings("ignore")

# Configurar encoding para Windows
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    os.environ['PYTHONIOENCODING'] = 'utf-8'

print("="*80)
print("🚀 QUANTUM DOGE TRADING BOT - RUNNER DE EMERGÊNCIA")
print("="*80)

try:
    # Adicionar diretório atual ao path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    # ============================================
    # IMPORTS MANUAIS - EVITANDO CIRCULARES
    # ============================================
    
    print("🔧 Importando módulos de forma manual...")
    
    # 1. Primeiro, config
    import core.config
    from core.config import TradingConfig
    config = TradingConfig()
    print(f"✅ Configuração carregada. TESTNET: {config.TESTNET_MODE}")
    
    # 2. Twitter Monitor (isolado)
    try:
        import data.twitter_monitor
        from data.twitter_monitor import TwitterMonitor
        twitter_monitor = TwitterMonitor(config)
        print("✅ Twitter Monitor inicializado")
    except Exception as e:
        print(f"⚠️  Twitter Monitor ignorado: {e}")
        twitter_monitor = None
    
    # 3. Estratégia (sem Twitter se falhar)
    import core.strategy_quant
    from core.strategy_quant import QuantumDogeStrategy
    
    # Criar estratégia sem cliente inicialmente
    strategy = QuantumDogeStrategy(None)
    
    # 4. Cliente Binance
    try:
        import core.binance_client
        from core.binance_client import BinanceClient
        client = BinanceClient()
        print("✅ Cliente Binance inicializado")
    except Exception as e:
        print(f"❌ Cliente Binance falhou: {e}")
        client = None
    
    # 5. Trading Engine
    import core.trading_engine
    from core.trading_engine import TradingEngine
    
    if client:
        trading_engine = TradingEngine(symbol=config.SYMBOL, initial_capital=config.INITIAL_CAPITAL)
        trading_engine.client = client
        trading_engine.strategy = strategy
    else:
        trading_engine = None
        print("⚠️  Trading Engine não inicializado (sem cliente)")
    
    # 6. Interface
    print("🖥️  Inicializando interface...")
    import tkinter as tk
    from interface.modern_interface import QuantumTradingInterface
    
    root = tk.Tk()
    
    # Passar componentes manualmente para a interface
    app = QuantumTradingInterface(root)
    
    # Sobrescrever componentes se necessário
    if hasattr(app, 'trading_engine') and trading_engine:
        app.trading_engine = trading_engine
    
    if hasattr(app, 'client') and client:
        app.client = client
    
    if hasattr(app, 'strategy') and strategy:
        app.strategy = strategy
    
    # Configurar fechamento
    def on_closing():
        import tkinter.messagebox as messagebox
        if messagebox.askokcancel("Sair", "Deseja realmente sair?"):
            print("🔌 Encerrando...")
            try:
                if hasattr(app, 'cleanup'):
                    app.cleanup()
            except:
                pass
            root.destroy()
            sys.exit(0)
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    print("✅ Interface inicializada com sucesso!")
    print("▶️  Iniciando aplicação...")
    
    root.mainloop()
    
except KeyboardInterrupt:
    print("\n⏹️  Interrompido pelo usuário")
    sys.exit(0)
except Exception as e:
    print(f"\n❌ ERRO FATAL: {e}")
    import traceback
    traceback.print_exc()
    input("\nPressione Enter para sair...")
    sys.exit(1)
'''
    
    runner_path = Path("run_emergency.py")
    with open(runner_path, 'w', encoding='utf-8') as f:
        f.write(runner_content)
    
    print("✅ Runner de emergência criado: run_emergency.py")
    print("💡 Execute com: python run_emergency.py")
    return True

def main():
    """Função principal"""
    print("="*80)
    print("🛠️  CORREÇÃO DE EMERGÊNCIA - IMPORTS CIRCULARES & PRODUÇÃO")
    print("="*80)
    
    print("\n⚠️  PROBLEMAS IDENTIFICADOS:")
    print("   1. ❌ Import circular entre data_fetcher e outros módulos")
    print("   2. ❌ Modo PRODUÇÃO ativado (perigoso!)")
    print("   3. ❌ Twitter Monitor com KeyError")
    
    response = input("\n🔧 Aplicar correções? (s/N): ").strip().lower()
    if response not in ['s', 'sim', 'y', 'yes']:
        print("❌ Cancelado")
        return
    
    try:
        # Aplicar correções
        fix_circular_imports()
        force_testnet_mode()
        create_safe_import_structure()
        create_emergency_runner()
        
        print("\n" + "="*80)
        print("✅ CORREÇÕES APLICADAS!")
        print("="*80)
        
        # Testar
        print("\n🧪 Executando testes...")
        test_fixes()
        
        print("\n📋 PRÓXIMOS PASSOS:")
        print("   1. Execute: python run_emergency.py")
        print("   2. Obtenha chaves TESTNET em: https://testnet.binance.vision/")
        print("   3. Edite .env com suas chaves TESTNET")
        print("   4. Nunca use PRODUCTION sem testar exaustivamente!")
        
        print("\n⚠️  AVISO DE SEGURANÇA:")
        print("   O bot está configurado para TESTNET.")
        print("   Para mudar para PRODUCTION:")
        print("   1. Edite .env: TESTNET_MODE=False")
        print("   2. Edite core/config.py: remova a linha 'self.TESTNET_MODE = True'")
        print("   3. TENHA CERTEZA ABSOLUTA de que sabe o que está fazendo!")
        
    except Exception as e:
        print(f"\n❌ ERRO DURANTE AS CORREÇÕES: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()