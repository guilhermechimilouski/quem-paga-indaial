"""O token da API (parâmetro keysoft na URL) nunca aparece em exceção, print, traceback ou log.

Sem internet: os erros vêm de um adaptador falso do requests e de uma porta fechada em 127.0.0.1.
Rode: python -m testes.test_token (também roda dentro de python -m testes.test_coletor).
"""
import contextlib
import io
import socket
import sys
import traceback
from urllib.parse import quote, quote_plus

import requests
from requests.adapters import BaseAdapter

from coletor import coletar

# Valor falso, com caracteres que mudam ao codificar na URL (+, /, =, espaço, acento).
TOKEN = "TESTE-segredo+/= ção-123"
FORMAS = {TOKEN, quote(TOKEN, safe=""), quote_plus(TOKEN), "segredo"}


def _sem_token(texto, onde):
    for forma in FORMAS:
        assert forma not in texto, f"token apareceu em {onde}"
    assert "keysoft=***" in texto or "keysoft" not in texto, f"keysoft sem máscara em {onde}"


class _Adaptador(BaseAdapter):
    """Responde sem rede: 'erro' levanta ConnectionError citando a URL; um número devolve esse status HTTP."""

    def __init__(self, modo):
        super().__init__()
        self.modo = modo

    def send(self, request, **kw):
        if self.modo == "erro":
            raise requests.ConnectionError(f"Max retries exceeded with url: {request.url}", request=request)
        r = requests.Response()
        r.status_code = self.modo
        r.url = request.url
        r.request = request
        r._content = b"<html>erro</html>"
        return r

    def close(self):
        pass


def _sessao(modo):
    s = requests.Session()
    s.mount("https://", _Adaptador(modo))
    s.mount("http://", _Adaptador(modo))
    return s


def _tudo_que_sairia(e):
    """Tudo o que um print, um log ou um traceback poderiam mostrar desta exceção."""
    partes = [str(e), repr(e), "".join(traceback.format_exception(type(e), e, e.__traceback__))]
    for atributo in ("request", "response"):
        obj = getattr(e, atributo, None)
        if obj is not None:
            partes.append(str(getattr(obj, "url", "")))
    return "\n".join(partes)


def _erro_de(s):
    try:
        coletar.api_get(s, TOKEN, "vereadores")
    except Exception as e:  # noqa: BLE001
        return e
    raise AssertionError("api_get deveria ter falhado")


def teste_token_url_tem_mesmo_o_token():
    # Garante que o teste é sério: a URL montada pelo requests contém o token (codificado).
    p = requests.Request("GET", coletar.API, params={"keysoft": TOKEN}).prepare()
    assert quote_plus(TOKEN) in p.url


def teste_token_some_do_erro_de_conexao():
    e = _erro_de(_sessao("erro"))
    assert isinstance(e, coletar.ErroAPI) and isinstance(e, requests.RequestException)
    assert e.__cause__ is None and e.__suppress_context__
    _sem_token(_tudo_que_sairia(e), "erro de conexão")


def teste_token_some_do_erro_http():
    for status in (403, 500, 503):
        e = _erro_de(_sessao(status))
        assert isinstance(e, coletar.ErroAPI)
        assert str(status) in str(e)
        _sem_token(_tudo_que_sairia(e), f"HTTP {status}")


def teste_token_some_da_resposta_que_nao_e_json():
    e = _erro_de(_sessao(200))
    assert isinstance(e, coletar.ErroAPI)
    _sem_token(_tudo_que_sairia(e), "resposta sem JSON")


def teste_token_some_com_porta_fechada_de_verdade():
    # Erro real do urllib3 (conexão recusada em 127.0.0.1), cuja mensagem original traz a URL inteira.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    porta = sock.getsockname()[1]
    sock.close()
    original = coletar.API
    coletar.API = f"http://127.0.0.1:{porta}/jsonweb/web-aplicativo.php"
    try:
        e = _erro_de(requests.Session())
    finally:
        coletar.API = original
    assert isinstance(e, coletar.ErroAPI)
    _sem_token(_tudo_que_sairia(e), "conexão recusada")


def teste_token_some_do_print_do_main_e_do_traceback_nao_tratado():
    e = _erro_de(_sessao("erro"))
    # Mesmo formato da mensagem "PARADO em ..." do main(), que vai para o atualizacao_log.txt.
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        print(f"\nPARADO em API: {coletar.mascarar(e)}. O que já foi coletado está salvo")
    _sem_token(saida.getvalue(), "print do main")
    # Erro não tratado de outra origem que cite a URL: o excepthook do coletor mascara o keysoft.
    bruto = ValueError(f"falhou em {coletar.API}?keysoft={quote_plus(TOKEN)}&call=x")
    erro = io.StringIO()
    stderr, sys.stderr = sys.stderr, erro
    try:
        coletar._excepthook_mascarado(type(bruto), bruto, None)
    finally:
        sys.stderr = stderr
    _sem_token(erro.getvalue(), "traceback não tratado")
    assert "keysoft=***" in erro.getvalue()


def teste_mascarar_formas_do_token():
    for forma in (TOKEN, quote(TOKEN, safe=""), quote_plus(TOKEN)):
        assert "segredo" not in coletar.mascarar(f"x {forma} y", TOKEN)
    assert coletar.mascarar("a?keysoft=abc&call=1") == "a?keysoft=***&call=1"
    assert coletar.mascarar("a?KEYSOFT=abc") == "a?KEYSOFT=***"


if __name__ == "__main__":
    for nome, f in list(globals().items()):
        if nome.startswith("teste_"):
            f()
            print("ok", nome)
