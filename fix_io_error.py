#!/usr/bin/env python3
"""
CORREÇÃO RÁPIDA PARA "I/O operation on closed file"
"""
import os
import sys
from pathlib import Path

def fix_main_py():
    """Corrige o main.py para configurar encoding apenas uma vez"""
    print("🔧 Corrigindo main.py...")
    
    filepath = Path("main.py")
    if not filepath.exists():
        print("❌ main.py não encontrado")
        return False
    
    # Ler conteúdo
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Nova implementação segura
    new_content = '''"""
PONTO DE ENTRADA PRINCIPAL - ARQUITETURA OTIMIZADA
"""
import sys
import os

# ✅ CORREÇÃO CRÍTICA: Configurar encoding APENAS UMA VEZ, no início absoluto
def setup_encoding():
    """Configura encoding UTF-8 de forma segura"""
    if sys.platform == "win32":
        try:
            # Verificar se stdout não está fechado
            if not sys.stdout.closed and hasattr(sys.stdout, 'buffer'):
                import io
                # Criar novo wrapper apenas se necessário
                if not isinstance(sys.stdout, io.TextIOWrapper) or sys.stdout.encoding != 'utf-8':
                    sys.stdout = io.TextIOWrapper(
                        sys.stdout.buffer, 
                        encoding='utf-8', 
                        errors='replace'
                    )
                    sys.stderr = io.TextIOWrapper(
                        sys.stderr.buffer, 
                        encoding='utf-8', 
                        errors='replace'
                    )
        except Exception as e:
            print(f"⚠️  Aviso encoding: {e}")
    
    # Configurar variáveis de ambiente
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    os.environ['PYTHONUTF8'] = '1'

# Chamar ANTES de qualquer import
setup_encoding()

# Agora importar o resto
import tkinter as tk
from tkinter import messagebox
import logging

# Adicionar diretório raiz ao path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Importações corrigidas
try:
    from interface.modern_interface import QuantumTradingInterface
    from utils.logger import setup_logging
    from core.config import TradingConfig
except ImportError as e:
    print(f"❌ Erro de import: {e}")
    print("🔧 Verifique se todos os módulos estão instalados corretamente.")
    input("Pressione Enter para sair...")
    sys.exit(1)

def main():
    """Função principal com tratamento de erro robusto"""
    try:
        # Configurar logging
        setup_logging()
        logger = logging.getLogger(__name__)
        
        logger.info("=" * 60)
        logger.info("🚀 INICIANDO QUANTUM DOGE TRADING BOT")
        logger.info("=" * 60)
        
        # Carregar configuração
        config = TradingConfig()
        
        # Validar configuração
        if not config.validate_config():
            logger.error("❌ Configuração inválida. Verifique o arquivo .env")
            input("Pressione Enter para sair...")
            sys.exit(1)
        
        # Informações iniciais
        logger.info(f"🎯 Símbolo: {config.SYMBOL}")
        logger.info(f"💰 Capital inicial: ${config.INITIAL_CAPITAL:.2f}")
        logger.info(f"⚡ Timeframe: {config.FAST_TIMEFRAME}")
        logger.info(f"📊 Score mínimo: {config.ENTRY_SCORE_THRESHOLD}")
        
        if config.TESTNET_MODE:
            logger.info("🔧 MODO: TESTNET - Transações simuladas")
            logger.info("💡 Obtenha USDT teste: https://testnet.binance.vision/faucet-smart")
        else:
            logger.warning("🚨 🚨 🚨 MODO PRODUÇÃO ATIVADO 🚨 🚨 🚨")
            logger.warning("⚠️  Você está operando com DINHEIRO REAL!")
            logger.warning(f"💰 Capital REAL: ${config.INITIAL_CAPITAL}")
        
        # Inicializar interface
        logger.info("🖥️  Inicializando interface de trading...")
        
        root = tk.Tk()
        app = QuantumTradingInterface(root)
        
        # Configurar fechamento seguro
        def on_closing():
            if messagebox.askokcancel("Sair", "Deseja realmente sair?"):
                logger.info("🔌 Encerrando aplicação...")
                try:
                    app.cleanup()
                except:
                    pass
                root.destroy()
                sys.exit(0)
        
        root.protocol("WM_DELETE_WINDOW", on_closing)
        
        logger.info("✅ Interface inicializada com sucesso")
        logger.info("📈 Dashboard disponível em: http://localhost:8050 (se habilitado)")
        
        # Iniciar loop principal
        root.mainloop()
        
    except KeyboardInterrupt:
        logger.info("⏹️  Interrupção por usuário")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ ERRO FATAL: {e}", exc_info=True)
        input("Pressione Enter para sair...")
        sys.exit(1)

if __name__ == "__main__":
    main()
'''
    
    # Criar backup
    import shutil
    backup_path = f"{filepath}.backup"
    shutil.copy2(filepath, backup_path)
    print(f"📦 Backup criado: {backup_path}")
    
    # Escrever novo conteúdo
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print("✅ main.py corrigido")
    return True

