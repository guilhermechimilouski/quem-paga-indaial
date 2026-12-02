"""Checagem de sanidade ANTES de publicar. Se qualquer item falhar, sai com código 1 e nada deve ser commitado.

    python -m coletor.sanidade                    compara o que está na pasta com o último commit (HEAD)
    python -m coletor.sanidade --base <commit>    compara com outro commit (usado no workflow guarda)
    python -m coletor.sanidade --base nenhuma     só schema e dados pessoais, sem comparação
    python -m coletor.sanidade --aceitar-variacao variação grande e conferida à mão (NUNCA usado pelo .bat)

Checa:
  1. schema do docs/data.json e dos JSON da Prefeitura (docs/prefeitura/...);
  2. número de vereadores (dados/config.json -> sanidade.vereadores, padrão 13);
  3. variação, contra a base, do custo de cada vereador no mandato, da folha da Câmara no mandato e do total de
     empenhos de cada ano (limites em dados/config.json -> sanidade);
  4. dados pessoais em docs/ (CPF, CNH, telefone, placa): tem que ser zero. Só mostra contagens.
"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from prefeitura.privacidade import varrer  # noqa: E402

PADRAO = {
    'vereadores': 13,
    # Folha da Câmara: cada mês NOVO é comparado com o mesmo mês do ano anterior; sem ele, com a mediana dos
    # 6 meses anteriores. Meses sazonais (13º, férias, recesso) aceitam até fator_sazonal x a mediana.
    'folha_mes': {'vs_ano_anterior': {'subida_max': 0.50, 'queda_max': 0.35},
                  'vs_mediana_6m': {'subida_max': 0.40, 'queda_max': 0.40},
                  'meses_sazonais': [1, 7, 11, 12], 'fator_sazonal': 2.2},
    # Custo mensal de cada vereador (subsídio + gabinete): oscila com troca de assessor.
    'custo_vereador_mes': {'vs_mediana_6m': {'subida_max': 0.80, 'queda_max': 0.60},
                           'meses_sazonais': [1, 7, 11, 12], 'fator_sazonal': 2.6},
    # Valores acumulados (mandato, ano) não podem cair.
    'acumulado_queda_max': 0.02,
    # Empenhos: ano novo começa do zero (pasta nova, sem comparação); subida só checada depois do mês indicado.
    'empenhos_ano': {'subida_max': 0.25, 'queda_max': 0.02, 'ignorar_subida_ate_mes': 3},
}
NUM = (int, float)


class Falhas(list):
    def add(self, msg):
        self.append(msg)


def config():
    try:
        cfg = json.loads((RAIZ / 'dados' / 'config.json').read_text(encoding='utf-8')).get('sanidade', {})
    except (OSError, ValueError):
        cfg = {}
    out = json.loads(json.dumps(PADRAO))
    for k, v in cfg.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k].update(v)
        elif not k.startswith('_'):
            out[k] = v
    return out


def ler_base(base, caminho):
    """Conteúdo JSON de <caminho> no commit <base>, ou None se não existir lá."""
    if not base:
        return None
    r = subprocess.run(['git', 'show', f'{base}:{caminho}'], cwd=RAIZ, capture_output=True)
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout.decode('utf-8'))
    except ValueError:
        return None


def tipo(f, onde, v, tipos, obrigatorio=True):
    if v is None and not obrigatorio:
        return True
    if not isinstance(v, tipos) or isinstance(v, bool) and bool not in (tipos if isinstance(tipos, tuple) else (tipos,)):
        f.add(f'schema: {onde} deveria ser {tipos if isinstance(tipos, type) else "/".join(t.__name__ for t in tipos)}, veio {type(v).__name__}')
        return False
    return True


# ---------------- schema ----------------
def schema_data(f, d, cfg):
    if not tipo(f, 'data.json', d, dict):
        return
    for k, t in [('atualizado', str), ('camara', dict), ('vereadores', list), ('divididas', list), ('atas', list), ('pedidos', dict)]:
        tipo(f, f'data.json.{k}', d.get(k), t)
    vs = d.get('vereadores') or []
    if len(vs) != cfg['vereadores']:
        f.add(f'vereadores: {len(vs)} no data.json, esperado {cfg["vereadores"]}')
    slugs = set()
    for i, v in enumerate(vs):
        onde = f'vereadores[{i}]'
        if not tipo(f, onde, v, dict):
            continue
        for k, t in [('nome', str), ('slug', str), ('partido', str), ('custo', dict), ('presenca', dict), ('votos', dict), ('props', dict)]:
            tipo(f, f'{onde}.{k}', v.get(k), t)
        slugs.add(v.get('slug'))
        m = (v.get('custo') or {}).get('mandato') or {}
        for k in ('subsidio', 'assessores', 'patronal', 'total'):
            if tipo(f, f'{onde}.custo.mandato.{k}', m.get(k), NUM) and m[k] < 0:
                f.add(f'{onde}.custo.mandato.{k} negativo')
    if len(slugs) != len(vs):
        f.add('vereadores: slug repetido')
    c = d.get('camara') or {}
    for k in ('folhaMandato', 'folhaPessoasMes', 'votacoes', 'sessoes'):
        tipo(f, f'camara.{k}', c.get(k), NUM)


def schema_prefeitura(f):
    dd = RAIZ / 'docs' / 'prefeitura' / 'dd'
    for pasta in sorted(p for p in dd.iterdir() if p.is_dir() and p.name.isdigit()):
        ano = pasta.name
        try:
            idx = json.loads((pasta / 'index.json').read_text(encoding='utf-8'))
        except (OSError, ValueError) as e:
            f.add(f'prefeitura {ano}: index.json ilegível ({type(e).__name__})')
            continue
        for k, t in [('c', list), ('f', list), ('e', list), ('g', list), ('tot', NUM), ('n', int), ('credores', int), ('ate', str)]:
            tipo(f, f'prefeitura {ano}.index.{k}', idx.get(k), t)
        ids = set()
        for p in sorted(pasta.glob('s[0-9].json')):
            try:
                s = json.loads(p.read_text(encoding='utf-8'))
            except ValueError:
                f.add(f'prefeitura {ano}: {p.name} ilegível')
                continue
            for i, pk in s.items():
                ids.add(i)
                onde = f'prefeitura {ano}.{p.name}.{i}'
                for k, t in [('t', str), ('tot', NUM), ('n', int), ('rows', list)]:
                    tipo(f, f'{onde}.{k}', pk.get(k), t)
                for z in (pk.get('rows') or [])[:1000]:
                    if not (isinstance(z, list) and len(z) == 7 and isinstance(z[0], str) and isinstance(z[3], str)
                            and isinstance(z[4], NUM) and isinstance(z[6], str) and (z[1] is None or isinstance(z[1], str))):
                        f.add(f'{onde}: linha fora do formato [data, credor, doc, histórico, valor, empenho, despesa]')
                        break
        faltando = [x[0] for k in ('c', 'f', 'e') for x in (idx.get(k) or []) if isinstance(x, list) and x and x[0] not in ids]
        if faltando:
            f.add(f'prefeitura {ano}: {len(faltando)} item(ns) do índice sem detalhe nos shards')
        sl = pasta / 'sl.json'
        if sl.exists():
            try:
                o = json.loads(sl.read_text(encoding='utf-8'))
                for k in ('disp', 'inex', 'emerg', 'lista'):
                    if k not in o:
                        f.add(f'prefeitura {ano}: sl.json sem "{k}"')
            except ValueError:
                f.add(f'prefeitura {ano}: sl.json ilegível')
    for nome, chaves in [('pessoal.json', ('atualizado', 'linhas')), ('vinculos.json', ('atualizado', 'meses'))]:
        p = RAIZ / 'docs' / 'prefeitura' / nome
        if p.exists():
            try:
                o = json.loads(p.read_text(encoding='utf-8'))
                for k in chaves:
                    if k not in o:
                        f.add(f'prefeitura/{nome} sem "{k}"')
            except ValueError:
                f.add(f'prefeitura/{nome} ilegível')


# ---------------- variação ----------------
def variacao(f, nome, antes, agora, lim, ignorar_subida=False):
    if not isinstance(antes, NUM) or not isinstance(agora, NUM) or antes <= 0:
        return
    v = (agora - antes) / antes
    if v > lim['subida_max'] and not ignorar_subida:
        f.add(f'variação: {nome} subiu {v:.1%} (limite {lim["subida_max"]:.0%}): de {antes:,.2f} para {agora:,.2f}')
    if -v > lim['queda_max']:
        f.add(f'variação: {nome} caiu {-v:.1%} (limite {lim["queda_max"]:.0%}): de {antes:,.2f} para {agora:,.2f}')


def _mediana(xs):
    xs = sorted(x for x in xs if isinstance(x, NUM) and x > 0)
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def checar_mes(f, nome, serie, mes, cfg, serie_ant=None):
    """Confere o valor de um mês NOVO de uma série {'AAAA-MM': valor}. serie_ant: meses de outros anos/mandatos."""
    v = serie.get(mes)
    if not isinstance(v, NUM):
        return
    todos = dict(serie_ant or {}, **serie)
    ano_ant = f'{int(mes[:4]) - 1}{mes[4:]}'
    if 'vs_ano_anterior' in cfg and isinstance(todos.get(ano_ant), NUM) and todos[ano_ant] > 0:
        variacao(f, f'{nome} {mes} contra {ano_ant}', todos[ano_ant], v, cfg['vs_ano_anterior'])
        return
    anteriores = [todos[k] for k in sorted(todos) if k < mes][-6:]
    med = _mediana(anteriores)
    if med is None or len(anteriores) < 3:
        return  # começo de série: sem base para comparar
    lim = dict(cfg['vs_mediana_6m'])
    if int(mes[5:7]) in cfg.get('meses_sazonais', []):
        lim['subida_max'] = max(lim['subida_max'], cfg.get('fator_sazonal', 1) - 1)
    variacao(f, f'{nome} {mes} contra a mediana dos 6 meses anteriores', med, v, lim)


def _serie(lista, campo=lambda x: x.get('v')):
    return {x['m']: campo(x) for x in (lista or []) if isinstance(x, dict) and 'm' in x}


def checar_dados(f, velho, d, cfg):
    """Variação do data.json novo contra o publicado (velho). Função pura: usada pelos testes e pela simulação."""
    if not velho:
        return
    acum = {'subida_max': float('inf'), 'queda_max': cfg['acumulado_queda_max']}
    cv, cn = velho.get('camara') or {}, d.get('camara') or {}
    variacao(f, 'folha da Câmara no mandato (acumulado)', cv.get('folhaMandato'), cn.get('folhaMandato'), acum)
    fv, fn = _serie(cv.get('folhaMensal')), _serie(cn.get('folhaMensal'))
    for mes in sorted(set(fn) - set(fv)):
        checar_mes(f, 'folha da Câmara', fn, mes, cfg['folha_mes'], _serie(cn.get('folhaMensalAnt')))
    va = {v.get('slug'): v for v in velho.get('vereadores', [])}
    soma = lambda x: (x.get('v') or 0) + (x.get('a') or 0)  # noqa: E731
    for v in d.get('vereadores', []):
        a = va.get(v.get('slug'))
        if not a:
            continue
        variacao(f, f'custo no mandato de {v.get("slug")} (acumulado)', a['custo']['mandato'].get('total'),
                 v['custo']['mandato'].get('total'), acum)
        sv, sn = _serie(a['custo'].get('serie'), soma), _serie(v['custo'].get('serie'), soma)
        for mes in sorted(set(sn) - set(sv)):
            checar_mes(f, f'custo mensal de {v.get("slug")}', sn, mes, cfg['custo_vereador_mes'])


def checar_empenhos(f, velhos, novos, cfg, agora):
    """velhos/novos: {ano: index.json}. Ano que não existia antes (virada do ano) não é comparado."""
    lim = cfg['empenhos_ano']
    for ano, n in sorted(novos.items()):
        a = velhos.get(ano)
        if not a:
            continue
        cedo = ano == str(agora.year) and agora.month <= lim.get('ignorar_subida_ate_mes', 0)
        variacao(f, f'total de empenhos {ano}', a.get('tot'), n.get('tot'), lim, ignorar_subida=cedo)


def checar_variacao(f, d, base, cfg):
    checar_dados(f, ler_base(base, 'docs/data.json'), d, cfg)
    velhos, novos = {}, {}
    for pasta in sorted((RAIZ / 'docs' / 'prefeitura' / 'dd').glob('[0-9][0-9][0-9][0-9]')):
        try:
            novos[pasta.name] = json.loads((pasta / 'index.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        a = ler_base(base, f'docs/prefeitura/dd/{pasta.name}/index.json')
        if a:
            velhos[pasta.name] = a
    checar_empenhos(f, velhos, novos, cfg, datetime.now())


def nomes_pf_no_site():
    """Quantas vezes um nome de credor pessoa física (dos CSVs locais, nunca commitados) aparece nos históricos
    publicados. None quando não há CSV local (ex.: no GitHub Actions)."""
    from prefeitura.empenhos import nomes_pf_locais
    rx = nomes_pf_locais()
    if rx is None:
        return None
    n = 0
    for p in sorted((RAIZ / 'docs' / 'prefeitura' / 'dd').glob('*/s[0-9].json')):
        for pk in json.loads(p.read_text(encoding='utf-8')).values():
            for z in pk.get('rows', []):
                if len(z) > 3 and isinstance(z[3], str):
                    n += len(rx.findall(z[3]))
    return n


CAMPOS_MANIFESTO = {'tipo', 'referencia', 'arquivo', 'portal', 'url', 'arquivo_salvo_em', 'importado_em',
                    'tamanho_bytes', 'sha256'}


def checar_manifesto(f):
    """dados/fontes.json é publicado: só os campos previstos e só nomes de arquivo que passam no filtro."""
    from .manifesto import ARQUIVO, nome_seguro
    p = RAIZ / 'dados' / ARQUIVO
    if not p.exists():
        return
    try:
        regs = json.loads(p.read_text(encoding='utf-8'))
    except ValueError:
        f.add(f'dados/{ARQUIVO} ilegível')
        return
    for i, r in enumerate(regs if isinstance(regs, list) else []):
        extra = set(r) - CAMPOS_MANIFESTO
        if extra:
            f.add(f'dados/{ARQUIVO}[{i}]: campo não previsto ({len(extra)})')  # só a contagem
        if r.get('arquivo') is not None and nome_seguro(r['arquivo']) != r['arquivo']:
            f.add(f'dados/{ARQUIVO}[{i}]: nome de arquivo fora do filtro')
        if not re.fullmatch(r'[0-9a-f]{64}', str(r.get('sha256', ''))):
            f.add(f'dados/{ARQUIVO}[{i}]: sha256 inválido')
    if not isinstance(regs, list):
        f.add(f'dados/{ARQUIVO} deveria ser uma lista')


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    base = 'HEAD'
    if '--base' in argv:
        base = argv[argv.index('--base') + 1]
        base = None if base in ('nenhuma', '', '0000000000000000000000000000000000000000') else base
    cfg = config()
    f = Falhas()
    try:
        d = json.loads((RAIZ / 'docs' / 'data.json').read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        print(f'SANIDADE: FALHOU. docs/data.json ilegível ({type(e).__name__})')
        return 1
    schema_data(f, d, cfg)
    schema_prefeitura(f)
    checar_manifesto(f)
    av = Falhas()
    if base:
        checar_variacao(av, d, base, cfg)
    if av and '--aceitar-variacao' in argv:
        print(f'SANIDADE: {len(av)} variação(ões) acima do limite ACEITA(S) manualmente (--aceitar-variacao):')
        for x in av:
            print('  -', x)
    else:
        f.extend(av)
    pessoais = varrer(RAIZ / 'docs')
    for arq, c in pessoais.items():
        f.add(f'dados pessoais em {arq}: {c}')  # só contagens
    nomes = nomes_pf_no_site()
    if nomes is None:
        print('SANIDADE: sem CSV local de empenhos; checagem de nomes de credor pessoa física pulada (normal no GitHub).')
    elif nomes:
        f.add(f'nomes de credor pessoa física nos históricos publicados: {nomes} ocorrência(s)')
    if f:
        print(f'SANIDADE: FALHOU ({len(f)} problema(s)). Nada deve ser publicado.')
        for x in f[:50]:
            print('  -', x)
        return 1
    print(f'SANIDADE: ok (schema, {len(d.get("vereadores", []))} vereadores, '
          f'{"variação contra " + base[:12] if base else "sem comparação"}, zero dado pessoal em docs/)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
