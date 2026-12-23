"""TARIS - Calculadora de Percentual de Remoção · Versão 1.7.1"""
import csv
import math
import os
import sys
from datetime import datetime

VERSAO = "1.7.1"
LARGURA = 90  # largura única de todas as molduras (cabe no cmd padrão)

VERDE, AMARELO, VERMELHO, CIANO = "92", "93", "91", "96"


# ----------------------------------------------------------------------------
# Aparência
# ----------------------------------------------------------------------------
def cor(texto, codigo):
    return f"\033[{codigo}m{texto}\033[0m"


def limpar_tela():
    os.system("cls" if os.name == "nt" else "clear")


def caixa(*linhas):
    print(cor("╔" + "═" * (LARGURA - 2) + "╗", CIANO))
    for linha in linhas:
        print(cor("║", CIANO) + linha.center(LARGURA - 2) + cor("║", CIANO))
    print(cor("╚" + "═" * (LARGURA - 2) + "╝", CIANO))


def secao(titulo):
    print("\n" + cor(f"─ {titulo} ".ljust(LARGURA, "─"), CIANO))


def erro(msg):
    print(cor(f"\n [ERRO] {msg}", VERMELHO))


def aviso(msg):
    print(cor(f"\n [AVISO] {msg}", AMARELO))


def pausar():
    input("\n Pressione a tecla [ENTER] para voltar ao MENU")


# ----------------------------------------------------------------------------
# Entradas
# ----------------------------------------------------------------------------
def ler_numero_valido(mensagem, cancelavel = False):
    """Aceita vírgula ou ponto e recusa texto, 'nan' e 'inf'.

    Com cancelavel = True, depois de uma entrada inválida pergunta se o 
    usuário quer continuar; se não quiser, devolve None."""
    while True:
        try:
            valor = float(input(f"  {mensagem}: ").strip().replace(",", "."))
        except ValueError:
            erro(" Digite apenas números.")
        else:
            if math.isfinite(valor):
                return valor
            erro(" Digite um número finito.")
        if cancelavel and not confirmar("Continuar digitando?"):
            return None


def confirmar(pergunta):
    while True:
        resposta = input(f"  {pergunta} (S/N): ").strip().upper()
        if resposta in ("S", "N"):
            return resposta == "S"
        erro(" Responda com S ou N.")


def ler_nome():
    while True:
        nome = input(" Nome da amostra: ").strip()
        if nome:
            return nome
        erro(" O nome não pode ficar vazio.")


def ler_texto_opcional(mensagem):
    """Texto livre. A tecla [ENTER] pula e devolve ''."""
    return input(f"  {mensagem} (A tecla [ENTER] pula): ").strip()


def ler_numero_opcional(mensagem, minimo=None, maximo=None,
                        minimo_exclusivo=False):
    """Número opcional. A tecla [ENTER] pula e devolve None."""
    while True:
        texto = input(f"  {mensagem} (A tecla [ENTER] pula): ").strip()
        if not texto:
            return None
        try:
            valor = float(texto.replace(",", "."))
        except ValueError:
            erro(" Digite apenas números.")
            continue
        if not math.isfinite(valor):
            erro(" Digite um número finito.")
        elif minimo is not None and valor < minimo:
            erro(f" O valor deve ser maior ou igual a {minimo:g}.")
        elif minimo_exclusivo and valor == minimo:
            erro(f" O valor deve ser maior que {minimo:g}.")
        elif maximo is not None and valor > maximo:
            erro(f" O valor deve ser no máximo {maximo:g}.")
        else:
            return valor


def ler_tempo(tempos_de_coleta):
    """Retorna o tempo em minutos, ou None se o usuário só apertar a tecla [ENTER]."""
    while True:
        texto = input("  Tempo de reação em min (A tecla [ENTER] encerra): ").strip()
        if not texto:
            return None
        try:
            tempo = float(texto.replace(",", "."))
        except ValueError:
            erro(" Digite apenas números.")
            continue
        if not math.isfinite(tempo) or tempo <= 0:
            erro(" O tempo deve ser maior que zero.")
        elif tempo in tempos_de_coleta:
            erro(" Esse tempo já foi registrado.")
        else:
            return tempo


def ler_parametros():
    """Parâmetros experimentais do ensaio. Tudo é opcional, exceto a lâmpada."""
    secao("PARÂMETROS EXPERIMENTAIS (A tecla [ENTER] pula o item)")
    par = {}
    par["material"] = ler_texto_opcional("Material usado")
    par["tempo_total"] = ler_numero_opcional(
        "Tempo total do experimento (min)", 0, minimo_exclusivo=True)
    par["lampada"] = confirmar("Há lâmpada no experimento?")
    par["tipo_lampada"] = (ler_texto_opcional("Tipo de lâmpada (ex.: UV-C 254 nm)")
                           if par["lampada"] else "")
    par["massa"] = ler_numero_opcional("Massa do material (g)", 0)
    par["poluente"] = ler_texto_opcional("Nome do poluente-alvo")
    par["conc_poluente"] = ler_numero_opcional(
        "Concentração do poluente-alvo (mg/L)", 0, minimo_exclusivo=True)
    par["volume"] = ler_numero_opcional(
        "Volume de solução (mL)", 0, minimo_exclusivo=True)
    par["agitacao"] = ler_texto_opcional("Tipo de agitação (ex.: magnética)")
    par["ph"] = ler_numero_opcional("pH", 0, 14)
    par["temperatura"] = ler_numero_opcional("Temperatura (°C)", 0, 100)
    par["filtro"] = ler_texto_opcional("Filtro usado")
    par["equipamento"] = ler_texto_opcional("Equipamento de análise")
    return par


