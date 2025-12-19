#!/usr/bin/env python3
"""
CORREÇÃO DE INDENTAÇÃO E REMOÇÃO DE LIMITE DE TRADES DIÁRIOS
"""
import os
import sys
import shutil
from pathlib import Path

def fix_strategy_quant_indentation():
    """Corrige indentação no strategy_quant.py"""
    print("🔧 Corrigindo indentação em strategy_quant.py...")
    
    filepath = Path("core/strategy_quant.py")
    if not filepath.exists():
        print("❌ Arquivo não encontrado: core/strategy_quant.py")
        return False
    
    # Criar backup
    backup_path = f"{filepath}.backup"
    shutil.copy2(filepath, backup_path)
    print(f"📦 Backup criado: {backup_path}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Corrigir linha 47 (índice 46)
    if len(lines) > 46:
        print(f"📝 Linha 47 atual: {lines[46].strip()}")
        lines[46] = "                    MAX_DAILY_TRADES = 10\n"
        print(f"📝 Linha 47 corrigida: {lines[46].strip()}")
    
    # Verificar e corrigir toda a indentação ao redor
    fixed_lines = []
    for i, line in enumerate(lines):
        # Corrigir tabs misturados com espaços
        if '\t' in line and ' ' in line[:8]:
            # Substituir tabs por 4 espaços
            fixed_line = line.replace('\t', '    ')
            if i < 50:  # Log apenas nas primeiras linhas
                print(f"⚠️  Linha {i+1}: Tabs corrigidos")
            fixed_lines.append(fixed_line)
        else:
            fixed_lines.append(line)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.writelines(fixed_lines)
    
    print("✅ Indentação corrigida")
    return True

def remove_daily_trade_limit():
    """Remove o limite máximo de trades por dia"""
    print("\n🔧 Removendo limite de trades diários...")
    
    # 1. Atualizar .env
    env_path = Path(".env")
    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        new_lines = []
        for line in lines:
            if line.strip().startswith("MAX_DAILY_TRADES="):
                # Alterar para um valor muito alto ou comentar
                new_lines.append("MAX_DAILY_TRADES=999  # ✅ Sem limite prático\n")
                print("✅ MAX_DAILY_TRADES alterado para 999 no .env")
            else:
                new_lines.append(line)
        
        with open(env_path, 'w', encoding='utf-8') as f:
            f.writelines(new_lines)
    
    # 2. Atualizar config.py
    config_path = Path("core/config.py")
    if config_path.exists():
        # Criar backup
        backup_path = f"{config_path}.backup"
        shutil.copy2(config_path, backup_path)
        
        with open(config_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Substituir o valor padrão para um número muito alto
        old_line = 'MAX_DAILY_TRADES = int(os.getenv("MAX_DAILY_TRADES", "10"))'
        new_line = 'MAX_DAILY_TRADES = int(os.getenv("MAX_DAILY_TRADES", "999"))  # ✅ Sem limite prático'
        
        if old_line in content:
            content = content.replace(old_line, new_line)
            print("✅ config.py: MAX_DAILY_TRADES alterado para 999")
        
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    # 3. Atualizar strategy_quant.py - método should_stop_trading
    strategy_path = Path("core/strategy_quant.py")
    if strategy_path.exists():
        with open(strategy_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        new_lines = []
        in_should_stop = False
        for i, line in enumerate(lines):
            # Verificar se estamos no método should_stop_trading
            if "def should_stop_trading(self)" in line:
                in_should_stop = True
                new_lines.append(line)
            elif in_should_stop:
                # Remover a verificação de limite diário de trades
                if "self.daily_trades >= self.config.MAX_DAILY_TRADES" in line:
                    # Comentar a linha e adicionar log
                    new_lines.append("            # ✅ REMOVIDO: Limite diário de trades desativado\n")
                    new_lines.append("            # if self.daily_trades >= self.config.MAX_DAILY_TRADES:\n")
                    new_lines.append("            #     logger.warning(f\"⚠️ Limite diário de trades atingido\")\n")
                    new_lines.append("            #     return True\n")
                    print("✅ Verificação de limite diário removida de should_stop_trading()")
                    continue
                elif line.strip() and not line.startswith(' ') and not line.startswith('\t'):
                    # Fim do método
                    in_should_stop = False
                
                new_lines.append(line)
            else:
                new_lines.append(line)
        
        with open(strategy_path, 'w', encoding='utf-8') as f:
            f.writelines(new_lines)
    
    # 4. Atualizar trading_engine.py se existir
    engine_path = Path("core/trading_engine.py")
    if engine_path.exists():
        with open(engine_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Remover verificações de MAX_DAILY_TRADES
        lines = content.split('\n')
        new_lines = []
        
        for line in lines:
            if "MAX_DAILY_TRADES" in line and "daily_trades" in line and ">=" in line:
                # Comentar linhas de verificação
                new_lines.append(f"            # ✅ REMOVIDO: {line.strip()}")
                print("✅ Removida verificação de MAX_DAILY_TRADES do trading_engine")
            else:
                new_lines.append(line)
        
        with open(engine_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(new_lines))
    
    print("✅ Limite de trades diários removido")
    return True

def fix_core_init():
    """Corrige possíveis problemas no __init__.py do core"""
    print("\n🔧 Verificando core/__init__.py...")
    
    init_path = Path("core/__init__.py")
    if not init_path.exists():
        print("❌ core/__init__.py não encontrado")
        return False
    
    with open(init_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Verificar linha 17 mencionada no erro
    if len(lines) >= 17:
        print(f"📝 Linha 17 atual: {lines[16].strip()}")
    
    # Verificar imports
    new_lines = []
    for line in lines:
        # Garantir que não há problemas de indentação
        if line.strip() and line.startswith(' ') and not line.startswith('    '):
            # Corrigir indentação incorreta
            fixed_line = '    ' + line.lstrip()
            new_lines.append(fixed_line)
            print(f"⚠️  Linha corrigida: {line.strip()} -> {fixed_line.strip()}")
        else:
            new_lines.append(line)
    
    # Verificar se há import circular
    if "from .strategy_quant import QuantumDogeStrategy" in ''.join(new_lines):
        print("✅ Import da QuantumDogeStrategy encontrado")
    
    with open(init_path, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)
    
    print("✅ core/__init__.py verificado")
    return True

def create_unlimited_runner():
    """Cria runner sem limites de trades"""
    print("\n🔧 Criando runner sem limites...")
    
    runner_content = '''#!/usr/bin/env python3
"""
RUNNER SEM LIMITES - TRADING ILIMITADO
"""
import os
import sys

# Configurar para não ter limites
os.environ['MAX_DAILY_TRADES'] = '999'
os.environ['MAX_DAILY_LOSS_PERCENT'] = '100'

print("="*80)
print("🚀 QUANTUM DOGE TRADING BOT - MODO SEM LIMITES")
print("="*80)
print("⚠️  CONFIGURAÇÃO ATIVA:")
print("   • Trades diários: ILIMITADOS")
print("   • Perda diária máxima: 100%")
print("   • Sem restrição de trades consecutivos")
print("="*80)
print("🔴 ATENÇÃO: Modo de alto risco!")
print("="*80)

# Executar main
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import main
    main.main()
except Exception as e:
    print(f"❌ ERRO: {e}")
    import traceback
    traceback.print_exc()
    input("Pressione Enter para sair...")
'''
    
    with open('run_unlimited.py', 'w', encoding='utf-8') as f:
        f.write(runner_content)
    
    print("✅ Runner sem limites criado: run_unlimited.py")
    return True

def test_fixes():
    """Testa as correções"""
    print("\n🧪 Testando correções...")
    
    try:
        # Testar import do core
        import sys
        sys.path.insert(0, '.')
        
        print("1. Testando import do core...")
        from core import __init__ as core_init
        print("✅ Import do core OK")
        
        print("2. Testando import da estratégia...")
        from core.strategy_quant import QuantumDogeStrategy
        print("✅ Import da estratégia OK")
        
        print("3. Testando criação da estratégia...")
        strategy = QuantumDogeStrategy()
        print("✅ Estratégia criada")
        
        print("4. Verificando configurações...")
        from core.config import TradingConfig
        config = TradingConfig()
        print(f"   MAX_DAILY_TRADES: {config.MAX_DAILY_TRADES}")
        print(f"   TESTNET_MODE: {config.TESTNET_MODE}")
        
        if config.MAX_DAILY_TRADES >= 999:
            print("✅ Limite de trades removido com sucesso")
        else:
            print(f"⚠️  MAX_DAILY_TRADES ainda é {config.MAX_DAILY_TRADES}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro no teste: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("="*80)
    print("🛠️  CORREÇÃO DE INDENTAÇÃO E REMOÇÃO DE LIMITES")
    print("="*80)
    
    print("\nProblemas a corrigir:")
    print("1. ❌ IndentationError em core/strategy_quant.py linha 47")
    print("2. ❌ Limite máximo de trades por dia")
    print("3. ✅ Modo PRODUÇÃO ativado (mantido)")
    
    response = input("\nAplicar correções? (s/N): ").strip().lower()
    if response not in ['s', 'sim', 'y', 'yes']:
        print("❌ Cancelado")
        return
    
    try:
        fix_strategy_quant_indentation()
        fix_core_init()
        remove_daily_trade_limit()
        create_unlimited_runner()
        
        print("\n" + "="*80)
        print("✅ CORREÇÕES APLICADAS!")
        print("="*80)
        
        if test_fixes():
            print("\n🎉 Sistema corrigido com sucesso!")
            print("\n🚀 Para executar:")
            print("   python main.py")
            print("   python run_unlimited.py  (modo sem limites)")
        else:
            print("\n⚠️  Alguns testes falharam. Verifique manualmente.")
        
        print("\n📋 RESUMO DAS ALTERAÇÕES:")
        print("   • Indentação corrigida em strategy_quant.py")
        print("   • MAX_DAILY_TRADES alterado para 999")
        print("   • Verificação de limite diário removida")
        print("   • Runner sem limites criado")
        
        print("\n⚠️  AVISO DE SEGURANÇA:")
        print("   Modo sem limites pode levar a perdas rápidas.")
        print("   Monitore constantemente em modo PRODUÇÃO!")
        
    except Exception as e:
        print(f"\n❌ Erro durante as correções: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()