def fix_modern_interface():
    """Remove a reconfiguração de encoding do modern_interface.py"""
    print("\n🔧 Corrigindo modern_interface.py...")
    
    filepath = Path("interface/modern_interface.py")
    if not filepath.exists():
        print("❌ modern_interface.py não encontrado")
        return False
    
    # Ler conteúdo
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Substituir as linhas problemáticas
    lines = content.split('\n')
    new_lines = []
    
    for i, line in enumerate(lines):
        # Remover a reconfiguração problemática
        if 'sys.stdout = io.TextIOWrapper' in line or 'sys.stderr = io.TextIOWrapper' in line:
            print(f"⚠️  Removendo linha problemática {i+1}: {line}")
            # Comentar a linha
            new_lines.append(f"# ✅ REMOVIDO: Encoding já configurado no main.py")
            new_lines.append(f"# {line}")
        else:
            new_lines.append(line)
    
    # Criar backup
    import shutil
    backup_path = f"{filepath}.backup"
    shutil.copy2(filepath, backup_path)
    
    # Escrever novo conteúdo
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write('\n'.join(new_lines))
    
    print("✅ modern_interface.py corrigido")
    return True

def create_safe_runner():
    """Cria um runner que evita o problema de I/O"""
    print("\n🔧 Criando runner seguro...")
    
    runner_content = '''#!/usr/bin/env python3
"""
RUNNER SEGURO - EVITA "I/O operation on closed file"
"""
import os
import sys

# Adicionar diretório atual ao path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Redirecionar para um arquivo temporário se stdout estiver fechado
if sys.stdout.closed:
    import tempfile
    temp_file = tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', delete=False, suffix='.log')
    sys.stdout = temp_file
    sys.stderr = temp_file
    print(f"⚠️  stdout estava fechado. Log redirecionado para: {temp_file.name}")

try:
    # Executar o main.py diretamente
    with open('main.py', 'r', encoding='utf-8') as f:
        code = compile(f.read(), 'main.py', 'exec')
        exec(code)
except Exception as e:
    print(f"❌ ERRO: {e}")
    import traceback
    traceback.print_exc()
    input("Pressione Enter para sair...")
'''
    
    with open('run_safe.py', 'w', encoding='utf-8') as f:
        f.write(runner_content)
    
    print("✅ Runner seguro criado: run_safe.py")
    return True

def test_fix():
    """Testa a correção"""
    print("\n🧪 Testando correção...")
    
    try:
        # Testar import do main
        import sys
        sys.path.insert(0, '.')
        
        # Simular execução
        print("✅ Teste de stdout...")
        print("🚀 Teste Unicode: 📈 📉 💰 🎯")
        
        # Testar import da interface
        try:
            from interface.modern_interface import QuantumTradingInterface
            print("✅ Import da interface OK")
            return True
        except Exception as e:
            print(f"❌ Erro ao importar interface: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Erro no teste: {e}")
        return False

def main():
    print("="*80)
    print("🛠️  CORREÇÃO PARA 'I/O operation on closed file'")
    print("="*80)
    
    print("\n📋 Problema: sys.stdout sendo reconfigurado múltiplas vezes")
    print("🔧 Solução: Centralizar configuração de encoding no main.py")
    
    response = input("\nAplicar correções? (s/N): ").strip().lower()
    if response not in ['s', 'sim', 'y', 'yes']:
        print("❌ Cancelado")
        return
    
    try:
        fix_main_py()
        fix_modern_interface()
        create_safe_runner()
        
        print("\n✅ Correções aplicadas!")
        
        # Testar
        if test_fix():
            print("\n🎉 Sistema corrigido com sucesso!")
            print("\n🚀 Para executar:")
            print("   1. python main.py  (usando correção principal)")
            print("   2. python run_safe.py  (runner alternativo)")
        else:
            print("\n⚠️  Testes falharam. Use o runner alternativo.")
            print("   python run_safe.py")
            
    except Exception as e:
        print(f"\n❌ Erro durante as correções: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()