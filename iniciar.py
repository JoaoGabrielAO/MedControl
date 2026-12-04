"""
Ponto de entrada de produção do MedControl.

O Streamlit só executa o app.py quando alguém abre a página. Se o servidor
de métricas subisse só ali, o Prometheus veria o alvo "fora do ar" até o
primeiro acesso. Aqui subimos o /metrics ANTES e depois iniciamos o Streamlit
no mesmo processo (assim as métricas do app aparecem no mesmo endpoint).

Uso:  python iniciar.py
"""

import os
import sys

from src.telemetry import iniciar_servidor_de_metricas, log_evento


def main():
    iniciar_servidor_de_metricas()
    log_evento("INFO", "aplicacao_iniciando", versao=_ler_versao())

    from streamlit.web import cli as streamlit_cli

    porta = os.getenv("PORT", "8501")
    sys.argv = [
        "streamlit",
        "run",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py"),
        f"--server.port={porta}",
        "--server.address=0.0.0.0",
        "--server.headless=true",
    ]
    sys.exit(streamlit_cli.main())


def _ler_versao():
    caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "VERSION")
    try:
        with open(caminho, encoding="utf-8-sig") as arquivo:
            return arquivo.read().strip()
    except OSError:
        return "desconhecida"


if __name__ == "__main__":
    main()
