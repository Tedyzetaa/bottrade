# check_env.py
import os
from dotenv import load_dotenv
from pathlib import Path

print("🔍 VERIFICAÇÃO DE VARIÁVEIS DE AMBIENTE")
print("=" * 50)

# Carregar .env
env_path = Path('.env')
if env_path.exists():
    load_dotenv()
    print(f"✅ Arquivo .env encontrado: {env_path.absolute()}")
else:
    print(f"❌ Arquivo .env NÃO encontrado em: {env_path.absolute()}")
    print("Crie um arquivo .env com:")
    print("BINANCE_API_KEY=sua_chave_aqui")
    print("BINANCE_API_SECRET=sua_chave_secreta_aqui")
    exit(1)

# Verificar chaves
api_key = os.getenv('BINANCE_API_KEY')
api_secret = os.getenv('BINANCE_API_SECRET')

print(f"\n📋 VARIÁVEIS CARREGADAS:")
print(f"BINANCE_API_KEY: {'✅ Configurada' if api_key and len(api_key) > 20 else '❌ Não configurada ou inválida'}")
print(f"BINANCE_API_SECRET: {'✅ Configurada' if api_secret and len(api_secret) > 20 else '❌ Não configurada ou inválida'}")

if api_key and api_secret:
    print(f"\n🔐 RESUMO DAS CHAVES:")
    print(f"API Key (primeiros 10 chars): {api_key[:10]}...")
    print(f"API Secret (primeiros 10 chars): {api_secret[:10]}...")
    
    # Verificar formato
    if len(api_key) == 64:
        print("✅ Formato da API Key parece correto (64 caracteres)")
    else:
        print(f"⚠️  API Key tem {len(api_key)} caracteres (esperado: 64)")
    
    if len(api_secret) == 64:
        print("✅ Formato da API Secret parece correto (64 caracteres)")
    else:
        print(f"⚠️  API Secret tem {len(api_secret)} caracteres (esperado: 64)")

print("\n" + "=" * 50)