# ----------------------------------------------------------------------------
# Cálculos
# ----------------------------------------------------------------------------
def concentracao(area, a, b):
    return (area - b) / a


def equacao(a, b, r2 = None):
    sinal = "+" if b >= 0 else "-"
    texto = f"A = {a:.6g} · C {sinal} {abs(b):.6g}"
    if r2 is not None:
        texto += f"  (R² aj. = {r2:.4f})"
    return texto


def calcular_ponto(tempo, ci, cx, marcado):
    """Monta o dicionário de uma coleta."""
    return {
        "tempo": tempo,
        "cx": cx,
        "razao": cx / ci,
        "remocao": (1 - cx / ci) * 100,
        "marcado": marcado,
    }


def ler_curva():
    """Devolve (a, b, r2), ou None se o usuário desistir."""
    secao("CURVA ANALÍTICA  (A = a · C + b)")
    while True:
        a = ler_numero_valido("Coeficiente angular (a / inclinação)", cancelavel = True)
        if a is None:
            return None
        if a == 0:
            erro(" O coeficiente angular não pode ser zero.")
            continue
        if a < 0:
            aviso(" Inclinação negativa é incomum em curvas de área de pico.")
            if not confirmar("Manter este valor?"):
                continue
        break
    b = ler_numero_valido("Coeficiente linear  (b / intercepto)", cancelavel = True)
    if b is None:
        return None
    r2 = ler_numero_opcional("Adj. R² da curva", 0, 1)
    if r2 is not None and r2 < 0.98:
        aviso(" R² aj. abaixo de 0,98: A curva pode não ser linear o suficiente. "
              "O valor foi mantido.")
    return a, b, r2


def ler_inicial(a, b):
    """Valida a área inicial antes de pedir a final."""
    while True:
        area = ler_numero_valido("Área do pico no tempo inicial (ti)")
        if area <= 0:
            erro(" A área inicial deve ser maior que zero.")
            continue
        ci = concentracao(area, a, b)
        if ci <= 0:
            erro(f" Ci calculada = {ci:.4f} mg/L. Confira a área e a curva.")
            continue
        return ci


def ler_final(a, b):
    """Retorna (cx, abaixo_da_curva)."""
    while True:
        area = ler_numero_valido("Área do pico no tempo arbitrário   (tx)  [0 = sem pico]")
        if area < 0:
            erro(" A área não pode ser negativa.")
            continue
        if area == 0:
            aviso(" Pico não detectado: Cx será registrado como 0 (*).")
            if confirmar("Confirmar?"):
                return 0.0, True
            continue
        cx = concentracao(area, a, b)
        if cx < 0:
            aviso(f" Área abaixo do intercepto (Cx calculada = {cx:.4f} mg/L).")
            if confirmar("Registrar Cx = 0? (N para digitar novamente)"):
                return 0.0, True
            continue
        return cx, False


# ----------------------------------------------------------------------------
# Formatação dos parâmetros (tela e CSV)
# ----------------------------------------------------------------------------
def num(valor):
    """Número sem zeros inúteis: 10.0 -> '10', 7.25 -> '7.25'."""
    return f"{valor:.10g}"


def lista_parametros(par):
    """Lista de (rótulo, valor) para exibir na tela."""
    def v(valor, unidade=""):
        if valor is None or valor == "":
            return "—"
        if isinstance(valor, float):
            valor = num(valor)
        return f"{valor} {unidade}".strip()

    return [
        ("Material", v(par["material"])),
        ("Tempo total", v(par["tempo_total"], "min")),
        ("Lâmpada", "Presente" if par["lampada"] else "Ausente"),
        ("Tipo de lâmpada", v(par["tipo_lampada"])),
        ("Massa do material", v(par["massa"], "g")),
        ("Poluente-alvo", v(par["poluente"])),
        ("Concentração do poluente-alvo", v(par["conc_poluente"], "mg/L")),
        ("Volume de solução", v(par["volume"], "mL")),
        ("Agitação", v(par["agitacao"])),
        ("pH", v(par["ph"])),
        ("Temperatura", v(par["temperatura"], "°C")),
        ("Filtro", v(par["filtro"])),
        ("Equipamento de análise", v(par["equipamento"])),
    ]


CABECALHO_PARAMETROS = [
    "Material", "Tempo total (min)", "Lâmpada", "Tipo de lâmpada",
    "Massa do material (g)", "Poluente-alvo", "Concentração do poluente-alvo (mg/L)",
    "Volume de solução (mL)", "Agitação", "pH", "Temperatura (°C)", "Filtro", "Equipamento de análise",
]


def campos_csv(par):
    """Valores dos parâmetros, na ordem do CABECALHO_PARAMETROS."""
    def n(valor):
        return "" if valor is None else num(valor).replace(".", ",")

    return [
        par["material"], n(par["tempo_total"]),
        "Presente" if par["lampada"] else "Ausente", par["tipo_lampada"],
        n(par["massa"]), par["poluente"], n(par["conc_poluente"]),
        n(par["volume"]), par["agitacao"], n(par["ph"]), n(par["temperatura"]), 
        par["filtro"], par["equipamento"],
    ]


