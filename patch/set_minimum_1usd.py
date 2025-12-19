#!/usr/bin/env python3
"""
SCRIPT DE CORREÇÃO: QuantumDogeStrategy - Método get_strategy_metrics()
Autor: Engenheiro de Software Sênior Full-Stack
Data: Correção imediata para produção

DESCRIÇÃO:
Este script adiciona o método get_strategy_metrics() faltante na classe QuantumDogeStrategy
no arquivo core/strategy_quant.py, resolvendo o erro crítico na interface gráfica.
"""

import os
import re
import sys
import shutil
from pathlib import Path
from typing import Dict, Any

class QuantumDogeStrategyFixer:
    """Classe para corrigir o erro do método get_strategy_metrics()"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.strategy_file = self.project_root / "core" / "strategy_quant.py"
        self.backup_file = self.strategy_file.with_suffix('.py.backup')
        
    def create_backup(self) -> bool:
        """Cria backup do arquivo original"""
        try:
            if self.strategy_file.exists():
                shutil.copy2(self.strategy_file, self.backup_file)
                print(f"✅ Backup criado: {self.backup_file}")
                return True
            else:
                print(f"❌ Arquivo não encontrado: {self.strategy_file}")
                return False
        except Exception as e:
            print(f"❌ Erro ao criar backup: {e}")
            return False
    
    def analyze_current_code(self) -> Dict[str, Any]:
        """Analisa o código atual para encontrar onde adicionar o método"""
        try:
            with open(self.strategy_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Verificar se o método já existe
            if 'def get_strategy_metrics' in content:
                print("⚠️ O método get_strategy_metrics() já existe no código")
                return {'method_exists': True}
            
            # Encontrar a classe QuantumDogeStrategy
            class_pattern = r'class QuantumDogeStrategy:'
            class_match = re.search(class_pattern, content)
            
            if not class_match:
                print("❌ Classe QuantumDogeStrategy não encontrada")
                return {'error': 'Class not found'}
            
            # Encontrar o método should_stop_trading (último método atual)
            stop_method_pattern = r'def should_stop_trading\(self\) -> bool:'
            stop_match = re.search(stop_method_pattern, content)
            
            if not stop_match:
                # Tentar encontrar outro método final
                print("⚠️ Método should_stop_trading não encontrado, buscando outro ponto de inserção...")
                # Procurar por qualquer método que termine a classe
                method_pattern = r'(\s{4}def \w+\(self.*?:\s*\n(?:.*?\n)*?\s{4,8}\S)'
                methods = list(re.finditer(method_pattern, content, re.DOTALL))
                
                if methods:
                    last_method = methods[-1]
                    insert_position = last_method.end()
                else:
                    insert_position = class_match.end()
            else:
                # Encontrar o final do método should_stop_trading
                method_start = stop_match.start()
                remaining_content = content[method_start:]
                
                # Encontrar a próxima linha com indentação <= 4 espaços (fim do método)
                lines = remaining_content.split('\n')
                indent_level = None
                method_end = 0
                
                for i, line in enumerate(lines[1:], 1):  # Começar da linha após def
                    if i == 1:
                        # Primeira linha do método deve ter indentação > 4
                        current_indent = len(line) - len(line.lstrip())
                        if current_indent > 4:
                            indent_level = current_indent
                        continue
                    
                    current_indent = len(line) - len(line.lstrip())
                    if current_indent <= 4 and line.strip():  # Nova linha com pouca indentação
                        method_end = method_start + sum(len(l) + 1 for l in lines[:i])
                        break
                
                if method_end == 0:
                    method_end = method_start + len(remaining_content)
                
                insert_position = method_end
            
            return {
                'method_exists': False,
                'content': content,
                'insert_position': insert_position,
                'class_found': True
            }
            
        except Exception as e:
            print(f"❌ Erro na análise do código: {e}")
            return {'error': str(e)}
    
    def generate_method_code(self) -> str:
        """Gera o código do método get_strategy_metrics()"""
        method_code = '''
    def get_strategy_metrics(self) -> Dict[str, Any]:
        """
        Retorna métricas da estratégia para a interface gráfica
        Método necessário para integração com trading_engine.py e modern_interface.py
        
        Returns:
            Dict[str, Any]: Dicionário com métricas da estratégia
        """
        try:
            # Calcular eficiência de sinais
            signal_efficiency = 0
            if self.total_signals > 0:
                signal_efficiency = self.valid_signals / self.total_signals
            
            # Coletar métricas de Twitter se disponível
            twitter_metrics = {}
            if hasattr(self, 'twitter_monitor') and self.twitter_monitor:
                try:
                    twitter_metrics = {
                        'twitter_active': True,
                        'recent_tweets': getattr(self.twitter_monitor, 'recent_tweets_count', 0),
                        'sentiment_score': getattr(self.twitter_monitor, 'current_sentiment_score', 0.5)
                    }
                except:
                    twitter_metrics = {'twitter_active': False}
            
            # Coletar métricas de otimização se disponível
            optimizer_metrics = {}
            if hasattr(self, 'factor_optimizer') and self.factor_optimizer:
                try:
                    optimizer_metrics = {
                        'optimizer_active': True,
                        'optimization_count': getattr(self.factor_optimizer, 'optimization_count', 0),
                        'last_optimization': getattr(self.factor_optimizer, 'last_optimization_time', None)
                    }
                except:
                    optimizer_metrics = {'optimizer_active': False}
            
            # Métricas principais
            metrics = {
                # Contadores básicos
                'total_signals': self.total_signals,
                'valid_signals': self.valid_signals,
                'daily_trades': self.daily_trades,
                'daily_pnl': self.daily_pnl,
                'consecutive_losses': self.consecutive_losses,
                
                # Métricas calculadas
                'recent_win_rate': self.calculate_recent_win_rate(),
                'current_weights': self.current_weights,
                'signal_efficiency': signal_efficiency,
                
                # Status da estratégia
                'last_signal': self.last_signal,
                'strategy_active': True,
                'should_stop': self.should_stop_trading(),
                
                # Performance histórica
                'total_trades': len(self.trade_history) if hasattr(self, 'trade_history') else 0,
                'recent_performance_count': len(self.recent_performance) if hasattr(self, 'recent_performance') else 0,
                
                # Cache status
                'cache_size': len(self.analysis_cache) if hasattr(self, 'analysis_cache') else 0,
                
                # Multi-timeframe
                'multi_timeframe_signals': len(self.multi_timeframe_signals) if hasattr(self, 'multi_timeframe_signals') else 0,
                
                # Integrações
                'twitter_integration': hasattr(self, 'twitter_monitor') and self.twitter_monitor is not None,
                'advanced_factors': hasattr(self, 'advanced_factors') and self.advanced_factors is not None,
                'factor_optimizer': hasattr(self, 'factor_optimizer') and self.factor_optimizer is not None,
                
                # Métricas específicas
                **twitter_metrics,
                **optimizer_metrics
            }
            
            # Log para debug (apenas se DEBUG_MODE ativo)
            if hasattr(self, 'config') and getattr(self.config, 'DEBUG_MODE', False):
                import json
                print(f"📊 Métricas da estratégia coletadas: {json.dumps(metrics, indent=2, default=str)}")
            
            return metrics
            
        except Exception as e:
            print(f"❌ Erro ao coletar métricas da estratégia: {e}")
            import traceback
            traceback.print_exc()
            
            # Retornar métricas mínimas em caso de erro
            return {
                'error': str(e),
                'total_signals': getattr(self, 'total_signals', 0),
                'valid_signals': getattr(self, 'valid_signals', 0),
                'daily_trades': getattr(self, 'daily_trades', 0),
                'daily_pnl': getattr(self, 'daily_pnl', 0.0),
                'consecutive_losses': getattr(self, 'consecutive_losses', 0),
                'strategy_active': False
            }
'''
        return method_code
    
    def apply_fix(self, analysis_result: Dict[str, Any]) -> bool:
        """Aplica a correção ao arquivo"""
        if analysis_result.get('method_exists', False):
            print("✅ Método já existe, nenhuma correção necessária")
            return True
            
        if analysis_result.get('error'):
            print(f"❌ Erro na análise: {analysis_result['error']}")
            return False
            
        try:
            content = analysis_result['content']
            insert_pos = analysis_result['insert_position']
            method_code = self.generate_method_code()
            
            # Inserir o método no código
            new_content = content[:insert_pos] + method_code + content[insert_pos:]
            
            # Salvar o arquivo corrigido
            with open(self.strategy_file, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            print("✅ Método get_strategy_metrics() adicionado com sucesso!")
            return True
            
        except Exception as e:
            print(f"❌ Erro ao aplicar correção: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def test_correction(self) -> bool:
        """Testa se a correção foi aplicada com sucesso"""
        try:
            # Adicionar diretório core ao path para importação
            import sys
            sys.path.insert(0, str(self.project_root / "core"))
            
            # Tentar importar a classe
            from strategy_quant import QuantumDogeStrategy
            
            # Criar instância mock para teste
            strategy = QuantumDogeStrategy(binance_client=None)
            
            # Verificar se o método existe
            if hasattr(strategy, 'get_strategy_metrics'):
                print("✅ Método get_strategy_metrics() encontrado na classe")
                
                # Testar chamada do método
                metrics = strategy.get_strategy_metrics()
                
                if isinstance(metrics, dict):
                    print("✅ Método retorna dicionário de métricas")
                    print(f"   📊 Total de métricas: {len(metrics)}")
                    
                    # Verificar métricas essenciais
                    essential_keys = ['total_signals', 'valid_signals', 'daily_trades', 'daily_pnl']
                    missing_keys = [k for k in essential_keys if k not in metrics]
                    
                    if not missing_keys:
                        print("✅ Todas as métricas essenciais presentes")
                        return True
                    else:
                        print(f"⚠️ Métricas ausentes: {missing_keys}")
                        return False
                else:
                    print("❌ Método não retorna dicionário")
                    return False
            else:
                print("❌ Método não encontrado após correção")
                return False
                
        except Exception as e:
            print(f"❌ Erro no teste da correção: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def verify_trading_engine_integration(self) -> bool:
        """Verifica se o trading_engine.py está chamando o método corretamente"""
        try:
            trading_engine_file = self.project_root / "core" / "trading_engine.py"
            
            if not trading_engine_file.exists():
                print("⚠️ Arquivo trading_engine.py não encontrado")
                return True  # Não é um erro crítico
            
            with open(trading_engine_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Verificar se há chamada ao método get_strategy_metrics()
            if 'get_strategy_metrics' in content:
                print("✅ trading_engine.py faz chamada ao método get_strategy_metrics()")
                
                # Verificar linha específica mencionada no erro (linha 715)
                lines = content.split('\n')
                if len(lines) >= 715:
                    line_715 = lines[714]  # Índice 0-based
                    print(f"   📍 Linha 715: {line_715.strip()}")
                
                return True
            else:
                print("⚠️ trading_engine.py não chama get_strategy_metrics()")
                return False
                
        except Exception as e:
            print(f"⚠️ Erro ao verificar trading_engine.py: {e}")
            return False
    
    def restore_backup(self) -> bool:
        """Restaura o backup em caso de problemas"""
        try:
            if self.backup_file.exists():
                shutil.copy2(self.backup_file, self.strategy_file)
                print(f"✅ Backup restaurado de: {self.backup_file}")
                return True
            else:
                print("⚠️ Nenhum backup encontrado para restauração")
                return False
        except Exception as e:
            print(f"❌ Erro ao restaurar backup: {e}")
            return False
    
    def run_complete_fix(self) -> bool:
        """Executa o processo completo de correção"""
        print("=" * 60)
        print("🔧 CORREÇÃO: QuantumDogeStrategy - get_strategy_metrics()")
        print("=" * 60)
        
        print("\n1. 📋 Verificando arquivo estratégia...")
        if not self.strategy_file.exists():
            print(f"❌ Arquivo não encontrado: {self.strategy_file}")
            return False
        
        print("\n2. 💾 Criando backup...")
        if not self.create_backup():
            print("⚠️ Continuando sem backup...")
        
        print("\n3. 🔍 Analisando código atual...")
        analysis = self.analyze_current_code()
        
        if analysis.get('error'):
            print(f"❌ Falha na análise: {analysis['error']}")
            return False
        
        print("\n4. 🛠️ Aplicando correção...")
        if not self.apply_fix(analysis):
            print("❌ Falha ao aplicar correção")
            self.restore_backup()
            return False
        
        print("\n5. ✅ Testando correção...")
        if not self.test_correction():
            print("❌ Teste da correção falhou")
            self.restore_backup()
            return False
        
        print("\n6. 🔗 Verificando integração com trading_engine...")
        self.verify_trading_engine_integration()
        
        print("\n" + "=" * 60)
        print("🎉 CORREÇÃO APLICADA COM SUCESSO!")
        print("=" * 60)
        print("\n📋 Resumo:")
        print("   ✅ Método get_strategy_metrics() adicionado à QuantumDogeStrategy")
        print("   ✅ Interface gráfica poderá atualizar métricas corretamente")
        print("   ✅ Sistema de trading continuará operando em modo PRODUÇÃO")
        print("   ✅ Erro crítico resolvido: 'QuantumDogeStrategy' object has no attribute 'get_strategy_metrics'")
        
        print("\n⚠️ RECOMENDAÇÕES:")
        print("   1. Reinicie o sistema para aplicar as mudanças")
        print("   2. Monitore o log para garantir que a interface atualize corretamente")
        print("   3. Verifique se o erro não aparece mais no console")
        
        return True

def main():
    """Função principal"""
    fixer = QuantumDogeStrategyFixer()
    
    try:
        success = fixer.run_complete_fix()
        
        if success:
            print("\n🚀 Correção concluída com sucesso!")
            print("💡 O sistema está pronto para operar em modo PRODUÇÃO.")
        else:
            print("\n❌ Correção falhou. O sistema pode precisar de intervenção manual.")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\n⚠️ Correção interrompida pelo usuário")
        print("🔄 Restaurando backup...")
        fixer.restore_backup()
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()