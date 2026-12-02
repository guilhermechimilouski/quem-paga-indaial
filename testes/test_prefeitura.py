"""Testes do coletor da Prefeitura sem rede: o limite de tempo do PNCP e a gravação atômica."""
import json
import os
import re
import tempfile
from datetime import date
from pathlib import Path

from prefeitura import coletar as pc


def _preparar(tmp, minutos_por_chamada, limite_min):
    """Troca a rede e o relógio por versões falsas. Cada chamada ao PNCP "gasta" minutos_por_chamada."""
    relogio = [0.0]
    orig = (pc.PASTA, pc.get, pc.LIMITE_SEG, pc.INICIO_RELOGIO, pc.time.monotonic, pc.time.sleep, pc.INICIO)

    def get_falso(url, params, tentativas=6):
        relogio[0] += minutos_por_chamada * 60
        return {"data": [{"mes": params["dataInicial"][:6]}], "totalPaginas": 1}

    pc.PASTA = tmp
    pc.get = get_falso
    pc.LIMITE_SEG = limite_min * 60
    pc.INICIO_RELOGIO = 0.0
    pc.time.monotonic = lambda: relogio[0]
    pc.time.sleep = lambda s: None
    hoje = date.today()
    pc.INICIO = date(hoje.year - 1, 1, 1)  # de janeiro do ano passado até hoje
    pc.interrompido[0] = False
    pc.log.clear()
    pc.falhas[0] = 0
    return orig


def _restaurar(orig):
    pc.PASTA, pc.get, pc.LIMITE_SEG, pc.INICIO_RELOGIO, pc.time.monotonic, pc.time.sleep, pc.INICIO = orig
    pc.interrompido[0] = False
    pc.log.clear()
    pc.falhas[0] = 0


def teste_pncp_para_no_limite_e_nao_grava_mes_incompleto():
    orgs = [{"cnpj": "1"}, {"cnpj": "2"}]  # por mês: 2 órgãos x 3 chamadas = 6 chamadas = 6 min
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        orig = _preparar(tmp, minutos_por_chamada=1, limite_min=20)
        try:
            contratos, compras = pc.coletar_pncp(orgs)
            assert pc.interrompido[0], "deveria ter parado pelo limite"
            # 20 min: 3 meses completos (18 min); o 4º começa e é interrompido no meio, sem gravar.
            gravados = json.loads((tmp / "pncp_contratos.json").read_text(encoding="utf-8"))
            assert len(gravados) == 3, gravados.keys()
            assert set(gravados) == set(contratos) == set(compras)
            assert all(len(v) == 2 for v in gravados.values()), "mês gravado tem que ter os 2 órgãos"
            assert any("limite" in m for m in pc.log)
            assert not list(tmp.glob("*.tmp")), "não pode sobrar arquivo temporário"

            # Segunda execução (cache restaurado): continua de onde parou, sem refazer os meses antigos.
            pc.interrompido[0] = False
            pc.INICIO_RELOGIO = pc.time.monotonic()
            contratos2, _ = pc.coletar_pncp(orgs)
            assert len(contratos2) > 3 and set(gravados) <= set(contratos2)
        finally:
            _restaurar(orig)


def teste_limite_padrao_55_min_e_workflow_igual():
    # Sem a variável de ambiente, o padrão é 55 min: sobram ~20 min dos 75 da etapa para SICONFI, RGF e vizinhos.
    if "PREFEITURA_LIMITE_MIN" not in os.environ:
        assert pc.LIMITE_SEG == 55 * 60, pc.LIMITE_SEG
    wf = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "prefeitura.yml").read_text(encoding="utf-8")
    limite = int(re.search(r'PREFEITURA_LIMITE_MIN:\s*"(\d+)"', wf).group(1))
    etapa = int(re.search(r"timeout-minutes:\s*(\d+)\s*\n\s*env:\s*\n\s*PREFEITURA_LIMITE_MIN", wf).group(1))
    assert limite == 55 and etapa == 75, (limite, etapa)
    assert etapa - limite >= 15, "pouca folga para SICONFI, RGF e vizinhos"


