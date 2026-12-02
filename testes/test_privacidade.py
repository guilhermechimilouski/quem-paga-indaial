"""Testes da redação de dados pessoais. Todos os valores são SINTÉTICOS (inventados, não pertencem a ninguém).
Rode junto com os demais: python -m testes.test_coletor"""
import json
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
                 ('RESP. ' + J(('3333', '-0000')) + ' SETOR', J(('3333', '-0000'))), ('TEL. 47 9 ' + J(('9999', '-0000')), J(('9999', '-0000'))),
                 ('OU e-' + J(('47 9', '9999 0000')), J(('9999', ' 0000')))]:
        _sem(t, x)
    # Não confundir temporada/ano com telefone
    assert '2025-2026' in redigir('TEMPORADA 2025-2026'), redigir('TEMPORADA 2025-2026')
    # CEP fica
    assert '89130-000' in redigir('RUA X, CEP 89130-000')


def teste_priv_rastreabilidade_intacta():
    # Número de NF, processo, empenho, protocolo, licitação e lei é rastreabilidade: nunca é removido.
    for ok in ('NF 12345678', 'PROCESSO 12345678', 'NF ' + J(('1234', '-5678')), 'NOTA FISCAL Nº 12345678',
               'EMPENHO 12345678', 'PROTOCOLO: 12345678', 'LICITAÇÃO 12345678', 'PREGÃO ELETRÔNICO ' + J(('1234', ' 5678')),
               'LEI 12345678', 'PROCESSO ' + J(('47', '12345678')), 'NF-E ' + J(('00011', '122233')), 'CONTRATO ' + J(('91234', '5678'))):
        assert redigir(ok) == ok, (ok, redigir(ok))
        assert contar(ok)['telefone'] == 0, ok
    # mas com contexto de veículo/documento o número de 8 dígitos com espaço sai
    _sem('VEICULO ' + J(('1234', ' 5678')) + ' REVISAO', J(('1234', ' 5678')))
    _sem('RENAVAM ' + J(('00011', '122233')), J(('00011', '122233')))
    # e "#### ####" solto, sem contexto, fica (pode ser qualquer número)
    assert J(('1234', ' 5678')) in redigir('ITEM ' + J(('1234', ' 5678')))


def teste_priv_cnh_grudada():
    _sem('CNH' + J(('01234', '567890')), J(('01234', '567890')))
    assert contar('CNH' + J(('01234', '567890')))['cnh'] == 1


def teste_priv_placa():
    _sem('MANUTENÇÃO DO VEÍCULO PLACA ' + J(('AAA-', '0000')), J(('AAA-', '0000')))
    _sem('CONSERTO VEICULO ' + J(('ZZZ', '0000')) + ' E ' + J(('BBB', '1C23')), J(('ZZZ', '0000')), J(('BBB', '1C23')))
    _sem('PLACAS: ' + J(('CCC ', '1D23')), J(('CCC ', '1D23')))
    assert contar(redigir('VEÍCULO ' + J(('AAA-', '0000')) + ' E ' + J(('BBB', '1C23'))))['placa'] == 0
    _sem('FROTA: ' + J(('ZZZ ', '0A00')) + ' 2015 / ' + J(('YYY ', '0000')) + ' 2018', J(('ZZZ ', '0A00')), J(('YYY ', '0000')))
    for ok in ('CONFORME NBR-1234', 'LEI 1234/2020', 'ANO 2025', 'VEÍCULO GOL 2015', 'CI Nº 123/2025', 'OF 12- ' + J(('GAB-', '2024')) + ' ENCAMINHA'):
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
    # texto cortado no fim: CNPJ pela metade, código colado e número de NF ficam
    for ok in ('EMPRESA X, CNPJ Nº 12.345.', 'ITEM ARP25CIN00012', 'DANFE Nº 12345', 'REF 2025/12'):
        assert redigir(ok, truncado=True) == ok, (ok, redigir(ok, truncado=True))
    assert '9999' not in redigir('CONTATO 47 9999', truncado=True)


