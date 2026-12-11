import re
from .comum import up

TEMAS = [
    ("Iluminação pública", r"ILUMINA|LAMPAD|LUMINAR|REFLETOR|POSTE"),
    ("Poda e árvores", r"PODA|ARVORE|GALHO|SUPRESSAO VEGETAL"),
    ("Drenagem e bueiros", r"BUEIR|BOCAS? DE LOBO|DESOBSTRU|DRENAG|TUBULA|GALERIA|ALAGA|VALA\b|CANALIZ|ESCOAMENTO"),
    ("Roçada e limpeza", r"ROCAD|ROCAG|LIMPEZA|CAPINA|LIXO|ENTULHO|VARRI"),
    ("Calçadas e acessibilidade", r"CALCAD|PASSEIO|ACESSIBIL|RAMPA|PASSARELA|CICLOV|CICLOFAIXA"),
    ("Trânsito e sinalização", r"SINALIZ|FAIXA|LOMBAD|REDUTOR|SEMAFOR|PLACA|TRANSITO|ESTACIONAMENTO|VELOCIDADE|PINTURA|RADAR|ROTATORIA|MAO UNICA"),
    ("Água e esgoto", r"\bAGUA|ESGOT|SAMAE|HIDRANTE|SANEAMENTO"),
    ("Transporte coletivo", r"ONIBUS|TRANSPORTE COLETIVO|TRANSPORTE ESCOLAR|ABRIGO|PARADA"),
    ("Buracos, asfalto e manutenção de ruas", r"BURAC|ASFALT|PAVIMENT|LAJOT|PATROL|CASCALH|MACADAM|ENSAIBR|TAPA|RECAPE|MANUTENCAO|BRITA"),
    ("Saúde", r"SAUDE|POSTO DE|\bUBS|\bESF\b|MEDIC|HOSPITAL|VACIN|CONSULTA|EXAME|FARMAC|DENGUE|AMBULANC"),
    ("Educação", r"ESCOLA|CRECHE|\bCEI\b|EDUCAC|ALUNO|PROFESSOR|ENSINO|MERENDA"),
    ("Praças, esporte e lazer", r"PRACA|PARQUE|ACADEMIA|QUADRA|GINASIO|CAMPO|PLAYGROUND|PARQUINHO|ESPORT|LAZER"),
    ("Segurança", r"SEGURANCA|POLICIA|GUARDA|VIGILANC|CAMERA|VIDEOMONIT|DEFESA CIVIL"),
    ("Animais", r"ANIMA|CAES|CACHORR|\bGATO|CASTRAC|ZOONOSE"),
    ("Contratos e gastos", r"CONTRATO|LICITA|EMPENH|GASTO|DESPESA|PAGAMENT|CONVENIO|ADITIVO"),
    ("Servidores e gestão", r"SERVIDOR|CONCURSO|CARGO|FUNCIONARI|COMISSIONAD|ESTAGIAR"),
    ("Obras e reformas", r"OBRA|REFORMA|CONSTRUC|AMPLIAC|PONTE|PONTILH|MURO|CONTENC"),
]
_TEMAS = [(t, re.compile(p)) for t, p in TEMAS]

ABREV = {"MAL": "MARECHAL", "DR": "DOUTOR", "PROF": "PROFESSOR", "STA": "SANTA", "STO": "SANTO",
         "GAL": "GENERAL", "CEL": "CORONEL", "PE": "PADRE", "VER": "VEREADOR", "PRES": "PRESIDENTE",
         "DEP": "DEPUTADO", "SEN": "SENADOR", "GOV": "GOVERNADOR", "ENG": "ENGENHEIRO", "CAP": "CAPITAO"}


def tema(texto):
    t = up(texto)
    for nome, rx in _TEMAS:
        if rx.search(t):
            return nome
    return "Outros"


def rua(texto):
    t = up(texto)
    t = re.sub(r"\b([A-Z]{1,4})\.\s*", lambda m: ABREV.get(m.group(1), m.group(1)) + " ", t)
    m = re.search(r"\b(RUA|AVENIDA|AV|ESTRADA|SERVIDAO|TRAVESSA|ALAMEDA|RODOVIA)\s+([A-Z0-9][A-Z0-9 ]{2,60}?)(?=,|;|\.|\bN[OU]?\s*\d|\bNO BAIRRO|\bBAIRRO|\bPROXIM|\bEM FRENTE|\bESQUINA|\bENTRE|\bJUNTO|\bNAS\b|\bNA ALTURA|\bAO LADO|\bDEFRONTE|\bATE\b|\bE RUA|$)", t)
    if not m:
        return None
    tipo = "AVENIDA" if m.group(1) == "AV" else m.group(1)
    nome = re.sub(r"\s+", " ", m.group(2)).strip()
    nome = " ".join(ABREV.get(w, w) for w in nome.split())
    return f"{tipo} {nome}".lower()


SIMBOLICAS = ("mocao_aplauso", "mocao_pesar", "mocao_posicionamento", "pl_rua", "titulo", "data_comemorativa")

_TITULO = re.compile(r"CONCEDE\b.{0,20}\bTITULO|CIDADA[O]? (HONORARI|BENEMERIT)|MEDALHA|COMENDA|DIPLOMA DE (HONRA|MERITO)")
_PESAR = re.compile(r"PESAR|FALECIMENT|LUTO\b|CONDOLENC")
_APLAUSO = re.compile(r"APLAUSO|CONGRATUL|HOMENAG|RECONHECIMENTO|PARABEN|LOUVOR")
_DATA = re.compile(r"\b(INSTITUI|INSTITUICAO|OFICIALIZA)\b.{0,60}\b(DIA|SEMANA|MES|CALENDARIO|FIM DE SEMANA)\b"
                   r"|CALENDARIO OFICIAL|DATA COMEMORATIVA")


def tipo_prop(tipo, ementa):
    """Classe usada no site. Simbólicas (SIMBOLICAS): mocao_aplauso, mocao_pesar, mocao_posicionamento, pl_rua,
    titulo, data_comemorativa. Demais: indicacao, utilidade_publica, pl_substantivo, req_info, req_outros, outros.
    A ordem dos testes importa: título de cidadão vem antes do tipo (aparece em lei, resolução e decreto)."""
    tp, e = up(tipo), up(ementa)
    if "INDICA" in tp:
        return "indicacao"
    if "MOC" in tp:
        if _PESAR.search(e):
            return "mocao_pesar"
        return "mocao_aplauso" if _APLAUSO.search(e) else "mocao_posicionamento"
    if "REQUERIMENTO" in tp:
        return "req_info" if re.search(r"INFORMAC|ENCAMINH|CÓPIA|COPIA|ESCLARECIMENT|RELACAO|RELATORIO|DADOS", e) else "req_outros"
    if "PROJETO" in tp:
        if _TITULO.search(e):
            return "titulo"
        if re.search(r"DECLARA\b.{0,20}UTILIDADE PUBLICA", e):
            return "utilidade_publica"
        if re.search(r"\bDENOMINA(CAO)?\b|\bDA NOME\b", e) and not re.search(r"REGULAMENTA|\bCRIA\b|MEDIDAS", e):
            return "pl_rua"
        if _DATA.search(e):
            return "data_comemorativa"
        if "LEI" in tp or "LEI" in e:
            return "pl_substantivo"
    return "outros"
