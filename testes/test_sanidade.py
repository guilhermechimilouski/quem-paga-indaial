"""Testes da checagem de sanidade (coletor/sanidade.py) com dados sintéticos."""
from coletor import sanidade as S

J = ''.join


def _vereador(i, total=1000.0):
    return {'nome': f'Vereador {i}', 'slug': f'v{i}', 'partido': 'X', 'presenca': {}, 'votos': {}, 'props': {},
            'custo': {'mandato': {'subsidio': 1.0, 'assessores': 1.0, 'patronal': 1.0, 'total': total}}}


def _data(n=13, total=1000.0, folha=5000.0):
    return {'atualizado': '01/01/2026', 'camara': {'folhaMandato': folha, 'folhaPessoasMes': 40, 'votacoes': 1, 'sessoes': 1},
            'vereadores': [_vereador(i, total) for i in range(n)], 'divididas': [], 'atas': [], 'pedidos': {}}


def teste_sanidade_schema_e_contagem():
    cfg = S.config()
    f = S.Falhas(); S.schema_data(f, _data(), cfg); assert not f, f
    f = S.Falhas(); S.schema_data(f, _data(n=12), cfg); assert any('12 no data.json' in x for x in f), f
    d = _data(); d['vereadores'][0]['custo']['mandato']['total'] = 'mil'
    f = S.Falhas(); S.schema_data(f, d, cfg); assert any('custo.mandato.total' in x for x in f), f


def teste_sanidade_variacao():
    lim = {'subida_max': 0.15, 'queda_max': 0.02}
    f = S.Falhas(); S.variacao(f, 'x', 1000, 1100, lim); assert not f          # +10%: normal
    f = S.Falhas(); S.variacao(f, 'x', 1000, 1300, lim); assert len(f) == 1    # +30%: trava
    f = S.Falhas(); S.variacao(f, 'x', 1000, 900, lim); assert len(f) == 1     # caiu 10%: trava
    f = S.Falhas(); S.variacao(f, 'x', 1000, 1300, lim, ignorar_subida=True); assert not f


def teste_sanidade_dado_pessoal_trava():
    from prefeitura.privacidade import contar
    assert contar('PAGO A ' + J(('000.111', '.222-33')))['cpf'] == 1  # a mesma função que a sanidade usa em docs/


def _serie_folha(meses):
    return [{'m': m, 'v': v} for m, v in meses]


def _d_folha(meses, ant=()):
    d = _data(folha=sum(v for _, v in meses))
    d['camara']['folhaMensal'] = _serie_folha(meses)
    d['camara']['folhaMensalAnt'] = _serie_folha(ant)
    return d


BASE_2025 = [(f'2025-{m:02d}', 400.0) for m in range(1, 12)]  # jan a nov/2025, folha estável


def teste_sanidade_dezembro_13o():
    cfg = S.config()
    velho = _d_folha(BASE_2025)
    f = S.Falhas(); S.checar_dados(f, velho, _d_folha(BASE_2025 + [('2025-12', 680.0)]), cfg); assert not f, f   # 13º: 1,7x
    f = S.Falhas(); S.checar_dados(f, velho, _d_folha(BASE_2025 + [('2025-12', 1300.0)]), cfg); assert f       # 3,25x: erro
    f = S.Falhas(); S.checar_dados(f, velho, _d_folha(BASE_2025 + [('2025-12', 20.0)]), cfg); assert f         # quase zero: erro


def teste_sanidade_janeiro_ferias_e_ano_anterior():
    cfg = S.config()
    ate_dez = BASE_2025 + [('2025-12', 680.0)]
    f = S.Falhas(); S.checar_dados(f, _d_folha(ate_dez), _d_folha(ate_dez + [('2026-01', 560.0)]), cfg); assert not f, f
    # com o mesmo mês do ano anterior disponível, ele é a referência
    ant = [('2025-01', 400.0)]
    s25 = [(f'2025-{m:02d}', 400.0) for m in range(2, 13)]
    f = S.Falhas(); S.checar_dados(f, _d_folha(s25, ant), _d_folha(s25 + [('2026-01', 470.0)], ant), cfg); assert not f, f
    f = S.Falhas(); S.checar_dados(f, _d_folha(s25, ant), _d_folha(s25 + [('2026-01', 900.0)], ant), cfg); assert f
    # começo de série (menos de 3 meses anteriores): sem base, não compara
    f = S.Falhas(); S.checar_dados(f, _d_folha(BASE_2025[:2]), _d_folha(BASE_2025[:2] + [('2025-03', 400.0)]), cfg); assert not f
    s = BASE_2025[:6]
    f = S.Falhas(); S.checar_dados(f, _d_folha(s), _d_folha(s + [('2025-07', 700.0)]), cfg); assert not f, f   # julho: recesso
    s = BASE_2025[:8]
    f = S.Falhas(); S.checar_dados(f, _d_folha(s), _d_folha(s + [('2025-09', 700.0)]), cfg); assert f          # setembro 1,75x


def teste_sanidade_empenhos_virada_do_ano():
    from datetime import datetime
    cfg = S.config()
    velhos = {'2025': {'tot': 1000.0}}
    novos = {'2025': {'tot': 1000.0}, '2026': {'tot': 3.0}}          # 2026 começa do zero: não compara
    f = S.Falhas(); S.checar_empenhos(f, velhos, novos, cfg, datetime(2026, 1, 5)); assert not f, f
    f = S.Falhas(); S.checar_empenhos(f, {'2026': {'tot': 3.0}}, {'2026': {'tot': 90.0}}, cfg, datetime(2026, 1, 20)); assert not f
    f = S.Falhas(); S.checar_empenhos(f, velhos, {'2025': {'tot': 500.0}}, cfg, datetime(2026, 1, 5)); assert f  # ano fechado caiu
    f = S.Falhas(); S.checar_empenhos(f, {'2026': {'tot': 100.0}}, {'2026': {'tot': 200.0}}, cfg, datetime(2026, 6, 1)); assert f