def teste_priv_empenhos_pf():
    from prefeitura import empenhos
    x = {'data': '01/02/2026', 'credor': 'FULANO FICTICIO', 'doc': J(('000.111', '.222-33')), 'historico': 'AUXILIO FONE ' + J(('3333', '-0000')),
         'liq': 10.0, 'empenho': '1', 'despesa': 'Outros'}
    z = empenhos.row(x)
    assert z[1] is None and z[2] is None and z[3] == '', z
    x.update(doc=CNPJ, credor='EMPRESA FICTICIA LTDA', historico='CONSERTO PLACA ' + J(('AAA-', '0000')) + ' FONE ' + J(('3333', '-0000')))
    z = empenhos.row(x)
    assert J(('AAA-', '0000')) not in z[3] and J(('3333', '-0000')) not in z[3] and z[2] == CNPJ, z


def teste_priv_trava_antes_de_gravar():
    from prefeitura import empenhos
    det = {'c0': {'t': 'X', 'rows': [['01/01', 'EMPRESA', CNPJ, 'CONSERTO ' + J(('ZZZ', '0A00')), 1.0, '1', 'X']]}}
    try:
        empenhos.checar_privacidade(det)
        raise AssertionError('deveria travar')
    except empenhos.DadoPessoalError as e:
        assert 'ZZZ' not in str(e)  # a mensagem só tem contagens
    det['c0']['rows'][0][3] = 'CONSERTO [removido]'
    empenhos.checar_privacidade(det)


def _csv_sintetico(caminho, ano):
    cab = '"Entidade";"Credor - Nome/Razão";"Doc";"Empenho";"Data";"Despesa";"Histórico";"a";"b";"c";"d";"e";"Liquidado";"f"'
    lin = [f'"PM";"EMPRESA FICTICIA LTDA";"{CNPJ}";"1/{ano}";"10/02/{ano}";"Material de expediente";"COMPRA PLACA ' + J(('ZZZ', '0A00')) + '";"0";"0";"0";"0";"0";"100.5";"0"',
           f'"PM";"FULANO FICTICIO";"***.111.222-**";"2/{ano}";"11/02/{ano}";"Diárias";"VIAGEM";"0";"0";"0";"0";"0";"50";"0"']
    caminho.write_bytes(('\n'.join([cab] + lin) + '\n').encode('latin1'))


def teste_empenhos_le_so_pasta_novo():
    import sys, tempfile, shutil
    from datetime import datetime
    from pathlib import Path
    from prefeitura import empenhos as e
    from coletor import comum
    tmp = Path(tempfile.mkdtemp())
    antigos = (e.ENTRADA, e.NOVO, e.PROCESSADOS, e.DD, sys.argv)
    dados_antigo = comum.DADOS
    try:
        comum.DADOS = tmp / 'dados'  # o manifesto (dados/fontes.json) não pode receber registro de teste
        e.ENTRADA = tmp / 'entrada'; e.NOVO = e.ENTRADA / 'novo'; e.PROCESSADOS = e.ENTRADA / 'processados'; e.DD = tmp / 'dd'
        sys.argv = ['empenhos']
        assert e.main() == 0  # pasta vazia: nada a fazer
        ano = str(datetime.now().year)
        e.NOVO.mkdir(parents=True, exist_ok=True)
        _csv_sintetico(e.NOVO / 'Relatorio.csv', ano)
        (e.NOVO / 'outra_coisa.csv').write_text('x;y', encoding='latin1')
        assert e.main() == 0
        assert not (e.NOVO / 'Relatorio.csv').exists()
        assert len(list(e.PROCESSADOS.glob('*_Relatorio.csv'))) == 1
        assert (e.ENTRADA / f'{ano}.csv').exists()
        txt = ''.join(f.read_text(encoding='utf-8') for f in (e.DD / ano).glob('s*.json'))
        assert 'ZZZ' not in txt and 'FULANO' not in txt and '[removido]' in txt
        # ano antigo: PARADO e o arquivo fica em novo/
        _csv_sintetico(e.NOVO / 'Relatorio2.csv', '2019')
        assert e.main() == 2 and (e.NOVO / 'Relatorio2.csv').exists()
        # manifesto: o CSV importado ficou registrado, com SHA-256, e o de 2019 (PARADO) não
        regs = json.loads((tmp / 'dados' / 'fontes.json').read_text(encoding='utf-8'))
        assert [(r['tipo'], r['referencia'], r['arquivo']) for r in regs] == [('empenhos', ano, 'Relatorio.csv')], regs
        assert len(regs[0]['sha256']) == 64 and regs[0]['url'].endswith('/item/empenho-emitido')
    finally:
        comum.DADOS = dados_antigo
        e.ENTRADA, e.NOVO, e.PROCESSADOS, e.DD, sys.argv = antigos
        shutil.rmtree(tmp, ignore_errors=True)


