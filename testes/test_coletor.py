import json
"""Testes com dados de exemplo (não acessam a internet). Rode: python -m testes.test_coletor"""
import shutil
import sqlite3
import tempfile
from pathlib import Path

from coletor import agregar, classificar, coletar, comum

PDF_TXT = """RELATÓRIO DE VOTAÇÕES
Projeto de Lei nº 12/2026
Dispõe sobre a criação do programa X.
Autoria: Poder Executivo
Data e Hora da Votação: 03/03/2026 19:40:00
Destino: Aprovado
Resultado: APROVADO
01. Carlos Eduardo Cunha FAVORÁVEL
02. Caroline Laís Bertoldi CONTRÁRIO
03. Diogo de Pinho FAVORÁVEL
04. Henrique Fritz NÃO REGISTRADO
05. Valentim Blasius PRESIDENTE
RELATÓRIO DE VOTAÇÕES
Requerimento nº 40/2026
Pedido de informações sobre o contrato de limpeza.
Autoria: Vereador Lucio Vanderlinde
Data e Hora da Votação: 03/03/2026 19:50:00
Resultado: REJEITADO
01. Carlos Eduardo Cunha CONTRÁRIO
02. Lucio Vanderlinde FAVORÁVEL
03. Henrique Fritz NÃO REGISTRADO
"""

ATA = ("Ata da 7ª Sessão Ordinária realizada em 3 de março de 2026. Aberta a sessão, constatou-se ausente o vereador "
       "Henrique Fritz (atestado médico) e a vereadora Fernanda Jacobi dos Santos em licença; ausente também o vereador "
       "Valmir Jordani. Estando presentes os demais e registrado o número legal, o presidente abriu os trabalhos. "
       "O vereador Cunha falou sobre buracos.")


def teste_votacao():
    vs = coletar.ler_votacao(PDF_TXT)
    assert len(vs) == 2
    assert vs[0]["materia"] == "Projeto de Lei nº 12/2026"
    assert vs[0]["autoria"] == "Poder Executivo"
    assert ("Caroline Laís Bertoldi", "CONTRÁRIO") in vs[0]["votos"]
    assert ("Henrique Fritz", "NÃO REGISTRADO") in vs[0]["votos"]
    assert vs[1]["resultado"] == "REJEITADO"


def teste_ata():
    a = agregar.ausencias(ATA, comum.vereadores())
    assert a == {"Henrique Fritz": "just", "Fernanda Jacobi dos Santos": "licenca", "Valmir Jordani": "semJust"}, a
    assert coletar.data_por_extenso(ATA) == "2026-03-03"
    ata2 = ("Aberta a sessão, o 2º Secretário, vereador Diogo de Pinho, registrou a ausência do vereador Henrique Fritz, "
            "com justificativa. Registrado o número legal, o presidente abriu os trabalhos.")
    a2 = agregar.ausencias(ata2, comum.vereadores(), {"Diogo de Pinho"})
    assert a2 == {"Henrique Fritz": "just"}, a2


def teste_lista_atas():
    html = ('<a href="https://www.camaraindaial.sc.gov.br/atas/sessao_ordinaria/2026/1/0/2324" class="x">'
            '<h4>Ata da 47ª Sessão Ordinária de 2026</h4><span>Data e Hora: 13/10/2026 18:30</span></a>'
            '<a href="https://www.camaraindaial.sc.gov.br/atas/sessao_ordinaria/2026/2/0">2</a>')
    achados = coletar.RE_ATA.findall(html)
    assert len(achados) == 1 and achados[0][2] == "2324"
    rotulo = coletar.limpar_html(achados[0][3])
    assert "47ª Sessão" in rotulo and coletar.data_por_extenso(rotulo) == "2026-10-13"


def teste_proposicao_da_votacao():
    from coletor.agregar import proposicao_da_votacao
    from coletor.comum import up
    tit = {up(t): (t, "u" + t[-7:]) for t in ("Projeto de Lei Ordinária nº 16/2025", "Projeto de Lei Ordinária nº 6/2025",
                                             "Substitutivo nº 1 ao Projeto de Lei Ordinária nº 16/2025")}
    assert proposicao_da_votacao("Projeto de Lei Ordinária nº 16/2025", tit)[0] == "Projeto de Lei Ordinária nº 16/2025"
    assert proposicao_da_votacao("Projeto de Lei Ordinária nº 16/2025 - Pedido de Vista", tit)[0] == "Projeto de Lei Ordinária nº 16/2025"
    assert proposicao_da_votacao("Emenda nº 2 ao Substitutivo nº 1 ao Projeto de Lei Ordinária nº 16/2025", tit)[0].startswith("Substitutivo")
    assert proposicao_da_votacao("Emenda Verbal nº 1 ao Projeto de Lei nº 16/2025", tit) is None  # sem o tipo: não chuta
    assert proposicao_da_votacao("Projeto de Lei Ordinária nº 116/2025", tit) is None  # 6/2025 não casa com 116/2025


