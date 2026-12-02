"""Quem paga, Indaial? - servidores da Prefeitura por vínculo.

Lê as exportações manuais do Portal da Transparência (indaial.atende.net > Pessoal), uma pasta por mês:
  entrada/pessoal/AAAA-MM/  com a "Relação de Funcionários" e a "Relação Funcionário x Salário" (CSV, qualquer nome)
  e, opcional, "Cargos em Comissão" (para a tabela de remuneração dos cargos CC).
Os arquivos têm nomes de pessoas: ficam só no computador (pasta entrada/ está no .gitignore).
Gera docs/prefeitura/vinculos.json só com totais (sem nomes, matrículas ou valores individuais).

Uso: python -m prefeitura.pessoal_vinculos
"""
import csv
import io
import json
import re
import statistics as st
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "entrada" / "pessoal"
SAIDA = RAIZ / "docs" / "prefeitura" / "vinculos.json"
ROTULOS = {"ESTATUTARIO": "Concursados (estatutários)", "ESPEC ADM": "Temporários (processo seletivo)",
           "CELETISTA": "Celetistas (agentes de saúde)", "COMISSIONADO": "Comissionados sem concurso",
           "EFETIVO EM COMISSAO": "Concursados em cargo de comissão", "ESTAGIARIOS": "Estagiários",
           "CONSELHO TUTELAR": "Conselho Tutelar", "ELT": "Prefeito e vice"}


def ler_csv(p):
    bruto = p.read_bytes()
    for enc in ("utf-8-sig", "latin-1"):
        try:
            txt = bruto.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    return list(csv.DictReader(io.StringIO(txt), delimiter=";"))


def num(x):
    try:
        return float(x or 0)
    except ValueError:
        return float(str(x).replace(".", "").replace(",", ".") or 0)


def secretaria(desc):
    m = re.search(r"\[\s*\d+\s*-\s*([^\]]+)\]", desc or "")
    return m.group(1).strip() if m else "Outros"


def media(v):
    return round(st.mean(v), 2) if v else None


def mes(pasta):
    funcs = sal = com = None
    for p in pasta.glob("*.csv"):
        linhas = ler_csv(p)
        if not linhas:
            continue
        cols = set(linhas[0])
        if "Regime" in cols:
            funcs = linhas
        elif "Salário Bruto" in cols:
            sal = linhas
        elif "Início Cargo Comissão" in cols:
            com = linhas
    if not funcs or not sal:
        return None
    chave = lambda r: (r["Matrícula - Funcionário"], r["Matrícula - Contrato"])
    S = {chave(s): s for s in sal}
    G = defaultdict(list)
    for r in funcs:
        G[r["Regime"]].append((r, S.get(chave(r))))
    total_folha = sum(num(s["Salário Bruto"]) for L in G.values() for r, s in L if s)

    ref = f"{pasta.name[5:7]}/{pasta.name[:4]}"

    def normal(r, s):
        return s and not r.get("Admissão", "").endswith(ref) and not r.get("Data Rescisão") and s.get("Afastamento") == "Não" and num(s.get("Férias")) == 0 and num(s.get("Rescisão")) == 0

    vinc = []
    for g, L in sorted(G.items(), key=lambda x: -len(x[1])):
        ativos = [x for x in L if not x[0].get("Data Rescisão")]
        folha = sum(num(s["Salário Bruto"]) for r, s in L if s)
        vinc.append({"regime": g, "rotulo": ROTULOS.get(g, g.title()), "n": len(ativos), "folha": round(folha, 2),
                     "pct_folha": round(100 * folha / total_folha, 1) if total_folha else 0,
                     "media": media([num(s["Salário Bruto"]) for r, s in L if normal(r, s)])})
    com_fora = [x for x in G.get("COMISSIONADO", []) if not x[0].get("Data Rescisão")]
    com_dentro = [x for x in G.get("EFETIVO EM COMISSAO", []) if not x[0].get("Data Rescisão")]
    cc = [num(s["Salário Bruto"]) for r, s in com_fora if normal(r, s) and "(CC-" in r["Cargo - Descrição"]]
    outros = Counter(r["Cargo - Descrição"] for r, s in com_fora if "(CC-" not in r["Cargo - Descrição"])
    temp = [x for x in G.get("ESPEC ADM", []) if not x[0].get("Data Rescisão")]
    mesmo = []
    por = defaultdict(lambda: defaultdict(list))
    for g in ("ESTATUTARIO", "ESPEC ADM"):
        for r, s in G.get(g, []):
            if normal(r, s):
                por[(r["Cargo - Descrição"], r.get("Horas Mensais", ""))][g].append(num(s["Salário Bruto"]))
    for cargo, d in por.items():
        a, b = d.get("ESTATUTARIO", []), d.get("ESPEC ADM", [])
        if len(a) >= 20 and len(b) >= 20:
            mesmo.append({"cargo": cargo[0], "horas": cargo[1], "concursado": media(a), "temporario": media(b), "n_conc": len(a), "n_temp": len(b)})
    tabela_cc = []
    if com:
        niveis = {}
        for k in com:
            m = re.search(r"\((CC-\d)\)", k.get("Cargo", ""))
            if m:
                niveis.setdefault(m.group(1), Counter())[num(k.get("Remuneração Padrão"))] += 1
        tabela_cc = [[n, niveis[n].most_common(1)[0][0]] for n in sorted(niveis)]
    return {
        "total": sum(v["n"] for v in vinc), "folha": round(total_folha, 2), "vinculos": vinc,
        "comissao": {"sem_concurso": len(com_fora), "concursados": len(com_dentro),
                     "media_cc": media(cc), "n_cc": sum(1 for r, s in com_fora if "(CC-" in r["Cargo - Descrição"]),
                     "outros_cargos": outros.most_common(5),
                     "por_secretaria": Counter(secretaria(r["Centro Custo - Descrição"]) for r, s in com_fora).most_common(),
                     "nomeados_desde": {a: sum(1 for r, s in com_fora if r["Admissão"][-4:] >= a) for a in ("2025",)}},
        "temporarios": {"n": len(temp), "por_secretaria": Counter(secretaria(r["Centro Custo - Descrição"]) for r, s in temp).most_common(5)},
        "mesmo_cargo": sorted(mesmo, key=lambda x: -(x["n_conc"] + x["n_temp"]))[:4],
        "tabela_cc": tabela_cc,
    }


def main():
    meses = {}
    if ENTRADA.exists():
        for pasta in sorted(ENTRADA.iterdir()):
            if pasta.is_dir() and re.fullmatch(r"\d{4}-\d{2}", pasta.name):
                r = mes(pasta)
                if r:
                    meses[pasta.name] = r
                    print(f"  Pessoal {pasta.name}: {r['total']} servidores")
    if not meses:
        print("Pessoal: nenhuma exportação em entrada/pessoal/AAAA-MM")
        return
    from coletor import manifesto
    manifesto.registrar_pessoal(ENTRADA)  # dados/fontes.json: portal, data e SHA-256 de cada CSV (nunca o conteúdo)
    SAIDA.write_text(json.dumps({"atualizado": f"{date.today():%d/%m/%Y}", "meses": meses}, ensure_ascii=False,
                                separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
