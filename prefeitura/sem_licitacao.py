"""Contratações sem licitação da Prefeitura (dispensa, inexigibilidade e emergencial), a partir do PNCP.

Lê prefeitura/brutos/pncp_contratacoes.json (gerado por prefeitura.coletar) e grava docs/prefeitura/dd/<ano>/sl.json.
A página da Prefeitura usa o sl.json quando existe (senão, o bloco "sl" antigo do index.json).
Valor: homologado ou, quando ainda não houver, o estimado. Emergencial = Lei 14.133, art. 75, VIII.
Só regrava um ano quando todos os meses dele já estão no bruto: a coleta do PNCP pode parar no meio pelo limite de
tempo, e um ano incompleto publicaria totais menores que os reais.

Uso: python -m prefeitura.sem_licitacao
"""
import json
import re
from datetime import date, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BRUTO = RAIZ / "prefeitura" / "brutos" / "pncp_contratacoes.json"
DD = RAIZ / "docs" / "prefeitura" / "dd"
DISPENSA = 8
LISTA = 60
TEXTO = 300


def gerar(compras, ano):
    disp, inex, emerg, lista = [0, 0.0], [0, 0.0], [0, 0.0], []
    for chave, xs in compras.items():
        if chave[:4] != ano:
            continue
        for r in xs:
            v = r.get("valorTotalHomologado") or r.get("valorTotalEstimado") or 0
            amp = re.sub(r"^Lei 14\.133/2021,\s*", "", (r.get("amparoLegal") or {}).get("nome", ""))
            e = amp.startswith("Art. 75, VIII")
            alvo = disp if r.get("modalidadeId") == DISPENSA else inex
            alvo[0] += 1
            alvo[1] += v
            if e:
                emerg[0] += 1
                emerg[1] += v
            o = r["orgaoEntidade"]
            lista.append({"mes": f"{chave[5:]}/{chave[:4]}", "mod": r.get("modalidadeNome"), "emerg": e, "amp": amp,
                          "org": o["razaoSocial"].title(), "obj": (r.get("objetoCompra") or "")[:TEXTO], "v": v,
                          "link": f"https://pncp.gov.br/app/editais/{o['cnpj']}/{r['anoCompra']}/{r['sequencialCompra']}"})
    lista.sort(key=lambda z: -z["v"])
    return {"disp": [disp[0], round(disp[1])], "inex": [inex[0], round(inex[1])],
            "emerg": [emerg[0], round(emerg[1])], "lista": lista[:LISTA]}


def meses_faltando(compras, ano, hoje=None):
    """Meses (AAAA-MM) do ano que ainda não estão no bruto. Para o ano corrente, conta até o mês atual."""
    hoje = hoje or date.today()
    ano_i = int(ano)
    ultimo = 12 if ano_i < hoje.year else hoje.month
    return [f"{ano}-{m:02d}" for m in range(1, ultimo + 1) if f"{ano}-{m:02d}" not in compras]


def main():
    if not BRUTO.exists():
        print("Sem licitação: pncp_contratacoes.json não encontrado. Rode antes python -m prefeitura.coletar")
        return 1
    compras = json.loads(BRUTO.read_text(encoding="utf-8"))
    for pasta in sorted(p for p in DD.iterdir() if p.is_dir() and p.name.isdigit()):
        faltam = meses_faltando(compras, pasta.name)
        if faltam:
            print(f"Sem licitação {pasta.name}: coleta do PNCP incompleta ({len(faltam)} meses faltando), mantido o que havia")
            continue
        sl = gerar(compras, pasta.name)
        if not sl["disp"][0] and not sl["inex"][0]:
            print(f"Sem licitação {pasta.name}: nenhuma contratação no PNCP, mantido o que havia")
            continue
        # "dados até": último mês do ano que está no bruto. coletado_em só muda quando o conteúdo muda.
        sl["ate"] = max(k for k in compras if k[:4] == pasta.name)
        arq = pasta / "sl.json"
        if arq.exists():
            try:
                velho = json.loads(arq.read_text(encoding="utf-8"))
            except ValueError:
                velho = {}
            if {k: v for k, v in velho.items() if k != "coletado_em"} == sl:
                continue
        sl["coletado_em"] = datetime.now().astimezone().isoformat(timespec="seconds")
        txt = json.dumps(sl, ensure_ascii=False, separators=(",", ":"))
        arq.write_text(txt, encoding="utf-8")
        print(f"Sem licitação {pasta.name}: {sl['disp'][0]} dispensas (R$ {sl['disp'][1] / 1e6:.1f} mi), "
              f"{sl['inex'][0]} inexigibilidades (R$ {sl['inex'][1] / 1e6:.1f} mi), "
              f"{sl['emerg'][0]} emergenciais (R$ {sl['emerg'][1] / 1e6:.1f} mi)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
