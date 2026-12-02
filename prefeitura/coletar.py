"""Quem paga, Indaial? - coletor da Prefeitura (fontes oficiais com API pública, sem verificação anti-robô).

- PNCP (Portal Nacional de Contratações Públicas): contratos e contratações (dispensa, inexigibilidade etc.)
  de todos os órgãos do Município de Indaial (Prefeitura, fundos, autarquias), exceto a Câmara.
- SICONFI (Tesouro Nacional): despesa por função/subfunção (RREO Anexo 2) de Indaial e de cidades parecidas,
  para comparação por habitante.

Uso: python -m prefeitura.coletar   (incremental: só busca meses que ainda não tem, e refaz os 2 últimos)
Saída: prefeitura/brutos/*.json

Limite de tempo: o PNCP é lento e, com a pasta brutos/ vazia, levaria horas. Passados PREFEITURA_LIMITE_MIN minutos
(padrão 55) desde o início, o PNCP para no fim do órgão em andamento, descarta o mês incompleto (fica para a próxima
execução) e a coleta segue para SICONFI, RGF e vizinhos. Com o cache do workflow, cada dia continua de onde parou.
Os 55 min deixam ~20 min dos 75 da etapa no workflow: SICONFI + RGF levaram ~3 min com a pasta vazia (medido em
01/12/2026), e a folga cobre requisições que falham, cada uma com até 6 tentativas de 90 s.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

PASTA = Path(__file__).resolve().parent / "brutos"
PNCP = "https://pncp.gov.br/api/consulta/v1"
SICONFI = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo"
UA = {"User-Agent": "QuemPagaIndaial/1.0 (+https://quempagaindaial.com.br)", "Accept": "application/json"}
CAMARA = "83497560000120"
INICIO = date(2024, 1, 1)
MODALIDADES = {8: "Dispensa", 9: "Inexigibilidade"}
CIDADES = {4207502: "Indaial", 4218202: "Timbó", 4213203: "Pomerode", 4205902: "Gaspar",
           4214805: "Rio do Sul", 4215802: "São Bento do Sul", 4202404: "Blumenau"}
log = []
falhas = [0]
interrompido = [False]  # vira True quando o PNCP para pelo limite de tempo
INICIO_RELOGIO = time.monotonic()
LIMITE_SEG = float(os.environ.get("PREFEITURA_LIMITE_MIN") or 55) * 60


def tempo_esgotado():
    return time.monotonic() - INICIO_RELOGIO >= LIMITE_SEG


def get(url, params, tentativas=6):
    q = url + "?" + urllib.parse.urlencode(params)
    for t in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(q, headers=UA), timeout=90) as r:
                if r.status == 204:
                    return None
                corpo = r.read()
                return json.loads(corpo) if corpo else None
        except urllib.error.HTTPError as e:
            if e.code == 204:
                return None
            msg = f"HTTP {e.code} em {q}"
            if e.code == 429:
                time.sleep(30 * (t + 1))
                continue
            if e.code < 500:
                log.append(msg)
                falhas[0] += 1
                return None
        except Exception as e:
            msg = f"{type(e).__name__}: {e} em {q}"
        time.sleep(3 * (t + 1))
    log.append(msg)
    falhas[0] += 1
    return None


def meses(desde):
    hoje = date.today()
    a, m = desde.year, desde.month
    while (a, m) <= (hoje.year, hoje.month):
        ini = date(a, m, 1)
        fim = date(a + (m == 12), m % 12 + 1, 1)
        fim = date.fromordinal(fim.toordinal() - 1)
        yield f"{a}-{m:02d}", ini.strftime("%Y%m%d"), min(fim, hoje).strftime("%Y%m%d")
        a, m = a + (m == 12), m % 12 + 1


def paginado(endpoint, params):
    itens, pagina = [], 1
    while True:
        if tempo_esgotado():
            interrompido[0] = True
            return itens
        j = get(f"{PNCP}/{endpoint}", {**params, "pagina": pagina, "tamanhoPagina": 50})
        if not j or not j.get("data"):
            return itens
        itens += j["data"]
        if pagina >= (j.get("totalPaginas") or 1):
            return itens
        pagina += 1
        time.sleep(1.2)


def ler(nome, padrao):
    p = PASTA / nome
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else padrao


def gravar(nome, obj):
    # Grava num temporário e troca de uma vez: se o processo for morto no meio (timeout), o arquivo antigo fica inteiro.
    destino = PASTA / nome
    tmp = destino.with_name(destino.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, destino)


def orgaos():
    lista = get("https://pncp.gov.br/api/pncp/v1/orgaos/", {"razaoSocial": "INDAIAL"}) or []
    sel = [{"cnpj": o["cnpj"], "nome": o["razaoSocial"]} for o in lista
           if o.get("esferaId") == "M" and o["cnpj"] != CAMARA]
    gravar("orgaos.json", sel)
    print(f"Órgãos do município no PNCP: {len(sel)}")
    return sel


def coletar_pncp(orgs):
    contratos = ler("pncp_contratos.json", {})
    compras = ler("pncp_contratacoes.json", {})
    todos = list(meses(INICIO))
    recentes = {k for k, _, _ in todos[-2:]}
    feitos = set()
    for chave, ini, fim in todos:
        if chave in contratos and chave in compras and chave not in recentes:
            continue
        if tempo_esgotado():
            interrompido[0] = True
            break
        c_mes, p_mes = [], []
        antes = falhas[0]
        for o in orgs:
            if tempo_esgotado():
                interrompido[0] = True
                break
            c_mes += paginado("contratos", {"dataInicial": ini, "dataFinal": fim, "cnpjOrgao": o["cnpj"]})
            for cod in MODALIDADES:
                p_mes += paginado("contratacoes/publicacao", {"dataInicial": ini, "dataFinal": fim,
                                                               "codigoModalidadeContratacao": cod, "cnpj": o["cnpj"]})
                time.sleep(1.2)
            time.sleep(1.2)
        if interrompido[0]:
            break  # mês incompleto: não grava, fica para a próxima execução
        if falhas[0] > antes:
            print(f"  {chave}: falhou ({falhas[0] - antes} erros), fica para a próxima")
            continue
        contratos[chave], compras[chave] = c_mes, p_mes
        feitos.add(chave)
        gravar("pncp_contratos.json", contratos)
        gravar("pncp_contratacoes.json", compras)
        print(f"  {chave}: {len(c_mes)} contratos, {len(p_mes)} contratações")
    if interrompido[0]:
        faltam = [k for k, _, _ in todos
                  if k not in feitos and (k not in contratos or k not in compras or k in recentes)]
        aviso = (f"PNCP parou pelo limite de {LIMITE_SEG / 60:.0f} min; meses ainda por buscar ou atualizar: "
                 f"{len(faltam)} (continuam na próxima execução)")
        print("  " + aviso)
        log.append(aviso)
    return contratos, compras


def coletar_siconfi():
    rreo = ler("rreo_anexo2.json", {})
    hoje = date.today()
    for ano in range(2021, hoje.year + 1):
        for ibge, nome in CIDADES.items():
            chave = f"{ibge}-{ano}"
            if chave in rreo and ano < hoje.year - (hoje.month <= 2):
                continue
            achou = None
            for per in range(6, 0, -1):
                j = None
                for tipo in ("RREO", "RREO Simplificado"):
                    j = get(SICONFI, {"an_exercicio": ano, "nr_periodo": per, "co_tipo_demonstrativo": tipo,
                                      "no_anexo": "RREO-Anexo 02", "id_ente": ibge})
                    if j and j.get("items"):
                        break
                if j and j.get("items"):
                    achou = {"periodo": per, "cidade": nome,
                             "populacao": j["items"][0].get("populacao"),
                             "itens": [{"conta": i["conta"], "cod": i.get("cod_conta"), "coluna": i["coluna"], "valor": i["valor"]}
                                       for i in j["items"] if "LIQUIDADAS" in (i.get("coluna") or "").upper()]}
                    break
                time.sleep(0.5)
            if achou:
                rreo[chave] = achou
                print(f"  SICONFI {nome} {ano}: bimestre {achou['periodo']}, {len(achou['itens'])} linhas")
            gravar("rreo_anexo2.json", rreo)


RGF = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rgf"
RGF_CONTAS = {"DespesaComPessoalTotal": "dtp", "ReceitaCorrenteLiquidaAjustada": "rcl",
              "DespesaComPessoalAtivoBruta": "ativo", "DespesaComPessoalInativoEPensionistasBruta": "inativo",
              "DespesaComPessoalDecorrenteDeTerceirizacaoPorSubstituicaoBruta": "terc", "ObrigacoesPatronais": "patronal"}
PUBLICO = Path(__file__).resolve().parent.parent / "docs" / "prefeitura" / "pessoal.json"


def coletar_rgf():
    rgf = ler("rgf_anexo1.json", {})
    hoje = date.today()
    tentativas = [("Q", 3, "RGF"), ("Q", 2, "RGF"), ("Q", 1, "RGF"), ("S", 2, "RGF Simplificado"), ("S", 1, "RGF Simplificado")]
    for ano in range(2021, hoje.year + 1):
        for ibge, nome in CIDADES.items():
            chave = f"{ibge}-{ano}"
            atual = rgf.get(chave)
            if atual and atual.get("p") in ("Q3", "S2"):
                continue
            for pq, per, tipo in tentativas:
                j = get(RGF, {"an_exercicio": ano, "in_periodicidade": pq, "nr_periodo": per, "co_tipo_demonstrativo": tipo,
                              "no_anexo": "RGF-Anexo 01", "co_esfera": "M", "co_poder": "E", "id_ente": ibge})
                if j and j.get("items"):
                    r = {"cidade": nome, "ano": ano, "p": f"{pq}{per}", "pop": j["items"][0].get("populacao")}
                    for i in j["items"]:
                        k = RGF_CONTAS.get(i.get("cod_conta"))
                        col = i.get("coluna") or ""
                        if not k:
                            continue
                        if col.startswith("TOTAL") or col == "Valor":
                            r[k] = i["valor"]
                        if col.startswith("%") and k == "dtp":
                            r["pct"] = i["valor"]
                    rgf[chave] = r
                    print(f"  RGF {nome} {ano}: {r['p']}, {r.get('pct')}%")
                    break
                time.sleep(0.5)
    gravar("rgf_anexo1.json", rgf)
    linhas = sorted(rgf.values(), key=lambda r: (r["cidade"] != "Indaial", r["cidade"], r["ano"]))
    PUBLICO.write_text(json.dumps({"atualizado": f"{hoje:%d/%m/%Y}", "linhas": linhas}, ensure_ascii=False, separators=(",", ":")),
                       encoding="utf-8")

FUNCOES = {"Legislativa", "Judiciária", "Essencial à Justiça", "Administração", "Defesa Nacional", "Segurança Pública",
           "Relações Exteriores", "Assistência Social", "Previdência Social", "Saúde", "Trabalho", "Educação", "Cultura",
           "Direitos da Cidadania", "Urbanismo", "Habitação", "Saneamento", "Gestão Ambiental", "Ciência e Tecnologia",
           "Agricultura", "Organização Agrária", "Indústria", "Comércio e Serviços", "Comunicações", "Energia",
           "Transporte", "Desporto e Lazer", "Encargos Especiais"}
NOMES_F = {"Legislativa": "Legislativa (Câmara)", "Encargos Especiais": "Encargos especiais (dívida)"}
VIZINHOS = Path(__file__).resolve().parent.parent / "docs" / "vizinhos.json"


def _sub(nome):
    if " - Administração Geral" in nome:
        return "Administração geral da área"
    if " - Demais Subfunções" in nome:
        return "Outras"
    return nome


def gerar_vizinhos():
    rreo = ler("rreo_anexo2.json", {})
    anos = {}
    for chave, x in rreo.items():
        ibge, ano = chave.split("-")
        if not x.get("populacao"):
            continue
        tot, funcs, atual = 0, [], None
        for i in x["itens"]:
            if "ATÉ" not in (i.get("coluna") or "").upper():
                continue
            conta = i["conta"]
            if conta.startswith("DESPESAS (EXCETO"):
                tot = i["valor"]
                continue
            if conta.startswith("DESPESAS (INTRA") or conta.startswith("TOTAL"):
                break
            if conta in FUNCOES:
                atual = [NOMES_F.get(conta, conta), round(i["valor"], 2), []]
                funcs.append(atual)
            elif atual:
                atual[2].append([_sub(conta), round(i["valor"], 2)])
        if tot and funcs:
            anos.setdefault(ano, {})[x["cidade"]] = {"p": x["periodo"], "pop": x["populacao"], "tot": round(tot, 2), "f": funcs}
    VIZINHOS.write_text(json.dumps({"atualizado": f"{date.today():%d/%m/%Y}", "anos": anos}, ensure_ascii=False,
                                   separators=(",", ":")), encoding="utf-8")
    print(f"  Vizinhos: {sum(len(v) for v in anos.values())} cidade-ano")


def main():
    PASTA.mkdir(exist_ok=True)
    print(f"Prefeitura: coleta iniciada {date.today():%d/%m/%Y}")
    orgs = orgaos() or ler("orgaos.json", [])
    if orgs:
        coletar_pncp(orgs)
    coletar_siconfi()
    coletar_rgf()
    gerar_vizinhos()
    if log:
        print("\nAvisos (" + str(len(log)) + "):\n- " + "\n- ".join(log[:40]))
    print("Prefeitura: coleta terminada")
    sys.stdout.flush()


if __name__ == "__main__":
    main()
