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
