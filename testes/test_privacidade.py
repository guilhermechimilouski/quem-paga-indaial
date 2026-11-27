"""Testes da redação de dados pessoais. Todos os valores são SINTÉTICOS (inventados, não pertencem a ninguém).
Rode junto com os demais: python -m testes.test_coletor"""
from prefeitura.privacidade import LISTA_REMOVIDA, REMOVIDO, contar, redigir

CNPJ = '12.345.678/0001-90'  # fictício

# Os valores sintéticos são montados em pedaços (J) para que nenhum literal com formato de CPF/telefone/placa
# exista no código-fonte: assim a limpeza do histórico (git filter-repo --replace-text) e a varredura
# de dados pessoais não alteram nem acusam este arquivo.
J = ''.join


def _sem(t, *trechos):
    r = redigir(t)
    for x in trechos:
        assert x not in r, (x, r)
    return r


def teste_priv_cpf():
    for t in ('PAGAMENTO REF. CPF ' + J(('000.111', '.222-33')) + ' CONFORME NF', 'CPF nº ' + J(('000.111', '.222-33')), 'CPF: ' + J(('00011', '122233')),
              'CPF N. ' + J(('000111', '222-33')), 'BENEFICIARIO ' + J(('000.111', '.222-33')), 'NIS ' + J(('00011', '122233')) + ' PAGO'):
        r = _sem(t, J(('000.111', '.222-33')), J(('00011', '122233')), J(('000111', '222-33')))
        assert REMOVIDO in r, r
    assert contar(redigir('X ' + J(('000.111', '.222-33'))))['cpf'] == 0


def teste_priv_cnpj_continua():
    r = redigir(f'SERVIÇO PRESTADO POR EMPRESA CNPJ {CNPJ} NF 1234')
    assert CNPJ in r, r
    r = redigir('CNPJ 12345678000190 MATERIAL')
    assert '12345678000190' in r, r


def teste_priv_cnh_rg():
    _sem('MOTORISTA CNH ' + J(('01234', '567890')) + ' CATEGORIA D', J(('01234', '567890')))
    _sem('CNH Nº ' + J(('0123', '45678')), J(('0123', '45678')))
    _sem('CARTEIRA DE HABILITAÇÃO REGISTRO ' + J(('01234', '567890')), J(('01234', '567890')))
    _sem('RG ' + J(('1.23', '4.567')) + ' SSP/SC', J(('1.23', '4.567')))
    _sem('Ident. ' + J(('765', '4321')), J(('765', '4321')))
    _sem('IDENTIDADE Nº ' + J(('9.87', '6.543')) + '-2', J(('9.87', '6.543')))


def teste_priv_telefone():
    for t, x in [('FONE ' + J(('3333', '-0000')), J(('3333', '-0000'))), ('CONTATO: (47) ' + J(('99999', '-0000')), J(('99999', '-0000'))),
                 ('CEL 47 ' + J(('99999', ' 0000')), J(('99999', ' 0000'))), ('TELEFONE 47' + J(('3333', '0000')), J(('3333', '0000'))),
                 ('LIGAR 47 ' + J(('3333', '-0000')), J(('3333', '-0000'))), ('(47)' + J(('3333', '-0000')), J(('3333', '-0000'))),
                 ('WHATSAPP ' + J(('9999', '90000')), J(('9999', '90000'))), ('ATENDIMENTO ' + J(('99999', '-0000')), J(('99999', '-0000'))),
                 ('RESP. ' + J(('3333', '-0000')) + ' SETOR', J(('3333', '-0000'))), ('TEL. 47 9 ' + J(('9999', '-0000')), J(('9999', '-0000')))]:
        _sem(t, x)
    # Não confundir temporada/ano com telefone
    assert '2025-2026' in redigir('TEMPORADA 2025-2026'), redigir('TEMPORADA 2025-2026')
    # CEP fica
    assert '89130-000' in redigir('RUA X, CEP 89130-000')


