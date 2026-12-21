"""Lista a API de espaços gratuitos de vídeo do Hugging Face (só leitura, sem gerar nada)."""
import sys
from gradio_client import Client

for espaco in sys.argv[1:]:
    print(f"===== {espaco}")
    try:
        c = Client(espaco, verbose=False)
        info = c.view_api(return_format="dict", print_info=False)
        for nome, ep in info["named_endpoints"].items():
            params = [(p.get("parameter_name"), p.get("python_type", {}).get("type"), p.get("parameter_default"))
                      for p in ep["parameters"]]
            print("ENDPOINT", nome, params)
    except Exception as e:
        print("ERRO", type(e).__name__, str(e)[:300])