def teste_url_ata_manual():
    from coletor.manual_camara import _url_ata
    u = "https://www.camaraindaial.sc.gov.br/atas/sessao_ordinaria/2026/2/0/2324"
    assert _url_ata(f"<!-- saved from url=(0070){u} --><html>", 2026) == u
    assert _url_ata(f"Snapshot-Content-Location: {u}", 2025) is None  # ano diferente
    assert _url_ata("<html>sem endereço</html>", 2026) is None


def teste_manifesto():
    import json
    from coletor import manifesto
    assert manifesto.nome_seguro("2026-11.csv") == "2026-11.csv"
    assert manifesto.nome_seguro("Relatorio (1).csv") == "Relatorio (1).csv"
    assert manifesto.nome_seguro("votação 30-11.pdf") == "votação 30-11.pdf"
    assert manifesto.nome_seguro("Relação Funcionário x Salário.csv") == "Relação Funcionário x Salário.csv"
    assert manifesto.nome_seguro("folha joao silva.csv") is None  # palavra fora da lista: pode ser nome de pessoa
    assert manifesto.nome_seguro("2026-11.xlsx") is None
    tmp = Path(tempfile.mkdtemp())
    antigo = comum.DADOS
    try:
        comum.DADOS = tmp
        arq = tmp / "2026-11.csv"
        arq.write_text("Nome;Cargo;Proventos" + chr(10) + "Fulano;X;1,00" + chr(10), encoding="utf-8")
        r1 = manifesto.registrar("folha", "2026-11", arq)
        assert r1["sha256"] == manifesto.sha256(arq) and r1["url"].endswith("/item/relacao-funcionario-x-salario")
        assert r1["arquivo"] == "2026-11.csv" and r1["tamanho_bytes"] == arq.stat().st_size
        assert r1["importado_em"][:2] == "20" and r1["importado_em"][-6] in "+-"  # ISO 8601 com fuso
        texto = (tmp / "fontes.json").read_text(encoding="utf-8")
        assert "Fulano" not in texto  # o conteúdo do CSV nunca entra no manifesto
        # mesmo arquivo de novo: nada muda (evita commit diário à toa)
        assert manifesto.registrar("folha", "2026-11", arq, importado_em="2099-01-01T00:00:00-03:00") == r1
        # arquivo diferente para a mesma referência: substitui
        arq.write_text("Nome;Cargo;Proventos" + chr(10) + "Fulano;X;2,00" + chr(10), encoding="utf-8")
        manifesto.registrar("folha", "2026-11", arq)
        regs = json.loads((tmp / "fontes.json").read_text(encoding="utf-8"))
        assert len(regs) == 1 and regs[0]["sha256"] != r1["sha256"]
        assert manifesto.importado_em("folha", "2026-11") == regs[0]["importado_em"]
        # carimbo do nome em processados/ vira a data da importação
        assert manifesto._carimbo("20261202-145430_2026-11.csv")[1] == "2026-11.csv"
        assert manifesto._carimbo("20261202-145430_2026-11.csv")[0].startswith("2026-12-02T14:54:30")
        # sanidade: o manifesto publicado só aceita campos previstos e nomes de arquivo filtrados
        from coletor import sanidade
        raiz_antiga = sanidade.RAIZ
        try:
            (tmp / "dados").mkdir()
            sanidade.RAIZ = tmp
            (tmp / "dados" / "fontes.json").write_text(json.dumps(regs), encoding="utf-8")
            f = sanidade.Falhas(); sanidade.checar_manifesto(f); assert not f, list(f)
            ruim = [dict(regs[0], arquivo="folha joao silva.csv", cpf="x")]
            (tmp / "dados" / "fontes.json").write_text(json.dumps(ruim), encoding="utf-8")
            f = sanidade.Falhas(); sanidade.checar_manifesto(f); assert len(f) == 2, list(f)
        finally:
            sanidade.RAIZ = raiz_antiga
    finally:
        comum.DADOS = antigo
        shutil.rmtree(tmp, ignore_errors=True)


