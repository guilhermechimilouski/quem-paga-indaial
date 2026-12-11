"""Transforma o banco coletado (dados/radar.db) nos números que o site usa (dados/brutos/coletado.json).

Rastreabilidade: cada votação dividida, sessão e grupo de pedidos leva a URL da fonte oficial (fonte_url) e a data
da coleta (coletado_em, ISO 8601). coletado_em é null para o que foi coletado antes de 02/12/2026, quando a data
ainda não era guardada.
"""
import collections
import re
from datetime import date

from .classificar import SIMBOLICAS, rua, tema, tipo_prop
from prefeitura.privacidade import redigir
from .comum import BRUTOS, SITE, gravar, identificar, ler, up, vereadores

PLENARIO = ("Sessão Ordinária", "Sessão Extraordinária")
CLASSES = ["indicacao", "mocao_aplauso", "mocao_pesar", "mocao_posicionamento", "pl_rua", "titulo", "data_comemorativa",
           "utilidade_publica", "pl_substantivo", "req_info", "req_outros", "outros"]


def ausencias(texto, lista, votaram=()):
    """Lê o trecho da ata antes de 'número legal' e devolve {vereador: 'licenca'|'just'|'semJust'}.
    Quem votou na sessão estava presente: o nome dele na frase (ex.: o secretário que lê as ausências) é ignorado."""
    t = up(texto)
    corte = t.find("NUMERO LEGAL")
    trecho = t[:corte] if corte > 0 else t[:4000]
    saida = {}
    def motivo(txt):
        if "LICENC" in txt:
            return "licenca"
        if re.search(r"JUSTIFIC|ATESTADO|MOTIVO|\(", txt):
            return "just"
        return None

    for clausula in re.split(r"[.;]\s", trecho):
        if "AUSEN" not in clausula and "LICENC" not in clausula:
            continue
        achados = []
        for v in lista:
            m = re.search(up(v["token"]).replace("\\B", "\\b"), clausula)
            if m and v["nome"] not in votaram:
                achados.append((m.start(), v["nome"]))
        achados.sort()
        cauda = motivo(clausula[achados[-1][0]:]) if achados else None
        for i, (ini, nome) in enumerate(achados):
            fim = achados[i + 1][0] if i + 1 < len(achados) else len(clausula)
            saida[nome] = motivo(clausula[ini:fim]) or cauda or "semJust"
    return saida


def _coletas(con, tipo):
    try:
        return dict(con.execute("SELECT chave, coletado_em FROM coletas WHERE tipo=?", (tipo,)))
    except Exception:  # banco antigo, sem a tabela coletas
        return {}


def _prop_campos(achado):
    return dict(proposicao_titulo=achado[0], proposicao_url=achado[1]) if achado else dict(proposicao_titulo=None,
                                                                                            proposicao_url=None)


def proposicao_da_votacao(materia, titulos):
    """Proposição oficial citada no texto da votação: o título exato ou, em votações de pedido (urgência, vista,
    adiamento) e de emendas, o título mais longo que aparece dentro do texto. None quando nenhum bate.
    titulos: {título normalizado: (título, link)}."""
    m = up(materia)
    if m in titulos:
        return titulos[m]
    achados = [k for k in titulos if k in m]
    return titulos[max(achados, key=len)] if achados else None


