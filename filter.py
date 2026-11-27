import re
import unicodedata

PESOS = {"alta": 10, "media": 5, "baixa": 1}
# Uma linha por conceito. O caractere | separa nomes equivalentes.
PADRAO = {
    "alta": "Python\nJavaScript",
    "media": ("SQL\nFlask\nMySQL\nC#\nBackend\nFrontend\nWeb development | Desenvolvedor web\n"
              "API\nIA | AI\nSoftware engineering | Engenheiro de software\nData structures\n"
              "Automated testing | Automatização de testes\nObject oriented programming\n"
              "Responsive design\nUI/UX\nTechnical support | Suporte técnico"),
    "baixa": ("Git\nGitHub\nJunior\nDeveloper | Desenvolvedor | Programador\nProgramação\nTI\n"
              "Remote work\nCommunication\nTeamwork\nEnglish | Inglês\nSpanish | Espanhol\n"
              "Problem solving | Resolução de problemas"),
    "titulo": "Sênior\nSr\nTech lead",
    "geral": "Presencial\nC++\nPHP",
}


def normalizar_texto(texto):
    texto = unicodedata.normalize("NFD", str(texto or ""))
    return "".join(c for c in texto if not unicodedata.combining(c)).casefold()


def grupos(texto):
    for linha in texto.splitlines():
        if linha.strip():
            yield [nome.strip() for nome in linha.split("|")]


def validar(preferencias):
    usados = set()
    for campo in PADRAO:
        for nomes in grupos(preferencias[campo]):
            for nome in nomes:
                chave = normalizar_texto(nome)
                if not chave:
                    raise ValueError("Preencha o nome de cada variação ou remova o separador.")
                if campo in PESOS:
                    if chave in usados:
                        raise ValueError(f"Palavra-chave repetida: {nome}")
                    usados.add(chave)


def contem_termo(texto, termo):
    return bool(re.search(r"(?<!\w)" + re.escape(normalizar_texto(termo)) + r"(?!\w)", texto))


def avaliar_vaga(vaga, preferencias=None):
    regras = PADRAO if preferencias is None else preferencias
    titulo = normalizar_texto(vaga.get("titulo"))
    texto = titulo + " " + normalizar_texto(vaga.get("descricao"))
    for campo, alvo in [("titulo", titulo), ("geral", texto)]:
        for nomes in grupos(regras[campo]):
            if any(contem_termo(alvo, nome) for nome in nomes):
                return dict(aprovada=False, score=0, matched=[], motivo=f"Exclusão: {nomes[0]}")

    termos = []
    score = pontos_aprovacao = 0
    for prioridade, peso in PESOS.items():
        for nomes in grupos(regras[prioridade]):
            if any(contem_termo(texto, nome) for nome in nomes):
                termos.append(nomes[0])
                score += peso
                if prioridade != "baixa":
                    pontos_aprovacao += peso
    aprovada = pontos_aprovacao >= 10
    return dict(aprovada=aprovada, score=score, matched=termos,
                motivo=None if aprovada else "Requer um termo alto ou dois médios.")