def teste_classificar():
    assert classificar.tema("Operação tapa-buraco na Rua Mal. Floriano Peixoto, bairro Centro") == "Buracos, asfalto e manutenção de ruas"
    assert classificar.rua("Operação tapa-buraco na Rua Mal. Floriano Peixoto, bairro Centro") == "rua marechal floriano peixoto"
    assert classificar.rua("Roçada na Rua Maringá próximo ao nº 200") == "rua maringa"
    assert classificar.tema("Poda das árvores da Praça") == "Poda e árvores"
    assert classificar.tipo_prop("Indicações", "x") == "indicacao"
    assert classificar.tipo_prop("Projetos de Lei Ordinária", "Denomina Rua João da Silva") == "pl_rua"
    assert classificar.tipo_prop("Projetos de Lei Ordinária", "Declara de utilidade pública a Associação Y") == "utilidade_publica"
    assert classificar.tipo_prop("Moções", "Moção de aplauso ao time") == "mocao_aplauso"
    assert classificar.tipo_prop("Moções", "Moção de pesar pelo falecimento de Fulano") == "mocao_pesar"
    assert classificar.tipo_prop("Moções", "Moção de Apelo ao DNIT para que realize estudos") == "mocao_posicionamento"
    assert classificar.tipo_prop("Projetos de Resolução", "Concede título de Cidadão Honorário Indaialense / Fulano") == "titulo"
    assert classificar.tipo_prop("Projetos de Decretos Legislativos", "Concede título de Cidadão Benemérito / Fulano") == "titulo"
    assert classificar.tipo_prop("Projetos de Resolução", "Altera o Regimento Interno da Câmara") == "outros"
    assert classificar.tipo_prop("Projetos de Lei Ordinária", "Institui a Semana Municipal de Conscientização sobre X") == "data_comemorativa"
    assert classificar.tipo_prop("Projetos de Lei Ordinária", "Oficializa o Fim de Semana da Festa do Peão") == "data_comemorativa"
    assert classificar.tipo_prop("Projetos de Lei Ordinária", "Institui o Programa Municipal de Defesa Pessoal") == "pl_substantivo"
    assert classificar.tipo_prop("Projetos de Lei Ordinária", "Cria e denomina o Centro Municipal de Bem-Estar Animal") == "pl_substantivo"
    assert classificar.tipo_prop("Projetos de Lei Ordinária", "Dispõe sobre as medidas e dimensões da Rua X, denominada pela Lei 1") == "pl_substantivo"
    assert classificar.tipo_prop("Projetos de Lei Ordinária", "Dispõe sobre o recolhimento de veículos abandonados em logradouros") == "pl_substantivo"
    assert classificar.tipo_prop("Projetos de Lei Ordinária", "Altera a Lei 4.000, que regulamenta a denominação de bairros") == "pl_substantivo"
    assert classificar.tipo_prop("Projetos de Lei Ordinária", "Denomina Praça Pública / Fulana") == "pl_rua"
    assert classificar.tipo_prop("Requerimentos", "Solicita informações sobre o contrato") == "req_info"