def proposicoes(con, lista, nomes):
    props = {n: collections.Counter() for n in nomes + ["Executivo"]}
    ind_t, inf_t = collections.Counter(), collections.Counter()
    per = {n: dict(ind=collections.Counter(), inf=collections.Counter(), grupos=collections.Counter()) for n in nomes}
    grupos = collections.defaultdict(lambda: dict(n=0, de="9999", ate="0000", aut=collections.Counter(), fontes=[]))
    quando = _coletas(con, "proposicao")
    total_props, ultima_coleta = 0, None
    itens = {n: [] for n in nomes}
    cam = collections.Counter()
    simb_aut = []
    for titulo, tipo, data, ementa, autoria, link in con.execute(
            "SELECT titulo, tipo, data, ementa, autoria, link FROM proposicoes WHERE data >= '2025-01-01'"):
        if quando.get(titulo) and (ultima_coleta is None or quando[titulo] > ultima_coleta):
            ultima_coleta = quando[titulo]
        total_props += 1
        classe = tipo_prop(tipo, ementa)
        autores = [x for x in (autoria or "").split(";") if x.strip()]
        quem = set()
        for a in autores:
            n = identificar(a, lista) or ("Executivo" if re.search(r"PREFEIT|EXECUTIVO", up(a)) else None)
            if n:
                quem.add(n)
        for n in quem:
            props[n][classe] += 1
        if quem & set(nomes):
            cam[classe] += 1
            if classe in SIMBOLICAS:
                simb_aut.append(quem & set(nomes))
            it = dict(c=classe, t=titulo, d=(data or "")[:10], e=redigir(re.sub(r"\s+", " ", ementa or "").strip())[:400],
                      u=link or None)
            for n in quem & set(nomes):
                itens[n].append(it)
        if classe not in ("indicacao", "req_info"):
            continue
        tm = tema(ementa)
        (ind_t if classe == "indicacao" else inf_t)[tm] += 1
        r = rua(ementa) if classe == "indicacao" else None
        for n in quem & set(nomes):
            per[n]["ind" if classe == "indicacao" else "inf"][tm] += 1
            if r:
                per[n]["grupos"][f"{tm}|{r}"] += 1
        if r:
            g = grupos[(tm, r)]
            g["n"] += 1
            g["de"], g["ate"] = min(g["de"], data[:10]), max(g["ate"], data[:10])
            g["fontes"].append(dict(titulo=titulo, fonte_url=link or None, coletado_em=quando.get(titulo)))
            for n in quem & set(nomes):
                g["aut"][n] += 1

    rep = [g for g in grupos.values() if g["n"] > 1]
    top = sorted(([k, g] for k, g in grupos.items() if g["n"] > 1), key=lambda x: -x[1]["n"])[:30]
    pedidos = dict(
        per={n: dict(ind=dict(per[n]["ind"]), inf=dict(per[n]["inf"]),
                     selfRep=sum(c for c in per[n]["grupos"].values() if c > 1),
                     selfTop=[[k, c] for k, c in per[n]["grupos"].most_common(5) if c > 1]) for n in nomes},
        top=[dict(tema=k[0], rua=k[1], n=g["n"], de=g["de"], ate=g["ate"], aut=dict(g["aut"]), fontes=g["fontes"]) for k, g in top],
        indT=dict(ind_t), infT=dict(inf_t), repGrupos=len(rep), repPedidos=sum(g["n"] for g in rep),
        indTotal=sum(ind_t.values()), infTotal=sum(inf_t.values()))

    props = {n: {c: props[n][c] for c in CLASSES if props[n][c]} for n in props}
    pedidos["coletado_em"] = ultima_coleta
    gravar_propostas(lista, itens, ultima_coleta)
    camara = dict(classes={c: cam[c] for c in CLASSES if cam[c]}, total=sum(cam.values()),
                  simbolicas=sum(cam[c] for c in SIMBOLICAS), autores=concentracao(simb_aut))
    return props, pedidos, total_props, camara


def concentracao(conjuntos):
    """Vereadores em ordem de propostas simbólicas em que aparecem como autor (n) e quantas das propostas
    simbólicas têm pelo menos um dos k primeiros como autor (cob) e quantas têm autores só entre os k primeiros (so).
    Proposta coletiva conta para todos os autores."""
    cont = collections.Counter(n for a in conjuntos for n in a)
    ordem = sorted(cont, key=lambda n: (-cont[n], n))
    saida, vistos = [], set()
    for n in ordem:
        vistos.add(n)
        saida.append(dict(nome=n, n=cont[n], cob=sum(1 for a in conjuntos if a & vistos),
                          so=sum(1 for a in conjuntos if a <= vistos)))
    return saida


