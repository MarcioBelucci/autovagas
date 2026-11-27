import json

from database import (
    atualizar_status, finalizar_execucao, inicializar_banco, iniciar_execucao,
    salvar_vaga, vagas_pendentes, ler_preferencias, guardar_amostra,
)
from filter import avaliar_vaga
from scraper import buscar_vagas_remotar
from telegram import enviar_alerta_telegram


def executar_automacao():
    from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

    inicializar_banco()
    regras = ler_preferencias()
    execucao = iniciar_execucao()
    erro_coleta = None
    total = None
    try:
        vagas = buscar_vagas_remotar()
    except Exception as erro:
        erro_coleta = f"{type(erro).__name__}: {erro}"
        print(f"Falha na coleta: {erro_coleta}")
    else:
        guardar_amostra(vagas)
        total = len(vagas)
        for vaga in vagas:
            resultado = avaliar_vaga(vaga, regras)
            if resultado["aprovada"]:
                salvar_vaga(dict(vaga, score=resultado["score"],
                                 technologies_matched=resultado["matched"]))

    enviadas = falhas = 0
    for vaga in vagas_pendentes():
        vaga["technologies_matched"] = (
            json.loads(vaga["termos"]) if vaga["termos"] else avaliar_vaga(vaga, regras)["matched"]
        )
        sucesso, erro = enviar_alerta_telegram(TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, vaga)
        atualizar_status(vaga["link"], "enviada" if sucesso else "falha", erro)
        if sucesso:
            enviadas += 1
        else:
            falhas += 1
            print(f"Falha no envio de {vaga['titulo']}: {erro}")

    finalizar_execucao(execucao, total, enviadas, falhas, erro_coleta)
    print(f"Vagas únicas coletadas: {total if total is not None else 'indisponível'}. "
          f"Alertas enviados: {enviadas}. Falhas de envio: {falhas}.")
    return erro_coleta is None and falhas == 0


if __name__ == "__main__":
    raise SystemExit(0 if executar_automacao() else 1)