def teste_priv_placa():
    _sem('MANUTENÇÃO DO VEÍCULO PLACA ' + J(('AAA-', '0000')), J(('AAA-', '0000')))
    _sem('CONSERTO VEICULO ' + J(('ZZZ', '0000')) + ' E ' + J(('BBB', '1C23')), J(('ZZZ', '0000')), J(('BBB', '1C23')))
    _sem('PLACAS: ' + J(('CCC ', '1D23')), J(('CCC ', '1D23')))
    assert contar(redigir('VEÍCULO ' + J(('AAA-', '0000')) + ' E ' + J(('BBB', '1C23'))))['placa'] == 0
    _sem('FROTA: ' + J(('ZZZ ', '0A00')) + ' 2015 / ' + J(('YYY ', '0000')) + ' 2018', J(('ZZZ ', '0A00')), J(('YYY ', '0000')))
    for ok in ('CONFORME NBR-1234', 'LEI 1234/2020', 'ANO 2025', 'VEÍCULO GOL 2015', 'CI Nº 123/2025'):
        assert ok in redigir(ok), (ok, redigir(ok))
    assert contar(J(('ZZZ ', '0A00')))['placa'] == 1 and contar('LEI 1234')['placa'] == 0


def teste_priv_bo_email():
    _sem('CONFORME BO Nº ' + J(('00123', '/2025')) + '-SC', J(('00123', '/2025')))
    _sem('BOLETIM DE OCORRÊNCIA ' + J(('2025.', '000123')), J(('2025.', '000123')))
    _sem('ENVIAR PARA ' + J(('fulano.fictic', 'io@exemplo.com')), J(('fulano.fictic', 'io@exemplo.com')))
    assert 'compras@indaial.sc.gov.br' in redigir('ENVIAR PARA compras@indaial.sc.gov.br')


def teste_priv_listas():
    t = 'INSCRIÇÃO EM CAMPEONATO ESTADUAL. ATLETAS: FULANO FICTICIO, BELTRANO FICTICIO'
    r = redigir(t)
    assert r.startswith('INSCRIÇÃO EM CAMPEONATO ESTADUAL') and r.endswith(LISTA_REMOVIDA) and 'FULANO' not in r, r
    for m in ('ALUNOS:', 'INSCRITOS:', 'PARTICIPANTES:', 'MEMBRO DO CONSELHO', 'PROPRIETÁRIO', 'VEÍCULO EM NOME DE', 'SERVIDORA:'):
        r = redigir(f'DIÁRIAS DE VIAGEM {m} FULANO FICTICIO')
        assert 'FULANO' not in r and LISTA_REMOVIDA in r, (m, r)


def teste_priv_truncado_e_vazio():
    assert redigir('') == '' and redigir(None) is None
    r = redigir('SERVIÇO X REF 000.111.2', truncado=True)
    assert '000.111.2' not in r, r
    assert redigir('AQUISIÇÃO DE MATERIAL DE EXPEDIENTE') == 'AQUISIÇÃO DE MATERIAL DE EXPEDIENTE'


def teste_priv_empenhos_pf():
    from prefeitura import empenhos
    x = {'data': '01/02/2026', 'credor': 'FULANO FICTICIO', 'doc': J(('000.111', '.222-33')), 'historico': 'AUXILIO FONE ' + J(('3333', '-0000')),
         'liq': 10.0, 'empenho': '1', 'despesa': 'Outros'}
    z = empenhos.row(x)
    assert z[1] is None and z[2] is None and z[3] == '', z
    x.update(doc=CNPJ, credor='EMPRESA FICTICIA LTDA', historico='CONSERTO PLACA ' + J(('AAA-', '0000')) + ' FONE ' + J(('3333', '-0000')))
    z = empenhos.row(x)
    assert J(('AAA-', '0000')) not in z[3] and J(('3333', '-0000')) not in z[3] and z[2] == CNPJ, z