# ----------------------------------------------------------------------------
# Condições instrumentais (HPLC)
# ----------------------------------------------------------------------------
# (chave, rótulo, tipo, unidade, mínimo, máximo, mínimo_exclusivo)
CAMPOS_HPLC = [
    ("detector", "Detector", "texto", "", None, None, False),
    ("comp_onda", "Comprimento de onda", "num", "nm", 0, None, True),
    ("fase_movel", "Fase móvel", "texto", "", None, None, False),
    ("prop_fase_movel", "Proporção de fase móvel", "texto", "", None, None, False),
    ("eluicao", "Modo de eluição", "texto", "", None, None, False),
    ("fase_estacionaria", "Fase estacionária", "texto", "", None, None, False),
    ("linha_da_coluna", "Linha", "texto", "", None, None, False),
    ("fabricante_da_coluna", "Fabricante", "texto", "", None, None, False),
    ("coluna", "Dimensões da coluna", "texto", "mm", None, None, False),
    ("particula", "Tamanho de partícula", "num", "µm", 0, None, True),
    ("fluxo", "Fluxo", "num", "mL/min", 0, None, True),
    ("pressao", "Pressão", "num", "bar", 0, None, False),
    ("temp_coluna", "Temperatura da coluna", "num", "°C", 0, 100, False),
    ("vol_injecao", "Volume de injeção", "num", "µL", 0, None, True),
    ("tempo_corrida", "Tempo de corrida", "num", "min", 0, None, True),
    ("tempo_retencao_analito", "Tr dos Analitos", "num", "min", 0, None, False),
]


def hplc_vazio():
    return {c[0]: None for c in CAMPOS_HPLC}

def hplc_preenchido(hplc):
    return any(v is not None for v in hplc.values())

def valor_hplc(valor):
    """Texto para exibir: '—' quando não informado."""
    if valor is None:
        return "—"
    return num(valor) if isinstance(valor, float) else valor

def ler_campo_hplc(campo, atual):
    """ENTER mantém o valor atual; '-' limpa; senão grava o novo valor."""
    _, rotulo, tipo, unidade, minimo, maximo, exclusivo = campo
    titulo = f"{rotulo} ({unidade})" if unidade else rotulo
    while True:
        texto = input(f"  {titulo} [atual: {valor_hplc(atual)}] "
                      "(ENTER mantém, - limpa): ").strip()
        if not texto:
            return atual
        if texto == "-":
            return None
        if tipo == "texto":
            return texto
        try:
            valor = float(texto.replace(",", "."))
        except ValueError:
            erro(" Digite apenas números.")
            continue
        if not math.isfinite(valor):
            erro(" Digite um número finito.")
        elif minimo is not None and valor < minimo:
            erro(f" O valor deve ser maior ou igual a {minimo:g}.")
        elif exclusivo and valor == minimo:
            erro(f" O valor deve ser maior que {minimo:g}.")
        elif maximo is not None and valor > maximo:
            erro(f" O valor deve ser no máximo {maximo:g}.")
        else:
            return valor

def mostrar_hplc(hplc):
    secao("CONDIÇÕES INSTRUMENTAIS (HPLC)")
    if not hplc_preenchido(hplc):
        aviso(" Nenhuma condição definida ainda.")
    larguras = (4, 26, 34, 10)
    titulos = ("Nº", "Parâmetro", "Valor", "Unidade")

    def borda(esq, meio, dir_):
        print("  " + esq + meio.join("─" * w for w in larguras) + dir_)

    def linha(valores):
        print("  │" + "│".join(f"{str(v):^{w}}" for v, w in zip(valores, larguras)) + "│")

    print()
    borda("┌", "┬", "┐")
    linha(titulos)
    borda("├", "┼", "┤")
    for i, c in enumerate(CAMPOS_HPLC, 1):
        linha((i, c[1], valor_hplc(hplc[c[0]]), c[3] or "—"))
    borda("└", "┴", "┘")


def menu_hplc(hplc):
    """Submenu HPLC. Altera o dicionário `hplc` no lugar."""
    while True:
        limpar_tela()
        caixa("CONDIÇÕES: METODOLOGIA CROMATOGRÁFICA PARA ANÁLISE NO HPLC")
        print()
        print("  [1] Definir / preencher todas as condições")
        print("  [2] Alterar um parâmetro")
        print("  [3] Ver condições")
        print("  [4] Limpar tudo")
        print("  [0] Voltar ao menu\n")
        opcao = input("  Opção > ").strip()

        if opcao == "1":
            secao("DEFINIR CONDIÇÕES  (ENTER mantém o valor atual)")
            for campo in CAMPOS_HPLC:
                hplc[campo[0]] = ler_campo_hplc(campo, hplc[campo[0]])
            mostrar_hplc(hplc)
            print(cor("\n Condições gravadas.", VERDE))
            pausar()
        elif opcao == "2":
            mostrar_hplc(hplc)
            print()
            escolha = input("  Número do parâmetro (ENTER cancela): ").strip()
            if not escolha:
                continue
            if not escolha.isdigit() or not 1 <= int(escolha) <= len(CAMPOS_HPLC):
                erro(" O número é inválido.")
                pausar()
                continue
            campo = CAMPOS_HPLC[int(escolha) - 1]
            hplc[campo[0]] = ler_campo_hplc(campo, hplc[campo[0]])
            print(cor("\n Parâmetro atualizado.", VERDE))
            pausar()
        elif opcao == "3":
            mostrar_hplc(hplc)
            pausar()
        elif opcao == "4":
            if confirmar("  Apagar todas as condições HPLC?"):
                hplc.update(hplc_vazio())
                print(cor(" Condições apagadas.", VERDE))
            pausar()
        elif opcao == "0":
            return
        else:
            erro(" A opção é inválida.")
            pausar()


