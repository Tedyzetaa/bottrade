# check_env_debug.py
import os
from pathlib import Path
from dotenv import load_dotenv

print("=" * 60)
print("DEBUG: Verificando variáveis de ambiente")
print("=" * 60)

# Caminhos possíveis para o .env
possible_paths = [
    Path.cwd() / '.env',  # Diretório atual
    Path(__file__).parent / '.env',  # Diretório do script
    Path.home() / '.env',  # Diretório home
]

print("\nProcurando arquivo .env...")
env_loaded = False
for env_path in possible_paths:
    print(f"  Tentando: {env_path}")
    if env_path.exists():
        print(f"  ✅ ENCONTRADO em: {env_path}")
        load_dotenv(dotenv_path=env_path)
        env_loaded = True
        break

if not env_loaded:
    print("  ❌ Nenhum arquivo .env encontrado!")

print("\n" + "=" * 60)
print("Variáveis carregadas:")
print("=" * 60)

# Verificar variáveis específicas
env_vars = [
    'BINANCE_API_KEY',
    'BINANCE_API_SECRET', 
    'TESTNET_MODE',
    'TRADING_SYMBOL',
    'INITIAL_CAPITAL'
]

for var in env_vars:
    value = os.getenv(var, "NÃO DEFINIDA")
    length = len(value) if value != "NÃO DEFINIDA" else 0
    masked_value = value
    if value not in ["NÃO DEFINIDA", ""] and len(value) > 8:
        masked_value = f"{value[:4]}...{value[-4:]}"
    
    status = "✅" if value != "NÃO DEFINIDA" and value != "" else "❌"
    print(f"{status} {var}: {masked_value} (tamanho: {length})")

print("\n" + "=" * 60)
print("Todas as variáveis de ambiente:")
print("=" * 60)
for key, value in os.environ.items():
    if 'BINANCE' in key or 'TRADING' in key or 'API' in key:
        print(f"{key}: {value[:20]}..." if len(value) > 20 else f"{key}: {value}")