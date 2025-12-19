# fix_env_file.py
from pathlib import Path

env_path = Path.cwd() / '.env'

if env_path.exists():
    with open(env_path, 'r') as f:
        content = f.read()
    
    # Verificar se há BINANCE_SECRET_KEY
    if 'BINANCE_SECRET_KEY=' in content and 'BINANCE_API_SECRET=' not in content:
        print("Corrigindo nome da variável...")
        new_content = content.replace('BINANCE_SECRET_KEY=', 'BINANCE_API_SECRET=')
        
        with open(env_path, 'w') as f:
            f.write(new_content)
        
        print("✅ Arquivo .env corrigido!")
        print("\nConteúdo atualizado:")
        print("-" * 40)
        print(new_content)
        print("-" * 40)
    else:
        print("O arquivo .env já está correto ou contém ambas as variáveis.")
else:
    print("Arquivo .env não encontrado!")