# ----------------------------------------------------------------------------
# Telas
# ----------------------------------------------------------------------------
def novo_ensaio(a, b, numero, anteriores=None):
    """Uma amostra: uma concentração inicial (t0) e várias coletas no tempo.

    `anteriores` são os parâmetros do ensaio anterior, para poder reutilizá-los.
    """
    secao(f"ENSAIO {numero}")
    nome = ler_nome()
    obs = input(" Observação (A tecla [ENTER] pula): ").strip()

    if anteriores and confirmar("Usar os mesmos parâmetros do ensaio anterior?"):
        par = dict(anteriores)
    else:
        par = ler_parametros()

    ci = ler_inicial(a, b)
    print(cor(f"  Ci = {ci:.4f} mg/L", VERDE))

    pontos = []
    while True:
        print()
        tempo = ler_tempo([p["tempo"] for p in pontos])
        if tempo is None:
            if pontos:
                break
            erro(" Registre ao menos uma coleta.")
            continue
        cx, marcado = ler_final(a, b)
        ponto = calcular_ponto(tempo, ci, cx, marcado)
        pontos.append(ponto)
        print(cor(f"  Cx = {cx:.4f} mg/L   Remoção = {ponto['remocao']:.2f}%", VERDE))
        if cx > ci:
            aviso(" Cx maior que Ci: remoção negativa. Confira a área.")

    if par["tempo_total"] is not None and pontos:
        if max(p["tempo"] for p in pontos) > par["tempo_total"]:
            aviso(" Há coleta com tempo maior que o tempo total informado.")

    pontos.sort(key=lambda p: p["tempo"])
    ensaio = {"numero": numero, "nome": nome, "obs": obs, "params": par,
              "ci": ci, "pontos": pontos}
    mostrar_ensaio(ensaio)
    return ensaio


def mostrar_parametros(par):
    itens = lista_parametros(par)
    metade = (len(itens) + 1) // 2
    print(" Parâmetros experimentais:\n")
    for i in range(metade):
        esq = f"{itens[i][0]}: {itens[i][1]}"
        j = i + metade
        dir_ = f"{itens[j][0]}: {itens[j][1]}" if j < len(itens) else ""
        print(f"    {esq:<36}{dir_}")


def mostrar_ensaio(ensaio):
    larguras = (12, 14, 12, 14)
    titulos = ("t (min)", "C (mg/L)", "C/Ci", "Remoção (%)")

    def borda(esq, meio, dir_):
        print(esq + meio.join("─" * w for w in larguras) + dir_)

    def linha(valores):
        print("│" + "│".join(f"{v:^{w}}" for v, w in zip(valores, larguras)) + "│")

    ci = ensaio["ci"]
    print(f"\n Ensaio {ensaio['numero']}: {ensaio['nome']}")
    if ensaio["obs"]:
        print(f" Observação: {ensaio['obs']}")
    mostrar_parametros(ensaio["params"])
    print()
    borda("┌", "┬", "┐")
    linha(titulos)
    borda("├", "┼", "┤")
    linha((0, f"{ci:.4f}", f"{1:.4f}", f"{0:.2f}"))
    for p in ensaio["pontos"]:
        marca = "*" if p["marcado"] else ""
        linha((f"{p['tempo']:g}", f"{p['cx']:.4f}{marca}",
               f"{p['razao']:.4f}", f"{p['remocao']:.2f}"))
    borda("└", "┴", "┘")
    if any(p["marcado"] for p in ensaio["pontos"]):
        print("  * Sem pico ou abaixo da curva: C considerada igual a zero.")


def mostrar_resumo(historico, a, b, r2 = None):
    secao("RESUMO DOS ENSAIOS")
    if not historico:
        aviso(" Nenhum ensaio registrado com esta curva. Realize um e faça o registro.")
        return
    print(f" Curva: {equacao(a, b, r2)}")
    for ensaio in historico:
        mostrar_ensaio(ensaio)


# ----------------------------------------------------------------------------
# Exportação
# ----------------------------------------------------------------------------
def numero_br(valor, casas=4):
    """Formata com vírgula decimal, como o Excel em português espera."""
    return f"{valor:.{casas}f}".replace(".", ",")