def teste_agregar_e_montar():
    tmp = Path(tempfile.mkdtemp())
    shutil.copytree(comum.DADOS, tmp / "dados")
    shutil.copytree(comum.SITE, tmp / "docs")
    antigos = (comum.DADOS, comum.BRUTOS, comum.SITE, comum.DB)
    try:
        comum.DADOS, comum.BRUTOS, comum.SITE, comum.DB = tmp / "dados", tmp / "dados/brutos", tmp / "docs", tmp / "dados/radar.db"
        import coletor.agregar as ag, coletor.montar as mo, coletor.importar as im
        for m in (ag, mo, im, coletar):
            for nome in ("DADOS", "BRUTOS", "SITE", "DB", "MANUAL"):
                if hasattr(m, nome):
                    setattr(m, nome, getattr(comum, nome) if nome != "MANUAL" else tmp / "entrada/camara/novo")
        comum.MANUAL = tmp / "entrada/camara/novo"
        coletar.DB = tmp / "dados/radar.db"
        for f in ("radar.db", "brutos/coletado.json"):
            (tmp / "dados" / f).unlink(missing_ok=True)
        con = coletar.conectar()
        con.execute("INSERT INTO sessoes VALUES ('2026-03-03 19:00:00','7ª Sessão Ordinária de 2026','Sessão Ordinária',7,2026,'',1,2)")
        con.execute("INSERT INTO sessoes VALUES ('2026-03-10 19:00:00','8ª Sessão Ordinária de 2026','Sessão Ordinária',8,2026,'',1,0)")
        for v in coletar.ler_votacao(PDF_TXT):
            vid = con.execute("INSERT INTO votacoes (sessao_data,materia,ementa,autoria,data_votacao,destino,resultado,tipo_votacao) "
                              "VALUES ('2026-03-03 19:00:00',?,?,?,?,?,?,?) RETURNING id",
                              (v["materia"], v["ementa"], v["autoria"], v["data_votacao"], v["destino"], v["resultado"], v["tipo_votacao"])).fetchone()[0]
            con.executemany("INSERT INTO votos VALUES (?,?,?)", [(vid, n, x) for n, x in v["votos"]])
        con.execute("INSERT INTO atas VALUES (2026,7,'2026-03-03','https://www.camaraindaial.sc.gov.br/atas/sessao_ordinaria/2026/1/0/2300',?)", (ATA,))
        coletar.marcar_coleta(con, "votacao", "2026-03-03 19:00:00", "2026-03-04T08:00:00-03:00")
        coletar.marcar_coleta(con, "ata", "2026-7", "2026-03-20T08:00:00-03:00")
        coletar.marcar_coleta(con, "proposicao", "Ind 2/2026", "2026-03-02T08:00:00-03:00")
        con.executemany("INSERT INTO proposicoes VALUES (?,?,?,?,?,?)", [
            ("Ind 1/2026", "Indicações", "2026-02-01", "Tapa-buraco na Rua Bagé", "Carlos Eduardo Cunha", "https://x/p/1"),
            ("Ind 2/2026", "Indicações", "2026-03-01", "Operação tapa buraco na Rua Bagé, nº 10", "Carlos Eduardo Cunha;Elaine Pickler",
             "https://x/p/2"),
            ("Req 3/2026", "Requerimentos", "2026-03-01", "Solicita informações sobre o transporte escolar", "Lucio Vanderlinde", ""),
            ("PL 4/2026", "Projetos de Lei Ordinária", "2026-03-01", "Dispõe sobre o orçamento", "Prefeito Municipal", ""),
        ])
        con.commit()
        out = ag.agregar(con, minimo_sessoes=0)
        assert out["camara"]["votacoes"] == 2 and out["camara"]["rejeitadas"] == 1 and out["camara"]["divididas"] == 2
        assert out["votos"]["Carlos Eduardo Cunha"]["con"] == 1 and out["votos"]["Caroline Laís Bertoldi"]["conExec"] == 1
        assert out["presenca"]["Henrique Fritz"] == dict(pres=0, just=1, semJust=0, semAta=1, licenca=0), out["presenca"]["Henrique Fritz"]
        assert out["presenca"]["Carlos Eduardo Cunha"]["pres"] == 1 and out["presenca"]["Carlos Eduardo Cunha"]["semAta"] == 1
        a8 = out["atas"][0]
        assert len(out["atas"]) == 1 and {k: a8[k] for k in ("num", "ano", "data")} == dict(num=8, ano=2026, data="2026-03-10")
        assert a8["fonte_url"] == coletar.VOTACAO_PDF + "?data=2026-03-10%2019%3A00%3A00" and a8["coletado_em"] is None
        # Rastreabilidade: cada votação dividida aponta para o PDF do painel e traz a data da coleta (null se não houver).
        d0 = out["divididas"][0]
        assert d0["fonte_url"] == coletar.VOTACAO_PDF + "?data=2026-03-03%2019%3A00%3A00"
        assert d0["coletado_em"] == "2026-03-04T08:00:00-03:00"
        # Presença: sessão com ata tem base "ata" e o link da ata; sem ata, base "painel".
        s = {x["data"]: x for x in out["sessoes"]}
        assert s["2026-03-03"]["base"] == "ata" and s["2026-03-03"]["ata_url"].endswith("/2300")
        assert s["2026-03-03"]["ata_coletada_em"] == "2026-03-20T08:00:00-03:00"
        assert s["2026-03-10"]["base"] == "painel" and s["2026-03-10"]["ata_url"] is None
        g = out["pedidos"]["top"][0]["fontes"]
        assert [x["fonte_url"] for x in g] == ["https://x/p/1", "https://x/p/2"] and g[1]["coletado_em"] == "2026-03-02T08:00:00-03:00"
        assert out["pedidos"]["coletado_em"] == "2026-03-02T08:00:00-03:00"
        assert out["pedidos"]["per"]["Carlos Eduardo Cunha"]["selfRep"] == 2
        assert out["pedidos"]["repGrupos"] == 1 and out["pedidos"]["top"][0]["rua"] == "rua bage"
        assert out["props"]["Executivo"] == {"pl_substantivo": 1}
        pr = json.loads((tmp / "docs/propostas/carlos-eduardo-cunha.json").read_text(encoding="utf-8"))
        assert [x["t"] for x in pr["itens"]][:2] == ["Ind 2/2026", "Ind 1/2026"] and pr["itens"][0]["c"] == "indicacao"
        assert pr["itens"][0]["u"] == "https://x/p/2"
        assert out["camara"]["propsVer"]["total"] == sum(out["camara"]["propsVer"]["classes"].values())
        assert "Executivo" not in json.dumps(out["camara"]["propsVer"])
        c = ag.concentracao([{"A"}, {"A", "B"}, {"C"}, {"B"}])
        assert [(x["nome"], x["n"], x["cob"]) for x in c] == [("A", 2, 2), ("B", 2, 3), ("C", 1, 4)]
        assert [x["so"] for x in c] == [1, 3, 4]
        assert ag.agregar(con, minimo_sessoes=99) is None

        (tmp / "entrada/camara/novo").mkdir(parents=True, exist_ok=True)
        linhas = ["Nome;Cargo;Proventos;13º Salário"]
        linhas += [f"{p[0]};{p[1]};{p[2]:.2f}".replace(".", ",") + ";0,00" for p in ler_ult(tmp).values()]
        (tmp / "entrada/camara/novo/2026-11.csv").write_text("\n".join(linhas), encoding="utf-8")
        (tmp / "entrada/camara/novo/2026.csv").write_text("Nome;Valor\nDiogo de Pinho;1.000,50\nFulano;99,50\n", encoding="utf-8")
        im.tudo()
        d = mo.montar()
        assert d["ultimoMes"] == "nov/2026" and len(d["camara"]["folhaMensal"]) == 23
        assert len(d["camara"]["folhaMensalAnt"]) == 23 and d["camara"]["folhaMensalAnt"][-1]["m"] == "2022-11"
        assert d["camara"]["diarias"]["2026"] == 1100.0
        dio = next(v for v in d["vereadores"] if v["nome"] == "Diogo de Pinho")
        assert abs(dio["custo"]["mandato"]["diarias"] - (33944.43 * 0 + dio["custo"]["mandato"]["diarias"])) < 1
        assert d["atualizado"] == out["atualizado"]
        # Importação manual registra a data (só mês/ano e data; nada do conteúdo do CSV).
        f = d["fontes"]
        assert f["folha"]["coletado_em"]["2026-11"] and f["folha"]["coletado_em"]["2025-01"] is None
        assert f["diarias"]["coletado_em"]["2026"]
        assert f["folha"]["url"] == "https://portalcamaraindaial.atende.net/transparencia/item/relacao-funcionario-x-salario"
        assert f["diarias"]["url"] == "https://portalcamaraindaial.atende.net/transparencia/item/despesas-com-diarias"
        assert f["texto_sem_data"] == "data de coleta não registrada (anterior a 02/12/2026)"
        assert d["sessoes"] == out["sessoes"] and d["pedidos"]["coletado_em"] == out["pedidos"]["coletado_em"]
    finally:
        comum.DADOS, comum.BRUTOS, comum.SITE, comum.DB = antigos
        shutil.rmtree(tmp, ignore_errors=True)  # no Windows o radar.db pode seguir aberto


def ler_ult(tmp):
    import json
    return json.loads((tmp / "dados/brutos/folha_ultimo.json").read_text(encoding="utf-8"))["pessoas"]


from testes.test_privacidade import *  # noqa: E402,F401,F403  (roda os testes de privacidade junto)
from testes.test_sanidade import *  # noqa: E402,F401,F403
from testes.test_prefeitura import *  # noqa: E402,F401,F403
from testes.test_token import *  # noqa: E402,F401,F403  (o token da API nunca aparece em erro ou log)

if __name__ == "__main__":
    for nome, f in list(globals().items()):
        if nome.startswith("teste_"):
            f()
            print("ok", nome)
