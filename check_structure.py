import os
import sys

def check_project_structure():
    """Verifica se a estrutura de diretórios está correta"""
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"📁 Diretório base: {base_dir}")
    print()
    
    expected_structure = {
        'core': [
            '__init__.py',
            'config.py', 
            'binance_client.py',
            'trading_engine.py',
            'risk_manager.py'
        ],
        'data': [
            '__init__.py',
            'data_fetcher.py',
            'technical_analysis.py',
            'market_analyzer.py'
        ],
        'interface': [
            '__init__.py',
            'modern_interface.py'
        ],
        'utils': [
            '__init__.py',
            'logger.py',
            'helpers.py',
            'validators.py'
        ]
    }
    
    all_ok = True
    
    for folder, files in expected_structure.items():
        folder_path = os.path.join(base_dir, folder)
        
        if not os.path.exists(folder_path):
            print(f"❌ FALTA: Diretório '{folder}' não existe")
            all_ok = False
            continue
            
        print(f"📂 {folder}/")
        
        for file in files:
            file_path = os.path.join(folder_path, file)
            if os.path.exists(file_path):
                print(f"   ✅ {file}")
            else:
                print(f"   ❌ FALTA: {file}")
                all_ok = False
    
    print()
    
    # Verificar arquivos na raiz
    root_files = ['__init__.py', 'run_fixed.py', '.env']
    print("📄 Arquivos na raiz:")
    
    for file in root_files:
        file_path = os.path.join(base_dir, file)
        if os.path.exists(file_path):
            print(f"   ✅ {file}")
        else:
            if file != '.env':  # .env pode não existir ainda
                print(f"   ⚠️  {file} (opcional)")
            else:
                print(f"   ⚠️  {file} (crie o arquivo .env)")
    
    print()
    
    if all_ok:
        print("🎉 Estrutura de diretórios OK!")
        print("👉 Execute: python run_fixed.py")
    else:
        print("⚠️  Corrija os arquivos faltantes acima")
    
    return all_ok

if __name__ == "__main__":
    check_project_structure()