def exportar_csv(historico, a, b, hplc, r2 = None, padroes = None, r2_comum = None, diluicoes = None):
    """Grava o CSV na pasta do programa. Retorna True se deu certo."""
    if not (historico or diluicoes or hplc_preenchido(hplc) or a is not None):
        aviso(" Não há dados para exportar. Defina a curva, as condições do HPLC, "
              "uma diluição ou um ensaio.")
        return False

    if getattr(sys, "frozen", False):          # rodando como .exe
        pasta = os.path.dirname(sys.executable)
    else:                                       # rodando como .py
        pasta = os.path.dirname(os.path.abspath(__file__))
    nome = f"remocao_{datetime.now():%Y-%m-%d_%H-%M-%S}.csv"
    caminho = os.path.join(pasta, nome)

    try:
        with open(caminho, "w", newline="", encoding="utf-8-sig") as arquivo:
            escritor = csv.writer(arquivo, delimiter=";")
            if a is not None:
                escritor.writerow(["Curva", equacao(a, b).replace(".", ",")]
                              + (["R²", numero_br(r2_comum, 6)] if r2_comum is not None else [])
                              + (["R² aj.", numero_br(r2, 6)] if r2 is not None else []))
            if padroes:
                escritor.writerow([])
                escritor.writerow(["Padrões da curva de calibração"])
                escritor.writerow(["Concentração (mg/L)", "Sinal"])
                for x, y in padroes:
                    escritor.writerow([num(x).replace(".", ","),
                                       num(y).replace(".", ",")])
            if hplc_preenchido(hplc):
                if a is not None:
                    escritor.writerow([])
                escritor.writerow(["Condições intrumentais (HPLC)"])
                escritor.writerow(["Parâmetro", "Valor", "Unidade"])
                for c in CAMPOS_HPLC:
                    v = hplc[c[0]]
                    if isinstance(v, float):
                        v = num(v).replace(".", ",")
                    escritor.writerow([c[1], "" if v is None else v, c[3]])
                escritor.writerow([])
            if diluicoes:
                if a is not None and not hplc_preenchido(hplc):
                    escritor.writerow([])
                escritor.writerow(["Cálculo de diluição (C1·V1 = C2·V2)"])
                escritor.writerow(["Nº", "Identificação", "C_solução-estoque (mg/L)",
                                   "C_experimental (mg/L)", "V_final (mL)", "V_necessário (mL)",
                                   "V_necessário (µL)", "V_solvente (mL)", "V_solvente (µL)"])
                for d in diluicoes:
                    escritor.writerow([d["numero"], d["nome"]] + [
                        num(d[k]).replace(".", ",") for k in
                        ("c_estoque", "c_experimental", "v_final", "v_estoque_ml", "v_estoque_ul", "v_solvente_ml", "v_estoque_ul")])
                escritor.writerow([])
            if historico:
                escritor.writerow(["Ensaio", "Amostra", "t (min)", "C (mg/L)",
                               "C/Ci", "Remoção (%)", "Observação"]
                              + CABECALHO_PARAMETROS)
            for e in historico:
                extras = campos_csv(e["params"])
                # A observação digitada fica só na linha do t0.
                escritor.writerow([e["numero"], e["nome"], 0, numero_br(e["ci"]),
                                   numero_br(1), numero_br(0, 2), e["obs"]]
                                  + extras)
                for p in e["pontos"]:
                    obs = "C considerada zero" if p["marcado"] else ""
                    escritor.writerow([
                        e["numero"], e["nome"], f"{p['tempo']:g}".replace(".", ","),
                        numero_br(p["cx"]), numero_br(p["razao"]),
                        numero_br(p["remocao"], 2), obs] + extras)
    except OSError as falha:
        erro(f" Não foi possível salvar: {falha}")
        return False

    print(cor(f" Arquivo salvo em: {caminho}", VERDE))
    return True


def apresentacao():
       secao("INSTRUÇÕES DE USO")
       print("""
  Seja muito bem-vindo(a) ao Taris. Esse programa calcula o percentual de 
  remoção de um composto, comparando a sua concentração no tempo inicial (ti) 
  e no tempo arbitrário (tx) do experimento. Ele se baseia na Lei de 
  Lambert-Beer que relaciona a absorção de luz por uma substância com a 
  concentração dessa substância e o caminho que a luz percorre nela, 
  dada por:

                       A = ε · l · c

    Onde:
        
        • A = Absorbância (adimensional);
        • ε = Coeficiente de Absortividade Molar (L · mol⁻¹ · cm⁻¹);
        • l = Caminho óptico (cm);
        • c = Concentração (mol/L, mg/L, μg/L, ng/L, etc.).               
   
  Como funciona:

    1. Você informa a curva de calibração (analítica) do composto ou constrói
    uma através da opção [4] do programa: 
    
                       A = a · C + b

    Onde:
        
        • A = Área do pico (adimensional);
        • C = Concentração (mol/L, mg/L, μg/L, ng/L, etc.);
        • a = Coeficiente Angular da Curva Analítica;
        • b = Coeficiente Linear da Curva Analítica.

    2. Para cada amostra, informe o nome, a observação (se houver), os 
       parâmetros experimentais (material, poluente-alvo, lâmpada, pH, etc.) 
       e a área do pico inicial (ti).
       Em seguida, informe o tempo (tx) e a área do pico de cada coleta.

    3. O programa converte as áreas em concentrações: C = (A - b) / a.

    4. E calcula a remoção com base na relação: 

           Percentual de Remoção (%) = (1 - Cx / Ci) x 100.

    5. Na opção [5] você pode registrar as condições da análise cromatográfica
    (detector, fase móvel, coluna, fluxo, etc.), que ficam salvas no programa
    durante o seu uso.

    6. Na opção [6] você pode calcular diluições (C1·V1 = C2·V2) para auxiliar
    no preparo das soluções de análise, tendo como base a solução-estoque, o 
    volume desejado e a concentração desejada.

    7. Na opção [7] você pode revisitar esse tutorial para recordar o funcionamento 
    do aplicativo e conhecer um pouco sobre o projeto e os seus desenvolvedores.

    8. Por fim, os dados podem ser alocados numa tabela (opção [8]) gerada pelo 
    próprio programa que pode ser exportada em CSV e aberta em programas de 
    planilhas eletrônicas como o Microsoft Excel e o LibreCalc para análise 
    posterior.

    9. Na opção [0] você pode sair do programa, após ter realizado a exportação dos
    dados.

  IMPORTANTE: Use SEMPRE a mesma unidade e as mesmas condições de análise na 
  curva e nas amostras para evitar possíveis erros de cálculo e bugs.
""")