def teste_pncp_sem_limite_coleta_tudo():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        orig = _preparar(tmp, minutos_por_chamada=0, limite_min=55)
        try:
            contratos, _ = pc.coletar_pncp([{"cnpj": "1"}])
            hoje = date.today()
            assert len(contratos) == 12 + hoje.month
            assert not pc.interrompido[0] and not pc.log
        finally:
            _restaurar(orig)


def teste_sem_licitacao_so_regrava_ano_completo():
    from prefeitura import sem_licitacao as sl
    hoje = date(2026, 3, 15)
    completo = {f"2025-{m:02d}": [] for m in range(1, 13)}
    assert sl.meses_faltando(completo, "2025", hoje) == []
    sem_junho = {k: v for k, v in completo.items() if k != "2025-06"}
    assert sl.meses_faltando(sem_junho, "2025", hoje) == ["2025-06"]
    # Ano corrente: só até o mês atual.
    assert sl.meses_faltando({"2026-01": [], "2026-02": [], "2026-03": []}, "2026", hoje) == []
    assert sl.meses_faltando({"2026-01": []}, "2026", hoje) == ["2026-02", "2026-03"]

    # main() não toca no sl.json de um ano incompleto.
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / "dd" / "2025").mkdir(parents=True)
        antigo = '{"antigo":1}'
        (tmp / "dd" / "2025" / "sl.json").write_text(antigo, encoding="utf-8")
        reg = {"modalidadeId": 8, "valorTotalHomologado": 10, "amparoLegal": {"nome": ""}, "objetoCompra": "x",
               "orgaoEntidade": {"razaoSocial": "ORGAO", "cnpj": "1"}, "anoCompra": 2025, "sequencialCompra": 1}
        (tmp / "bruto.json").write_text(json.dumps({"2025-01": [reg]}), encoding="utf-8")
        orig = (sl.BRUTO, sl.DD)
        sl.BRUTO, sl.DD = tmp / "bruto.json", tmp / "dd"
        try:
            assert sl.main() == 0
            assert (tmp / "dd" / "2025" / "sl.json").read_text(encoding="utf-8") == antigo
        finally:
            sl.BRUTO, sl.DD = orig


def teste_sem_licitacao_grava_dados_ate_e_coleta_so_quando_muda():
    from prefeitura import sem_licitacao as sl
    reg = {"modalidadeId": 8, "valorTotalHomologado": 10, "amparoLegal": {"nome": ""}, "objetoCompra": "x",
           "orgaoEntidade": {"razaoSocial": "ORGAO", "cnpj": "1"}, "anoCompra": 2025, "sequencialCompra": 1}
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / "dd" / "2025").mkdir(parents=True)
        (tmp / "bruto.json").write_text(json.dumps({f"2025-{m:02d}": [reg] for m in range(1, 13)}), encoding="utf-8")
        orig = (sl.BRUTO, sl.DD)
        sl.BRUTO, sl.DD = tmp / "bruto.json", tmp / "dd"
        arq = tmp / "dd" / "2025" / "sl.json"
        try:
            assert sl.main() == 0
            j = json.loads(arq.read_text(encoding="utf-8"))
            assert j["ate"] == "2025-12" and j["coletado_em"][:2] == "20"
            # Conteúdo igual: o arquivo não é regravado (coletado_em não muda à toa).
            j["coletado_em"] = "2000-01-01T00:00:00-03:00"
            arq.write_text(json.dumps(j), encoding="utf-8")
            assert sl.main() == 0
            assert json.loads(arq.read_text(encoding="utf-8"))["coletado_em"] == "2000-01-01T00:00:00-03:00"
        finally:
            sl.BRUTO, sl.DD = orig


if __name__ == "__main__":
    for nome, f in list(globals().items()):
        if nome.startswith("teste_"):
            f()
            print("ok", nome)
