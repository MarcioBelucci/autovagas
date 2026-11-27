from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from secrets import compare_digest, token_hex
from urllib.parse import parse_qs

import database
from filter import PADRAO, avaliar_vaga, validar

TOKEN = token_hex(24)
CAMPOS = [
    ("alta", "Alta", "10 pontos · um termo aprova"),
    ("media", "Média", "5 pontos · dois termos aprovam"),
    ("baixa", "Baixa", "1 ponto · ordena as aprovadas"),
    ("titulo", "Excluir pelo título", "Ex.: Sênior"),
    ("geral", "Excluir pelo título ou descrição", "Ex.: Presencial"),
]


def pagina(regras, mensagem="", resultados=None):
    campos = []
    for chave, nome, ajuda in CAMPOS:
        if chave == "titulo":
            campos.append('</section><h2>Exclusões</h2><section class="exclusoes">')
        campos.append(f'<label>{nome}<small>{ajuda}</small><textarea name="{chave}">'
                      f'{escape(regras[chave])}</textarea></label>')
    previa = ""
    if resultados is not None:
        linhas = []
        for vaga, r in resultados:
            status = "Aprovada" if r["aprovada"] else "Excluída"
            detalhe = " · ".join(filter(None, [", ".join(r["matched"]), r["motivo"]]))
            linhas.append(f"<li><strong>{escape(vaga['titulo'])}</strong><br>"
                          f"{status} · {r['score']} pontos · {escape(detalhe)}</li>")
        previa = "<h2>Resultado do teste</h2>" + ("<ul>" + "".join(linhas) + "</ul>" if linhas
                 else "<p>Execute uma coleta para testar os filtros com as vagas encontradas.</p>")
    return f"""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Preferências · AutoVagas</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f5f6ef;color:#193830;font:16px 'Segoe UI',sans-serif}}
header{{background:#143e33;color:white;padding:16px max(5vw,24px);font-weight:700}}
main{{max-width:1020px;margin:auto;padding:28px 20px 60px}}h1{{font-size:clamp(30px,5vw,46px);margin:0}}
h2{{margin:28px 0 12px}}section{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}
.exclusoes{{grid-template-columns:1fr 1fr}}label{{background:white;border:1px solid #cad6cd;border-radius:10px;padding:16px;font-weight:700}}
small{{display:block;color:#51665d;font-weight:400;margin:4px 0 12px}}textarea{{width:100%;height:160px;padding:10px;font:inherit;border:1px solid #9bada4;border-radius:5px}}
.exclusoes textarea{{height:82px}}button{{margin:20px 6px 0 0;padding:10px 16px;border:1px solid #205e4c;border-radius:6px;cursor:pointer;font:inherit;color:#205e4c;background:white}}
button:last-child{{background:#205e4c;color:white}}li{{margin:12px 0}}@media(max-width:680px){{section,.exclusoes{{grid-template-columns:1fr}}}}
</style><header>AutoVagas</header><main><h1>Preferências de vagas</h1>
<p>Escreva um termo por linha. Agrupe variações com a barra vertical, como IA | AI.</p>
<form method="post"><input type="hidden" name="token" value="{TOKEN}">
<h2>Palavras-chave</h2><section>{''.join(campos)}</section>
<button name="acao" value="testar">Testar filtros</button><button name="acao" value="salvar">Salvar preferências</button></form>
<p role="status">{escape(mensagem)}</p>{previa}</main></html>"""


class Painel(BaseHTTPRequestHandler):
    def mostrar(self, html, status=200):
        dados = html.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        if self.path != "/":
            return self.send_error(404)
        self.mostrar(pagina(database.ler_preferencias()))

    def do_POST(self):
        if self.path != "/" or self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            return self.send_error(403)
        tamanho = self.headers.get("Content-Length", "")
        if not tamanho.isdecimal() or int(tamanho) > 100000:
            return self.send_error(413)
        dados = parse_qs(self.rfile.read(int(tamanho)).decode(), keep_blank_values=True)
        if not compare_digest(dados.get("token", [""])[0].encode(), TOKEN.encode()):
            return self.send_error(403)
        regras = {k: dados[k][0] for k in PADRAO if k in dados}
        if len(regras) != len(PADRAO):
            return self.send_error(400)
        try:
            validar(regras)
        except ValueError as erro:
            return self.mostrar(pagina(regras, str(erro)), 422)
        acao = dados.get("acao", [""])[0]
        if acao == "salvar":
            database.salvar_preferencias(regras)
            self.mostrar(pagina(regras, "Preferências salvas para a próxima coleta."))
        elif acao == "testar":
            resultados = [(v, avaliar_vaga(v, regras)) for v in database.ultima_amostra()]
            resultados.sort(key=lambda vr: (vr[1]["aprovada"], vr[1]["score"]), reverse=True)
            self.mostrar(pagina(regras, resultados=resultados))
        else:
            self.send_error(400)


if __name__ == "__main__":
    database.inicializar_banco()
    with ThreadingHTTPServer(("127.0.0.1", 8765), Painel) as servidor:
        print("Abra http://127.0.0.1:8765 no navegador.", flush=True)
        servidor.serve_forever()
