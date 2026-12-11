"""Páginas estáticas para o Google: uma por vereador, sitemap e lista de links na página inicial.

Lê docs/data.json (gerado por montar.py) e escreve:
  docs/vereador/<slug>/index.html
  docs/sitemap.xml
  bloco de links entre <!--VEREADORES--> e <!--/VEREADORES--> em docs/index.html
"""
import html
import json
import re
from datetime import datetime, timedelta, timezone

from . import comum
from .classificar import SIMBOLICAS

URL = "https://quempagaindaial.com.br"
NOME_SITE = "Quem paga, Indaial?"
AUTOR = "Guilherme Patrick Chimilouski Glatz"


def brl(v):
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return "R$ " + s


def brl0(v):
    return "R$ " + f"{round(v):,}".replace(",", ".")


def esc(s):
    return html.escape(str(s), quote=True)


def url_ok(u):
    """Link vindo de dados só vira href se começar com https:// (bloqueia javascript:, data: etc.)."""
    return isinstance(u, str) and u.strip().lower().startswith("https://")


def link(u, rot, extra=' rel="nofollow"'):
    return f'<a href="{esc(u.strip())}"{extra}>{esc(rot)}</a>' if url_ok(u) else esc(rot)


# Mesma política das páginas principais; o único script executável é o /rastro.js (botão "fonte" e selos).
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; "
       "img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; "
       "frame-src 'none'")


def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c") + "</script>"


def cargo(v):
    f = (v.get("funcao") or "").strip()
    return f"Vereador ({f})" if f and f.lower() != "vereador" else "Vereador"


TRE_SC = ("https://apps.tre-sc.jus.br/site/fileadmin/arquivos/eleicoes/eleicoes2024/resultados_turno_1/"
          "relatorios_totalizacao_municipio/TOT2024_INDAIAL.pdf")


def dt(iso):
    return "/".join(reversed(iso[:10].split("-")))


def coleta(mapa, sem):
    """Texto de "coletado em" a partir de {referência: data ISO ou None}. Nunca estima uma data."""
    com = sorted(c for c in (mapa or {}).values() if c)
    if not com:
        return sem
    a, b = dt(com[0]), dt(com[-1])
    txt = f"coletado em {a}" if a == b else f"coletado entre {a} e {b}"
    return txt if len(com) == len(mapa) else f"{txt} ({len(com)} de {len(mapa)}); demais: {sem}"


def fonte(url, mapa, sem, rot="fonte"):
    return f'<span class="src">{link(url, rot)} · {esc(coleta(mapa, sem))}</span>'


def fx(*linhas):
    """Um só botão "fonte" por bloco; ao clicar, mostra as fontes do bloco (sem repetir) e a data da coleta."""
    u = list(dict.fromkeys(x for x in linhas if x))
    if not u:
        return ""
    return ('<span class="fx"><button type="button" class="fx-b" aria-expanded="false">fonte</button>'
            f'<span class="fx-p" role="group" aria-label="Fonte e data da coleta" hidden>{"".join(u)}</span></span>')


def meta(ate, *linhas):
    """Linha discreta do bloco: "dados até ..." + botão "fonte"."""
    a = f'<span class="ate">dados até {esc(ate)}</span>' if ate else ""
    f = fx(*linhas)
    return f'<span class="meta">{a}{f}</span>' if a or f else ""


def selo(cls, ic, nome, texto):
    t = esc(f"{nome}: {texto}")
    return f'<button type="button" class="selo {cls}" data-tip="{t}" aria-label="{t}">{ic}</button>'


SELO_EST = selo("est", "≈", "Estimado", "calculado pelo site, não publicado pela Câmara: 20% sobre os salários "
                "(Lei 8.212/1991, art. 22, I). Não inclui RAT/FAP.")
AUTO_PAINEL = selo("auto", "A", "Classificação automática", "em sessão sem ata publicada, a presença é inferida pelo voto "
                   "no painel eletrônico: quem votou conta como presente.")