# ----------------------------------------------------------------------------
# Curva de calibração construída no programa
# ----------------------------------------------------------------------------
def regressao(pontos):
    """Mínimos quadrados. Devolve (a, b, r2_aj, r2) ou None se não der para ajustar."""
    xs = [x for x, _ in pontos]
    ys = [y for _, y in pontos]
    if max(xs) == min(xs) or max(ys) == min(ys):
        return None
    n = len(pontos)
    xm = sum(xs) / n
    ym = sum(ys) / n
    sxx = sum((x - xm) ** 2 for x in xs)
    sxy = sum((x - xm) * (y - ym) for x, y in pontos)
    a = sxy / sxx
    b = ym - a * xm
    ss_res = sum((y - (a * x + b)) ** 2 for x, y in pontos)
    ss_tot = sum((y - ym) ** 2 for y in ys)
    r2 = 1 - ss_res / ss_tot
    r2_aj = 1 - (1 - r2) * (n-1) / (n-2) # 1 variável independente (x)
    return a, b, r2_aj, r2

def coletar_padroes(pontos):
    """Acrescenta padrões à lista. ENTER na concentração encerra."""
    while True:
        n = len(pontos) + 1
        texto = input(f"\n  Padrão {n} · concentração (mg/L) (ENTER encerra): ").strip()
        if not texto:
            return
        try:
            x = float(texto.replace(",", "."))
        except ValueError:
            erro(" Digite apenas números.")
            continue
        if not math.isfinite(x) or x < 0:
            erro(" A concentração deve ser um número maior ou igual a zero.")
            continue
        y = ler_numero_valido(f"Padrão {n} · sinal (área/absorbância)")
        pontos.append((x, y))

def mostrar_padroes(pontos, resultado):
    larguras = (6, 16, 14, 14, 12)
    titulos = ("Nº", "Conc. (mg/L)", "Sinal", "Sinal calc.", "Resíduo")

    def borda(esq, meio, dir_):
        print("  " + esq + meio.join("─" * w for w in larguras) + dir_)

    def linha(valores):
        print("  │" + "│".join(f"{str(v):^{w}}" for v, w in zip(valores, larguras)) + "│")

    secao("PADRÕES INFORMADOS")
    borda("┌", "┬", "┐")
    linha(titulos)
    borda("├", "┼", "┤")
    for i, (x, y) in enumerate(pontos, 1):
        if resultado:
            a, b = resultado[0], resultado[1]
            calc = a * x + b
            linha((i, num(x), num(y), f"{calc:.6g}", f"{y - calc:.4g}"))
        else:
            linha((i, num(x), num(y), "—", "—"))
    borda("└", "┴", "┘")

    if resultado is None:
        erro(" Não foi possível ajustar a reta (concentrações iguais ou sinal constante).")
        return
    a, b, r2_aj, r2 = resultado
    print()
    print(cor(f"  {equacao(a, b, r2_aj)}", VERDE))
    print(f" R² = {r2:.4f}   ·   R² ajustado = {r2_aj:.4f}  (o ajustado é o principal)")
    if r2_aj < 0.98:
        aviso(" Adj. R² abaixo de 0,98 (critério de linearidade comum). "
              "Considere revisar ou remover algum padrão.")
    if a <= 0:
        aviso(" A inclinação é menor ou igual a zero: confira os valores.")


def construir_curva():
    """Pede os padrões e calcula a curva. Devolve (a, b, r2, pontos) ou None."""
    secao("CONSTRUIR CURVA ANALÍTICA")
    print(" Informe a concentração (mg/L) e o sinal (área ou absorbância)")
    print(" de cada padrão. Mínimo de 3 padrões; o ideal é 5 ou mais.")
    pontos = []
    coletar = True
    while True:
        if coletar:
            coletar_padroes(pontos)
            coletar = False
        if len(pontos) < 3:
            aviso(f" Há {len(pontos)} padrão(ões); são necessários pelo menos 3.")
            if not confirmar("  Continuar adicionando padrões?"):
                return None
            coletar = True
            continue

        resultado = regressao(pontos)
        mostrar_padroes(pontos, resultado)
        print("\n  [1] Adicionar mais padrões")
        print("  [2] Remover um padrão")
        print("  [3] Usar esta curva")
        print("  [0] Cancelar\n")
        opcao = input("  Opção > ").strip()

        if opcao == "1":
            coletar = True
        elif opcao == "2":
            escolha = input("  Número do padrão a remover (ENTER cancela): ").strip()
            if escolha.isdigit() and 1 <= int(escolha) <= len(pontos):
                pontos.pop(int(escolha) - 1)
            elif escolha:
                erro(" O número é inválido.")
        elif opcao == "3":
            if resultado is None:
                erro(" Não há curva válida para usar.")
            else:
                a, b, r2_aj, r2 = resultado
                return a, b, r2_aj, r2, list(pontos)
        elif opcao == "0":
            if confirmar("Descartar os padrões digitados?"):
                return None
        else:
            erro(" Opção inválida, tente novamente.")