def gravar_propostas(lista, itens, coletado_em):
    """Uma lista por vereador (docs/propostas/<slug>.json), lida pelo site só quando alguém abre um grupo.
    Mais nova primeiro. A ementa passa pela redação de dados pessoais (CPF, telefone etc.)."""
    for v in lista:
        xs = sorted(itens.get(v["nome"], []), key=lambda x: x["d"], reverse=True)
        gravar(SITE / "propostas" / f'{v["slug"]}.json', dict(nome=v["nome"], coletado_em=coletado_em, itens=xs), compacto=True)


def agregar(con, minimo_sessoes=None):
    lista = vereadores()
    nomes = [v["nome"] for v in lista]
    hoje = date.today().isoformat()
    seed = ler(BRUTOS / "base_v1.json", {})
    minimo = minimo_sessoes if minimo_sessoes is not None else seed.get("camara", {}).get("sessoes", 0)

    sess = con.execute("SELECT data, tipo, numero, ano, link FROM sessoes WHERE tipo IN (?,?) AND data >= '2025-01-01' AND data <= ? "
                       "AND votacao_coletada = 1 ORDER BY data", (*PLENARIO, hoje + " 23:59")).fetchall()
    if len(sess) < minimo:
        print(f"Votações e presença NÃO atualizadas: só {len(sess)} sessões com votação lida (o site já tem {minimo}). "
              "A coleta diária no computador completa isso. Proposições e pedidos foram atualizados.")
        if not con.execute("SELECT COUNT(*) FROM proposicoes").fetchone()[0]:
            return None
        anterior = ler(BRUTOS / "coletado.json", {}) or {}
        props, pedidos, total_props, cam_props = proposicoes(con, lista, nomes)
        anterior.update(atualizadoProps=date.today().strftime("%d/%m/%Y"), props=props, pedidos=pedidos)
        anterior.setdefault("camara", {}).update(propsTotal=total_props, propsVer=cam_props)
        gravar(BRUTOS / "coletado.json", anterior)
        return None

    atas = {(a, n): (d, t, link) for a, n, d, t, link in con.execute("SELECT ano, numero, data, texto, link FROM atas")}
    from .coletar import url_painel
    q_vot, q_ata = _coletas(con, "votacao"), _coletas(con, "ata")
    titulos_props = {up(t): (t, l) for t, l in con.execute("SELECT titulo, link FROM proposicoes") if t and l}
    vot = con.execute("SELECT id, sessao_data, materia, ementa, autoria, resultado, tipo_votacao FROM votacoes "
                      "WHERE sessao_data >= '2025-01-01' ORDER BY sessao_data, data_votacao").fetchall()
    votos = collections.defaultdict(dict)
    for vid, quem, voto in con.execute("SELECT votacao_id, vereador, voto FROM votos"):
        n = identificar(quem, lista)
        if n:
            votos[vid][n] = up(voto)

    # sessões sem ata (só ordinárias têm ata publicada nessa página)
    sem_ata = [dict(num=n, ano=a, data=d[:10], fonte_url=url_painel(d), pauta_url=link or None, coletado_em=q_vot.get(d))
               for d, t, n, a, link in sess if t == "Sessão Ordinária" and n and (a, n) not in atas]
    sem_ata_datas = {x["data"] for x in sem_ata}

    # votos e votações divididas
    agg = {n: dict(fav=0, con=0, conExec=0, nr=0, abs=0, pres=0, sessoes=0, semVoto=0) for n in nomes}
    votou = collections.defaultdict(set)
    div, rej, nominais, vot_sem_ata = [], 0, 0, 0
    for vid, sdata, materia, ementa, autoria, resultado, tipo in vot:
        vs = votos.get(vid, {})
        if not vs:
            continue
        nominais += 1
        d = sdata[:10]
        vot_sem_ata += d in sem_ata_datas
        exec_ = bool(re.search(r"EXECUTIVO|PREFEIT", up(autoria)))
        for n, v in vs.items():
            if v.startswith("FAVOR"):
                agg[n]["fav"] += 1
            elif v.startswith("CONTR"):
                agg[n]["con"] += 1
                agg[n]["conExec"] += exec_
            elif v.startswith("NAO REG") or v.startswith("AUSENTE"):
                agg[n]["nr"] += 1
            elif v.startswith("ABST"):
                agg[n]["abs"] += 1
            elif v.startswith("PRESID"):
                agg[n]["pres"] += 1
            if not (v.startswith("NAO REG") or v.startswith("AUSENTE")):
                votou[d].add(n)
        contra = [n for n in nomes if vs.get(n, "").startswith("CONTR")]
        rejeitada = up(resultado).startswith("REJEIT")
        rej += rejeitada
        if contra or rejeitada:
            fav = sum(1 for x in vs.values() if x.startswith("FAVOR"))
            res = ("Rejeitado" if rejeitada else "Aprovado") + f" · {fav} a favor · contra {len(contra)}"
            div.append(dict(data=d, materia=materia.strip(), ementa=(ementa or "").strip().rstrip(".").capitalize()
                            if (ementa or "").isupper() else (ementa or "").strip(),
                            autoria="Prefeitura" if exec_ else (autoria or "").strip(), rejeitada=rejeitada,
                            resultado=res, contra=contra, semAta=d in sem_ata_datas,
                            fonte_url=url_painel(sdata), coletado_em=q_vot.get(sdata),
                            **_prop_campos(proposicao_da_votacao(materia.strip(), titulos_props))))
    contra_idx = {n: [i for i, x in enumerate(div) if n in x["contra"]] for n in nomes}

    # presença
    # Cada sessão diz de onde veio a presença: "ata" (ausências lidas na ata publicada) ou "painel" (sem ata:
    # presente quem votou no painel eletrônico; é inferência, e quem não votou fica como "semAta").
    pres = {n: dict(pres=0, just=0, semJust=0, semAta=0, licenca=0) for n in nomes}
    sessoes = []
    for d_full, t, num, ano, link in sess:
        d = d_full[:10]
        ata = atas.get((ano, num)) if t == "Sessão Ordinária" else None
        sessoes.append(dict(data=d, tipo=t, num=num, ano=ano, base="ata" if ata else "painel",
                            ata_url=ata[2] if ata else None, ata_coletada_em=q_ata.get(f"{ano}-{num}") if ata else None,
                            painel_url=url_painel(d_full), pauta_url=link or None, painel_coletado_em=q_vot.get(d_full)))
        aus = ausencias(ata[1], lista, votou[d]) if ata else {}
        for n in nomes:
            agg[n]["sessoes"] += 1
            if n not in votou[d]:
                agg[n]["semVoto"] += 1
            if n in aus:
                pres[n][aus[n]] += 1
            elif ata or n in votou[d]:
                pres[n]["pres"] += 1
            else:
                pres[n]["semAta"] += 1

    props, pedidos, total_props, cam_props = proposicoes(con, lista, nomes)

    out = dict(
        atualizado=date.today().strftime("%d/%m/%Y"),
        props=props,
        votos=agg, contra=contra_idx, divididas=div, atas=sem_ata, presenca=pres, pedidos=pedidos, sessoes=sessoes,
        camara=dict(votacoes=nominais, sessoes=len(sess), rejeitadas=rej, divididas=len(div),
                    rejSemAta=sum(1 for x in div if x["rejeitada"] and x["semAta"]),
                    divSemAta=sum(1 for x in div if x["semAta"]), votSemAta=vot_sem_ata, propsTotal=total_props,
                    propsVer=cam_props))
    gravar(BRUTOS / "coletado.json", out)
    print(f"Agregado: {nominais} votações, {len(sess)} sessões, {len(div)} divididas, {len(sem_ata)} sem ata, {total_props} proposições")
    return out