AUTO_EXEC = selo("auto", "A", "Classificação automática", 'votação em que a autoria registrada no painel cita "Executivo" '
                 'ou "Prefeito". Pode errar.')


def pagina(v, d):
    slug, nome = v["slug"], v["nome"]
    F = d.get("fontes") or {}
    sem = F.get("texto_sem_data") or "data de coleta não registrada (anterior a 02/12/2026)"
    fo, di = F.get("folha") or {}, F.get("diarias") or {}
    ult = d["camara"]["folhaMensal"][-1]["m"] if d.get("camara", {}).get("folhaMensal") else None
    sess = sorted(d.get("sessoes") or [], key=lambda s: s["data"])
    n_painel = sum(1 for s in sess if s.get("base") == "painel")
    ate_vot = dt(sess[-1]["data"]) if sess else "–"
    f_folha = fonte(fo.get("url", ""), fo.get("coletado_em") or {"x": None}, sem, "Folha da Câmara (Portal da Transparência)")
    f_mes = fonte(fo.get("url", ""), {ult: (fo.get("coletado_em") or {}).get(ult)}, sem,
                  "Folha da Câmara, último mês (Portal da Transparência)")
    anos = sorted((d["camara"].get("diarias") or {}).keys())
    f_diar = fonte(di.get("url", ""), {a: (di.get("coletado_em") or {}).get(a) for a in anos} or {"x": None}, sem, "Diárias (Portal da Transparência)")
    f_vot = fonte(sess[-1].get("painel_url") if sess else "", {s["data"]: s.get("painel_coletado_em") for s in sess} or {"x": None},
                  sem, "Painel de votação de cada sessão (link: a última)")
    url = f"{URL}/vereador/{slug}/"
    man, mes = v["custo"]["mandato"], v["custo"]["mesAtual"]
    p, vt, pr = v["presenca"], v["votos"], v["props"]
    sessoes = p["pres"] + p["just"] + p["semJust"] + p["licenca"]
    titulo = f"Quanto ganha e quanto custa o vereador {nome} | Indaial"
    desc = (f"{nome} ({v['partido']}) custou {brl0(man['total'])} aos cofres de Indaial no mandato "
            f"({d['periodoFolha']}): salário, assessores, diárias e encargos. Veja presença, votos e pedidos, com fonte oficial.")
    ass = "".join(f"<li>{esc(a['nome'])}, {esc(a['cargo'])}: {brl(a['bruto'])}</li>" for a in mes["assessores"]) or "<li>Nenhum assessor na folha do mês.</li>"
    props = {"indicacao": "Indicações", "req_info": "Pedidos de informação", "pl_substantivo": "Projetos de lei (conteúdo)",
             "utilidade_publica": "Utilidade pública de entidades", "req_outros": "Outros requerimentos",
             "mocao_aplauso": "Moções de aplauso (simbólica)", "mocao_pesar": "Moções de pesar (simbólica)",
             "mocao_posicionamento": "Moções de apoio, apelo ou repúdio (simbólica)",
             "pl_rua": "Nomes de rua, praça ou prédio (simbólica)", "titulo": "Títulos de cidadão (simbólica)",
             "data_comemorativa": "Datas comemorativas (simbólica)", "outros": "Outros"}
    simb = sum(pr.get(k, 0) for k in SIMBOLICAS)
    tot = sum(pr.values())
    lp = (f"<li><b>Simbólicas: {simb} de {tot} propostas ({(100 * simb / tot if tot else 0):.0f}%)</b></li>"
          + "".join(f"<li>{rot}: {pr[k]}</li>" for k, rot in props.items() if pr.get(k)))
    ld = [
        {"@context": "https://schema.org", "@type": "ProfilePage", "url": url, "name": titulo, "inLanguage": "pt-BR",
         "dateCreated": "2026-11-16T00:00:00-03:00",
         "dateModified": datetime.now(timezone(timedelta(hours=-3))).replace(microsecond=0).isoformat(),
         "mainEntity": {"@type": "Person", "name": nome, "jobTitle": cargo(v), "sameAs": [v["perfil"]],
                        "memberOf": {"@type": "GovernmentOrganization", "name": "Câmara Municipal de Indaial",
                                     "url": "https://www.camaraindaial.sc.gov.br"},
                        "affiliation": {"@type": "Organization", "name": v["partido"]}}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": NOME_SITE, "item": URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "Vereadores", "item": URL + "/#vereadores"},
            {"@type": "ListItem", "position": 3, "name": nome, "item": url}]},
    ]
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<title>{esc(titulo)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="profile">
<meta property="og:locale" content="pt_BR">
<meta property="og:site_name" content="{NOME_SITE}">
<meta property="og:title" content="{esc(titulo)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{URL}/og-site.png">
<meta property="og:image:alt" content="Quem paga, Indaial? Quanto custa cada vereador">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#b3121f">
<link rel="stylesheet" href="../../rastro.css">
{jsonld(ld)}
<style>
body{{margin:0;background:#f2f1ed;color:#15171c;font:16px/1.55 "IBM Plex Sans","Segoe UI",Roboto,sans-serif}}
.w{{max-width:760px;margin:0 auto;padding:20px}}
a{{color:#b3121f}}
.logo{{font:900 20px "Archivo",Arial,sans-serif;text-decoration:none;color:#15171c}}.logo span{{color:#b3121f}}
h1{{font:900 30px/1.15 "Archivo",Arial,sans-serif;margin:18px 0 6px}}
h2{{font:700 19px "Archivo",Arial,sans-serif;margin:26px 0 8px}}
.card{{background:#fff;border:1px solid #e1dfd9;border-radius:14px;padding:16px 18px;margin:12px 0}}
.big{{font:900 34px "Archivo",Arial,sans-serif;color:#b3121f}}
.mut{{color:#61656e;font-size:14px}}
.btn{{display:inline-block;background:#b3121f;color:#fff;text-decoration:none;padding:10px 16px;border-radius:10px;font-weight:600}}
ul{{padding-left:20px}}
</style>
</head>
<body>
<div class="w">
<a class="logo" href="/">Quem paga, <span>Indaial?</span></a>
<nav class="mut"><a href="/">Início</a> › <a href="/#vereadores">Vereadores</a> › {esc(nome)}</nav>
<h1>{esc(nome)}</h1>
<p class="mut">{esc(cargo(v))} · {esc(v['partido'])} · {v['votosEleicao']} votos em 2024 (<a href="{TRE_SC}" rel="nofollow">fonte: TRE-SC</a>) · {link(v.get('perfil'), 'perfil oficial na Câmara')}</p>

<div class="card">
<div class="mut">Custo total no mandato ({esc(d['periodoFolha'])}), com o INSS estimado{SELO_EST}</div>
<div class="big">{brl(man['total'])}</div>
<div class="mut">Sem o INSS estimado: <b>{brl(man['total'] - man['patronal'])}</b></div>
<ul>
<li>Salário do vereador: {brl(man['subsidio'])}</li>
<li>Salários de assessores: {brl(man['assessores'])}</li>
<li>Diárias: {brl(man['diarias'])}</li>
<li>INSS pago pela Câmara (estimado, 20% sobre os salários): {brl(man['patronal'])}</li>
</ul>
{meta(f"{d['ultimoMes']} (folha)", f_folha, f_diar)}
</div>

<h2>Quanto custa em {esc(d['ultimoMes'])}</h2>
<div class="card">
<p>Salário do vereador: <b>{brl(mes['subsidio'])}</b></p>
<ul>{ass}</ul>
<p>Total do gabinete no mês: <b>{brl(mes['total'])}</b></p>
{meta(f"{d['ultimoMes']} (folha)", f_mes)}
</div>

<h2>Presença</h2>
<div class="card">
<p>Presente em <b>{p['pres']}</b> de {sessoes} sessões. Faltas registradas em ata: {p['just'] + p['semJust']}. Licenças: {p['licenca']}. {f"Sessões sem ata publicada e sem voto (fora da conta até a Câmara publicar a ata): {p['semAta']}." if p['semAta'] else ""}</p>
{f'<p class="mut">Em {n_painel} sessões sem ata publicada, a presença foi inferida pelo voto no painel eletrônico.{AUTO_PAINEL}</p>' if n_painel else ""}
{meta(f"{ate_vot} (última sessão lida)", f_vot)}
</div>

<h2>Como vota</h2>
<div class="card">
<ul><li>A favor: <b>{vt['fav']}</b></li><li>Contra: <b>{vt['con']}</b> (contra projetos da Prefeitura: {vt['conExec']}{AUTO_EXEC})</li>{f"<li>Abstenções: {vt['abs']}</li>" if vt['abs'] else ""}<li>Sem voto registrado: {vt['nr']}</li>{f"<li>Presidindo a sessão (não vota): {vt['pres']}</li>" if vt['pres'] else ""}</ul>
{meta(f"{ate_vot} (última sessão lida)", f_vot)}
</div>

<h2>O que propõe</h2>
<div class="card"><ul>{lp}</ul>
{meta('', fonte((F.get('proposicoes') or {}).get('url', ''), {'p': (F.get('proposicoes') or {}).get('coletado_em')}, sem, 'Proposições (dados abertos da Câmara)'))}</div>

<p><a class="btn" href="/#v-{esc(slug)}">Ver a página completa, com gráficos e cada votação</a></p>
<p class="mut">Última execução da coleta: {esc(d['atualizado'])}. Fontes: Portal da Transparência da Câmara de Indaial, API de dados abertos, relatórios do painel de votação e atas oficiais. O site não dá nota nem apoia partido. Encontrou um erro? <a href="/#sobre">Veja como pedir correção</a>.</p>
</div>
<script src="../../rastro.js"></script>
</body>
</html>
"""


def sitemap(vs, hoje):
    urls = [(URL + "/", "1.0"), (URL + "/prefeitura/", "0.9")] + [(f"{URL}/vereador/{v['slug']}/", "0.8") for v in vs]
    itens = "\n".join(f"  <url><loc>{u}</loc><lastmod>{hoje}</lastmod><changefreq>daily</changefreq><priority>{p}</priority></url>" for u, p in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{itens}\n</urlset>\n'


def links_home(vs):
    li = "".join(f'<li><a href="/vereador/{v["slug"]}/">{esc(v["nome"])} ({esc(v["partido"])})</a></li>' for v in sorted(vs, key=lambda x: x["nome"]))
    return f'<!--VEREADORES--><nav class="wrap seo-links" aria-label="Páginas dos vereadores"><b>Vereadores de Indaial:</b><ul>{li}</ul></nav><!--/VEREADORES-->'


def gerar():
    d = json.loads((comum.SITE / "data.json").read_text(encoding="utf-8"))
    vs = d["vereadores"]
    for v in vs:
        pasta = comum.SITE / "vereador" / v["slug"]
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / "index.html").write_text(pagina(v, d), encoding="utf-8")
    hoje = datetime.now().strftime("%Y-%m-%d")
    (comum.SITE / "sitemap.xml").write_text(sitemap(vs, hoje), encoding="utf-8")
    idx = comum.SITE / "index.html"
    t = idx.read_text(encoding="utf-8")
    bloco = links_home(vs)
    if "<!--VEREADORES-->" in t:
        t = re.sub(r"<!--VEREADORES-->.*?<!--/VEREADORES-->", lambda _: bloco, t, flags=re.S)
    else:
        t = t.replace("<footer class=\"wrap\">", bloco + "\n<footer class=\"wrap\">", 1)
    idx.write_text(t, encoding="utf-8")
    print(f"Páginas de {len(vs)} vereadores, sitemap e links da página inicial gerados")