def teste_manual_camara_le_so_pasta_novo():
    import sqlite3, tempfile, shutil
    from pathlib import Path
    from coletor import comum, manual_camara as mc
    tmp = Path(tempfile.mkdtemp()); antigo, dados_antigo = comum.MANUAL, comum.DADOS
    try:
        comum.DADOS = tmp / 'dados'  # o manifesto não pode receber registro de teste
        comum.MANUAL = tmp / 'entrada' / 'camara' / 'novo'; comum.MANUAL.mkdir(parents=True)
        con = sqlite3.connect(':memory:')
        con.execute('CREATE TABLE atas (ano INTEGER, numero INTEGER, data TEXT, link TEXT, texto TEXT, PRIMARY KEY (ano, numero))')
        (comum.MANUAL / 'ata.html').write_text('<html><title>Ata da 7ª Sessão Ordinária de 2026</title><body>Ata da 7ª Sessão '
                                                'Ordinária de 2026, realizada em 3 de março de 2026. Texto.</body></html>', encoding='utf-8')
        (comum.MANUAL / 'outra.html').write_text('<html><title>Receita de bolo</title></html>', encoding='utf-8')
        (comum.MANUAL / 'nada.pdf').write_bytes(b'nao e pdf')
        assert mc.importar_atas(con) == 1 and mc.importar_votacoes(con) == 0
        assert not list(comum.MANUAL.iterdir())  # caixa de entrada esvaziada
        proc = sorted(p.name for p in (comum.MANUAL.parent / 'processados').iterdir())
        assert proc == ['ata_2026_007.html', 'ignorado_nada.pdf', 'ignorado_outra.html'], proc
        assert con.execute('SELECT ano, numero FROM atas').fetchall() == [(2026, 7)]
        regs = json.loads((tmp / 'dados' / 'fontes.json').read_text(encoding='utf-8'))
        assert [(r['tipo'], r['referencia'], r['arquivo']) for r in regs] == [('ata', '2026-7', 'ata.html')], regs
    finally:
        comum.MANUAL, comum.DADOS = antigo, dados_antigo
        shutil.rmtree(tmp, ignore_errors=True)


def teste_priv_nomes_de_credor_pf():
    from prefeitura.privacidade import NOME_REMOVIDO, compilar_nomes
    rx = compilar_nomes(['FULANO FICTÍCIO DA SILVA', 'BELTRANA EXEMPLO', 'ZE', 'MEI FICTICIO SOUZA'],
                        excluir=['MEI FICTICIO SOUZA'])
    r = redigir('SERVIÇO TÉCNICO, RESPONSÁVEL ENG. Fulano Ficticio  da Silva, ART 123', nomes=rx)
    assert 'Fulano' not in r and NOME_REMOVIDO in r and 'ART 123' in r, r
    assert 'BELTRANA EXEMPLO' not in redigir('MOTORISTA BELTRANA EXEMPLO', nomes=rx)
    assert 'BELTRANA EXEMPLOS' in redigir('CASA BELTRANA EXEMPLOS', nomes=rx)       # palavra maior: não é o nome
    assert 'MEI FICTICIO SOUZA' in redigir('CONTRATO COM MEI FICTICIO SOUZA', nomes=rx)  # razão social pública
    assert compilar_nomes(['ZE', 'ANA']) is None                                     # nome curto demais: não entra