def confirmar_troca_curva(a, b, r2, historico, salvo):
    """Avisa que trocar a curva apaga os ensaios. True = pode seguir."""
    if a is not None:
        print(f"\n Curva atual: {equacao(a, b, r2)}")
    if historico:
        aviso(" Modificar a curva apaga os ensaios registrados.")
        if not salvo:
            aviso(" Há ensaios não exportados.")
        return confirmar(" Deseja continuar?")
    return True


# ----------------------------------------------------------------------------
# Cálculo de diluição  (C1 · V1 = C2 · V2)
# ----------------------------------------------------------------------------
def calcular_diluicao(c_estoque, c_experimental, v_final):
    """Volumes em mL. V1 = C2 · V2 / C1"""
    v_estoque = c_experimental * v_final / c_estoque
    v_solvente_ml = v_final - v_estoque
    return {
        "c_estoque": c_estoque,
        "c_experimental": c_experimental,
        "v_final": v_final,
        "v_estoque_ml": v_estoque,
        "v_estoque_ul": v_estoque * 1000,
        "v_solvente_ml": v_final - v_estoque,
        "v_solvente_ul": v_solvente_ml * 1000,
    }

def ler_positivo (mensagem):
    while True:
        valor = ler_numero_valido(mensagem)
        if valor > 0:
            return valor
        erro(" O valor deve ser maior que zero.")

def ler_diluicao(numero):
    secao(f"DILUIÇÃO {numero}")
    nome = ler_texto_opcional("Identificação (ex.: padrão 10 mg/L)")
    c_estoque = ler_positivo("Concentração da solução estoque (mg/L)")
    while True:
        c_experimental = ler_positivo("Concentração desejada (mg/L)")
        if c_experimental <= c_estoque:
            break
        erro(" A concentração desejada não pode ser maior que a do estoque.")
    v_final = ler_positivo("Volume final da solução (mL)")

    d = calcular_diluicao(c_estoque, c_experimental, v_final)
    d["numero"] = numero
    d["nome"] = nome

    secao("RESULTADO")
    print(f"  Fator de diluição : {c_estoque / c_experimental:.5g}x")
    print(cor(f"  Volume de solução estoque: {d['v_estoque_ml']:.5g} mL"
              f"  =  {d['v_estoque_ul']:.5g} µL", VERDE))
    print(f"  Volume de solvente : {d['v_solvente_ml']:.5g} mL")
    print(f"  Volume de solvente : {d['v_solvente_ul']:.5g} μL")
    if c_experimental == c_estoque:
        aviso(" As concentrações são iguais: não há diluição.")
    elif d["v_estoque_ul"] < 10:
        aviso(" Volume de estoque menor que 10 µL: difícil de pipetar com "
              " precisão. Considere uma diluição intermediária ou um volume "
              " final maior.")
    return d

def mostrar_diluicoes(diluicoes):
    secao("DILUIÇÕES CALCULADAS")
    if not diluicoes:
        aviso(" Nenhuma diluição calculada ainda.")
        return
    print(" Concentrações em mg/L · volumes em mL (exceto onde indicado)\n")
    larguras = (3, 14, 9, 9, 9, 9, 9, 10, 10)
    titulos = ("Nº", "Identificação", "C est.", "C des.", "V final",
               "V est.mL", "V est.µL", "V solv.mL", "V solv.ul")

    def borda(esq, meio, dir_):
        print("  " + esq + meio.join("─" * w for w in larguras) + dir_)

    def linha(valores):
        print("  │" + "│".join(f"{str(v):^{w}}" for v, w in zip(valores, larguras)) + "│")

    borda("┌", "┬", "┐")
    linha(titulos)
    borda("├", "┼", "┤")
    for d in diluicoes:
        linha((d["numero"], d["nome"][:14] or "—", f"{d['c_estoque']:.5g}",
               f"{d['c_experimental']:.5g}", f"{d['v_final']:.5g}",
               f"{d['v_estoque_ml']:.4g}", f"{d['v_estoque_ul']:.4g}",
               f"{d['v_solvente_ml']:.4g}",
               f"{d['v_solvente_ul']:.4g}"
               ))
    borda("└", "┴", "┘")

def menu_diluicao(diluicoes):
    """Submenu de diluição. Altera a lista `diluicoes` no lugar."""
    while True:
        limpar_tela()
        caixa("CÁLCULO DE DILUIÇÃO")
        print(f"\n Diluições registradas : {len(diluicoes)}\n")
        print("  [1] Nova diluição")
        print("  [2] Ver diluições")
        print("  [3] Limpar todas")
        print("  [0] Voltar ao MENU\n")
        opcao = input("  Opção > ").strip()

        if opcao == "1":
            while True:
                diluicoes.append(ler_diluicao(len(diluicoes) + 1))
                print()
                if not confirmar("Calcular outra diluição?"):
                    break
            pausar()
        elif opcao == "2":
            mostrar_diluicoes(diluicoes)
            pausar()
        elif opcao == "3":
            if not diluicoes:
                aviso(" Não há diluições para limpar.")
            elif confirmar(" Apagar todas as diluições registradas?"):
                diluicoes.clear()
                print(cor(" As diluições foram apagadas.", VERDE))
            pausar()
        elif opcao == "0":
            return
        else:
            erro(" Opção inválida, revise as opções.")
            pausar()


# ----------------------------------------------------------------------------
# Menu
# ----------------------------------------------------------------------------
def menu(a, b, total, r2 = None):
    limpar_tela()
    caixa("TARIS - Calculadora de Percentual de Remoção" f" · Versão {VERSAO}")
    if a is None:
        print(f"\n Curva analítica ativa : " + cor("Não definida (Use a opção [3] ou a opção [4])", AMARELO))
    else:
        print(f"\n Curva analítica ativa : {equacao(a, b, r2)}")
    print(f"  Ensaios : {total}\n")
    print("  [1] Novo ensaio")
    print("  [2] Ver resumo")
    print("  [3] Inserir / Modificar a curva analítica")
    print("  [4] Construir curva a partir dos padrões")
    print("  [5] Condições instrumentais (HPLC)")
    print("  [6] Cálculo de diluição")
    print("  [7] Sobre")
    print("  [8] Exportar para o formato compatível com o Excel (Comma-Separated Values)")
    print("  [0] Sair do programa\n")
    return input("  Opção > ").strip()

def calcular_remocao():
    limpar_tela()
    caixa("TARIS - Calculadora de Percentual de Remoção" f" · Versão {VERSAO}")
    apresentacao()
    input("  Pressione a tecla [ENTER] para ir ao MENU")
    a = b = r2 = r2_comum = None # A curva é definida pela opção [3] do MENU
    padroes = None # pontos da curva, quando construída na opção [4]
    historico = []
    hplc = hplc_vazio() # condições do HPLC; não mudam ao trocar a curva
    diluicoes = []
    salvo = True  # False quando há ensaios ainda não exportados

    while True:
        opcao = menu(a, b, len(historico), r2)
        if opcao == "1":
            if a is None:
                erro(" Defina a curva analítica pela opção [3] ou pela opção [4] primeiro.")
                pausar()
                continue
            while True:
                anteriores = historico[-1]["params"] if historico else None
                historico.append(novo_ensaio(a, b, len(historico) + 1, anteriores))
                salvo = False
                print()
                if not confirmar(" Calcular outra amostra com esta curva?"):
                    break
        elif opcao == "2":
            limpar_tela()
            mostrar_resumo(historico, a, b, r2)
            pausar()
        elif opcao == "3":
            if not confirmar_troca_curva(a, b, r2, historico, salvo):
                continue
            resultado = ler_curva()
            if resultado is None:
                continue
            a, b, r2 = resultado
            r2_comum = None # Na opção [3] só se informa o ajustado
            padroes = None
            historico = []
            salvo = True
            print(cor(f"\n Curva registrada: {equacao(a, b, r2)}", VERDE))
            pausar()
        elif opcao == "4":
            if not confirmar_troca_curva(a, b, r2, historico, salvo):
                continue
            resultado = construir_curva()
            if resultado:
                a, b, r2, r2_comum, padroes = resultado
                historico = []
                salvo = True
                print(cor(f"\n Curva definida: {equacao(a, b, r2)}", VERDE))
                pausar()
        elif opcao == "5":
            menu_hplc(hplc)

        elif opcao == "6":
            menu_diluicao(diluicoes)
        elif opcao == "7":
            limpar_tela()
            apresentacao()
            caixa("TARIS - Calculadora de Percentual de Remoção",
                  f"Versão {VERSAO}",
                  "Autor: Erik Souza Pereira",
                  "Auxílio de programação: Claude by Anthropic (Sonnet 5.5)",
                  "Testadora: Débora Laíne de Siqueira",
                  "Início do desenvolvimento: 2026",
                  "Área: Química Analítica")
            pausar()
        elif opcao == "8":
            if exportar_csv(historico, a, b, hplc, r2, padroes, r2_comum, diluicoes):
                salvo = True
            pausar()
        elif opcao == "0":
            if not salvo:
                aviso(" Há ensaios que ainda não foram exportados. Eles serão perdidos ao sair.")
            if confirmar("Deseja mesmo sair?"):
                print("\n Programa em desligamento, boa sorte nas análises!")
                return
        else:
            erro(" Opção inválida, digite novamente.")
            pausar()


if __name__ == "__main__":
    if os.name == "nt":
        os.system("")  # habilita as cores no cmd do Windows
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    try:
        calcular_remocao()
        input("\n Pressione a tecla [ENTER] para SAIR")
    except (KeyboardInterrupt, EOFError):
        print("\n Sistema desligando...")


















