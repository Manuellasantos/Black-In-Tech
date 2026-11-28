"""
Análise de dados do App BiT: Hackathon Wongola 2026 + Censo 2022 (IBGE).

Gera:
  - src/data/insights.json  -> consumido pelas telas Dashboard e Insights ESG
  - docs/analise_dados.md   -> relatório da análise (método, qualidade, resultados, limitações)

Uso (na raiz do projeto):
    python3 scripts/processar_dados.py

Usa apenas a biblioteca padrão do Python.

Etapas:
  1. Carga e padronização
  2. Qualidade dos dados
  3. Perfil do pool de talentos (assinantes)
  4. Representatividade da amostra x Censo 2022
  5. Referência de diversidade (Censo 2022)
  6. Mobilidade e acesso ao trabalho
  7. Inclusão digital
  8. Atividade na rede
  9. Testes de associação
 10. Privacidade (k-anonimato)
 11. Insights, saída JSON e relatório
"""

from __future__ import annotations

import csv
import json
import math
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "SVG"
EXTERNOS = RAIZ / "dados_externos"
SAIDA_JSON = RAIZ / "src" / "data" / "insights.json"
SAIDA_RELATORIO = RAIZ / "docs" / "analise_dados.md"
SAIDA_DOWNLOADS = RAIZ / "public" / "dados"  # servido em /dados/... pelo Vite e pela Vercel
SAIDA_FONTES = RAIZ / "src" / "data" / "fontes.json"

LIMITE_DESLOCAMENTO_KM = 15  # acima disso o trajeto é tratado como barreira de acesso
Z95 = 1.96

# Clusters sem antena nem par origem-destino: coordenadas aproximadas, só para o mapa.
COORDENADAS_APROX = {
    "PALHOCA_BR101_SUL": (-27.705, -48.660),
    "SANTO_AMARO": (-27.688, -48.779),
    "GOV_CELSO_RAMOS": (-27.315, -48.559),
    "ANTONIO_CARLOS": (-27.518, -48.766),
}

NOMES_CLUSTER = {
    "AEROPORTO_HLZ": "Aeroporto",
    "ANTONIO_CARLOS": "Antônio Carlos",
    "BIGUACU_BR101_NORTE": "Biguaçu",
    "CAMPECHE": "Campeche",
    "CANASVIEIRAS": "Canasvieiras",
    "CBD_BEIRAMAR": "Beira-Mar",
    "CENTRO_HISTORICO": "Centro",
    "COQUEIROS": "Coqueiros",
    "ESTREITO_CAPOEIRAS": "Estreito/Capoeiras",
    "GOV_CELSO_RAMOS": "Gov. Celso Ramos",
    "INGLESES": "Ingleses",
    "JURERE": "Jurerê",
    "LAGOA_CONCEICAO": "Lagoa da Conceição",
    "NORTE_ILHA": "Norte da Ilha",
    "PALHOCA_BR101_SUL": "Palhoça BR-101 Sul",
    "PALHOCA_CENTRO": "Palhoça Centro",
    "PALHOCA_PEDRA_BRANCA": "Pedra Branca",
    "RESIDENCIAL_NORTE": "Residencial Norte",
    "SANTO_AMARO": "Santo Amaro",
    "SAO_JOSE_BARREIROS": "Barreiros",
    "SAO_JOSE_CENTRO": "São José Centro",
    "SAO_JOSE_KOBRASOL": "Kobrasol",
    "SAO_JOSE_ROCADO": "Roçado",
    "SC401_CORREDOR": "Corredor SC-401",
    "TRINDADE": "Trindade",
    "UFSC": "UFSC",
    "VIA_EXPRESSA_CORREDOR": "Via Expressa",
}

PERIODOS = ["MADRUGADA", "MANHA", "TARDE", "NOITE"]
NOMES_PERIODO = {"MADRUGADA": "Madrugada", "MANHA": "Manhã", "TARDE": "Tarde", "NOITE": "Noite"}
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


# ============================================================ utilitários

def sem_acento(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()


def ler_csv(caminho: Path) -> list[dict]:
    with open(caminho, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pct(parte: float, total: float, casas: int = 1) -> float:
    return round(100 * parte / total, casas) if total else 0.0


def fmt(valor: float, casas: int = 1) -> str:
    """Número no padrão pt-BR (1.234,5)."""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def wilson(sucessos: int, n: int) -> tuple[float, float]:
    """Intervalo de confiança de 95% (Wilson) para uma proporção, em %."""
    if n == 0:
        return (0.0, 0.0)
    p = sucessos / n
    den = 1 + Z95**2 / n
    centro = (p + Z95**2 / (2 * n)) / den
    margem = Z95 * math.sqrt(p * (1 - p) / n + Z95**2 / (4 * n**2)) / den
    return (round(100 * (centro - margem), 2), round(100 * (centro + margem), 2))


def qui_quadrado(linhas: list[str], colunas: list[str], pares: list[tuple[str, str]]) -> dict:
    """Qui-quadrado de independência + V de Cramér, sem dependências externas."""
    tabela = Counter(pares)
    n = len(pares)
    tot_l = Counter(a for a, _ in pares)
    tot_c = Counter(b for _, b in pares)
    chi2 = 0.0
    for l in linhas:
        for c in colunas:
            esperado = tot_l[l] * tot_c[c] / n
            if esperado:
                chi2 += (tabela[(l, c)] - esperado) ** 2 / esperado
    gl = (len(linhas) - 1) * (len(colunas) - 1)
    v = math.sqrt(chi2 / (n * (min(len(linhas), len(colunas)) - 1)))
    # p-valor aproximado (Wilson-Hilferty)
    zz = ((chi2 / gl) ** (1 / 3) - (1 - 2 / (9 * gl))) / math.sqrt(2 / (9 * gl))
    p_valor = 0.5 * math.erfc(zz / math.sqrt(2))
    if v < 0.05:
        leitura = "sem associação relevante"
    elif v < 0.15:
        leitura = "associação fraca"
    elif v < 0.30:
        leitura = "associação moderada"
    else:
        leitura = "associação forte"
    return {"qui2": round(chi2, 1), "gl": gl, "pValor": p_valor, "vCramer": round(v, 3), "leitura": leitura}


# ============================================================ 1. carga

def carregar() -> dict:
    assinantes = ler_csv(DADOS / "assinantes.csv")
    for a in assinantes:
        a["cluster"] = sem_acento(a["home_cluster"])
    antenas = ler_csv(DADOS / "antenas_flp.csv")
    for a in antenas:
        a["cluster"] = sem_acento(a["cluster"])
    od = ler_csv(DADOS / "tensor_od.csv")
    for r in od:
        r["origem"] = sem_acento(r["cluster_origem"])
        r["destino"] = sem_acento(r["cluster_destino"])
        r["n_viagens"] = int(r["n_viagens"])
        r["dist_media_km"] = float(r["dist_media_km"])
    return {
        "assinantes": assinantes,
        "antenas": antenas,
        "od": od,
        "concentracao": ler_csv(DADOS / "tensor_concentracao.csv"),
        "kanon": {r["parametro"]: r["valor"] for r in ler_csv(DADOS / "sumario_kanon.csv")},
        "censo": ler_csv(EXTERNOS / "ibge_censo2022_grande_florianopolis.csv"),
    }


# ============================================================ 2. qualidade

def qualidade(d: dict) -> dict:
    a = d["assinantes"]
    od = d["od"]
    municipio_do_cluster = {r["cluster"]: r["home_municipio"] for r in a}

    invalidas = [r for r in od if float(r["lat_origem"]) == 0 or float(r["lat_destino"]) == 0]
    for r in od:
        r["valida"] = r not in invalidas
        for lado, chave in (("origem", "municipio_origem"), ("destino", "municipio_destino")):
            if not r[chave]:
                r[chave] = municipio_do_cluster[r[lado]]
            r[chave] = r[chave].replace("Florianopolis", "Florianópolis")

    clusters_assinantes = {r["cluster"] for r in a}
    clusters_antenas = {r["cluster"] for r in d["antenas"]}
    clusters_od = {r["origem"] for r in od} | {r["destino"] for r in od}

    ids = [r["assinante_hash"] for r in a]
    return {
        "assinantesTotal": len(a),
        "assinantesDuplicados": len(ids) - len(set(ids)),
        "camposVazios": sum(1 for r in a for v in r.values() if v == ""),
        "paresOd": len(od),
        "paresOdSemCoordenada": len(invalidas),
        "viagensSemCoordenada": sum(r["n_viagens"] for r in invalidas),
        "clustersSemAntena": sorted(NOMES_CLUSTER[c] for c in clusters_assinantes - clusters_antenas),
        "clustersSemOd": sorted(NOMES_CLUSTER[c] for c in clusters_assinantes - clusters_od),
        "percentisDistanciaIguais": all(
            r["dist_p25_km"] == r["dist_p75_km"] for r in ler_csv(DADOS / "tensor_tempo_deslocamento.csv")
        ),
        "geojsonDescartado": "Os GeoJSON geoportal_* são de São Paulo (IBGE 3550308), não da Grande Florianópolis.",
    }


# ============================================================ 3. perfil do pool

def perfil_pool(d: dict) -> dict:
    a = d["assinantes"]
    n = len(a)
    renda = Counter(r["income_cluster"] for r in a)
    idade = Counter(r["age_group"] for r in a)
    mobilidade = Counter(r["mobility_pattern"] for r in a)
    municipio = Counter(r["home_municipio"] for r in a)
    cluster = Counter(r["cluster"] for r in a)
    cd = renda["C"] + renda["D"]
    fora = n - municipio["Florianópolis"]
    return {
        "n": n,
        "renda": renda,
        "idade": idade,
        "mobilidade": mobilidade,
        "municipio": municipio,
        "cluster": cluster,
        "cd": cd,
        "pctCD": pct(cd, n),
        "icCD": wilson(cd, n),
        "fora": fora,
        "pctFora": pct(fora, n),
        "icFora": wilson(fora, n),
    }


# ============================================================ 4 e 5. censo

def censo(d: dict, pool: dict) -> dict:
    linhas = d["censo"]
    for r in linhas:
        for k in ("populacao", "homens", "mulheres", "branca", "preta", "parda", "indigena", "amarela"):
            r[k] = int(r[k])
    pop_total = sum(r["populacao"] for r in linhas)
    soma = lambda k: sum(r[k] for r in linhas)  # noqa: E731

    representatividade = []
    for r in linhas:
        n_amostra = pool["municipio"][r["municipio"]]
        pct_amostra = pct(n_amostra, pool["n"])
        pct_pop = pct(r["populacao"], pop_total)
        representatividade.append(
            {
                "municipio": r["municipio"],
                "talentos": n_amostra,
                "percentual": pct_amostra,
                "pctPopulacao": pct_pop,
                "razao": round(pct_amostra / pct_pop, 2),
                "cobertura": pct(n_amostra, r["populacao"]),
                "pctNegros": pct(r["preta"] + r["parda"], r["populacao"]),
            }
        )

    # Estimativa por pós-estratificação: aplica a composição de cada município
    # (Censo) ao número de talentos que moram nele. Supõe que o pool de cada
    # município tem a mesma composição da população do município.
    def esperado(campo_ou_func) -> float:
        total = 0.0
        for r in linhas:
            valor = campo_ou_func(r) if callable(campo_ou_func) else r[campo_ou_func]
            total += pool["municipio"][r["municipio"]] * valor / r["populacao"]
        return total

    negros_esperados = esperado(lambda r: r["preta"] + r["parda"])
    mulheres_esperadas = esperado("mulheres")
    indigenas_esperados = esperado("indigena")

    return {
        "populacao": pop_total,
        "pctCobertura": pct(pool["n"], pop_total),
        "representatividade": representatividade,
        "referencia": [
            {"grupo": "Mulheres", "percentual": pct(soma("mulheres"), pop_total)},
            {"grupo": "Pessoas negras", "percentual": pct(soma("preta") + soma("parda"), pop_total)},
            {"grupo": "Pardas", "percentual": pct(soma("parda"), pop_total)},
            {"grupo": "Pretas", "percentual": pct(soma("preta"), pop_total)},
            {"grupo": "Indígenas", "percentual": pct(soma("indigena"), pop_total, 2)},
        ],
        "pctNegros": pct(soma("preta") + soma("parda"), pop_total),
        "pctMulheres": pct(soma("mulheres"), pop_total),
        "estimativaPool": {
            "negros": round(negros_esperados),
            "pctNegros": pct(negros_esperados, pool["n"]),
            "mulheres": round(mulheres_esperadas),
            "pctMulheres": pct(mulheres_esperadas, pool["n"]),
            "indigenas": round(indigenas_esperados),
        },
    }


# ============================================================ 6. mobilidade

def mobilidade(d: dict, pool: dict) -> dict:
    od = d["od"]
    validas = [r for r in od if r["valida"]]
    viagens_total = sum(r["n_viagens"] for r in od)
    viagens_validas = sum(r["n_viagens"] for r in validas)
    dist_media = sum(r["n_viagens"] * r["dist_media_km"] for r in validas) / viagens_validas
    intermunicipais = sum(r["n_viagens"] for r in od if r["municipio_origem"] != r["municipio_destino"])
    longas = sum(r["n_viagens"] for r in validas if r["dist_media_km"] > LIMITE_DESLOCAMENTO_KM)

    faixas = [("Até 5 km", 0, 5), ("5–10 km", 5, 10), ("10–20 km", 10, 20), ("20–30 km", 20, 30), ("Mais de 30 km", 30, 1e9)]
    distribuicao = []
    for nome, lo, hi in faixas:
        v = sum(r["n_viagens"] for r in validas if lo <= r["dist_media_km"] < hi)
        distribuicao.append({"faixa": nome, "viagens": v, "percentual": pct(v, viagens_validas)})

    # Distância média dos trajetos que SAEM de cada região (ponderada por viagens)
    acc = defaultdict(lambda: [0, 0.0])
    for r in validas:
        acc[r["origem"]][0] += r["n_viagens"]
        acc[r["origem"]][1] += r["n_viagens"] * r["dist_media_km"]
    dist_origem = {c: v[1] / v[0] for c, v in acc.items()}

    # Talentos que moram em regiões cujo trajeto médio passa do limite
    distantes = [c for c, km in dist_origem.items() if km > LIMITE_DESLOCAMENTO_KM]
    a = d["assinantes"]
    n_dist = sum(1 for r in a if r["cluster"] in distantes)
    n_dist_cd = sum(1 for r in a if r["cluster"] in distantes and r["income_cluster"] in ("C", "D"))

    chegadas = Counter()
    for r in od:
        chegadas[r["destino"]] += r["n_viagens"]
    polos = [
        {"cluster": NOMES_CLUSTER[c], "viagens": v, "percentual": pct(v, viagens_total)}
        for c, v in chegadas.most_common(5)
    ]
    rotas = [
        {
            "origem": NOMES_CLUSTER[r["origem"]],
            "destino": NOMES_CLUSTER[r["destino"]],
            "viagens": r["n_viagens"],
            "distKm": round(r["dist_media_km"], 1),
        }
        for r in sorted(validas, key=lambda r: r["n_viagens"], reverse=True)[:6]
    ]
    mais_longe = max(dist_origem, key=dist_origem.get)
    return {
        "viagens": viagens_total,
        "distMediaKm": round(dist_media, 1),
        "pctIntermunicipais": pct(intermunicipais, viagens_total),
        "pctLongas": pct(longas, viagens_validas),
        "distribuicao": distribuicao,
        "distOrigem": dist_origem,
        "regioesDistantes": sorted(NOMES_CLUSTER[c] for c in distantes),
        "talentosDistantes": n_dist,
        "pctTalentosDistantes": pct(n_dist, pool["n"]),
        "pctCDentreDistantes": pct(n_dist_cd, n_dist),
        "polos": polos,
        "rotas": rotas,
        "maisLonge": {"nome": NOMES_CLUSTER[mais_longe], "km": round(dist_origem[mais_longe], 1)},
    }


# ============================================================ 7. inclusão digital

def inclusao_digital(d: dict) -> dict:
    a = d["assinantes"]
    grupos = {"A/B": ("A", "B"), "C/D": ("C", "D")}
    resultado = {}
    for nome, classes in grupos.items():
        sub = [r for r in a if r["income_cluster"] in classes]
        sem = sum(1 for r in sub if r["flag_flagship"] == "0")
        resultado[nome] = {"n": len(sub), "pctSemPremium": pct(sem, len(sub)), "ic": wilson(sem, len(sub))}
    return resultado


# ============================================================ 8. atividade na rede

def atividade(d: dict) -> dict:
    conc = d["concentracao"]
    por_dia = defaultdict(int)
    por_periodo = defaultdict(int)
    for r in conc:
        por_dia[r["day_date"]] += int(r["n_usuarios"])
        por_periodo[r["periodo"]] += int(r["n_usuarios"])
    dias = sorted(por_dia)
    util = [por_dia[x] for x in dias if date.fromisoformat(x).weekday() < 5]
    fds = [por_dia[x] for x in dias if date.fromisoformat(x).weekday() >= 5]
    media_util = sum(util) / len(util)
    media_fds = sum(fds) / len(fds)
    total_periodo = sum(por_periodo.values())
    return {
        "inicio": dias[0],
        "fim": dias[-1],
        "dias": len(dias),
        "diaria": [{"dia": f"{int(x[8:10]):02d}/{MESES[int(x[5:7]) - 1]}", "usuarios": por_dia[x]} for x in dias],
        "variacaoFimDeSemana": round(100 * (media_fds / media_util - 1), 1),
        "periodo": [{"periodo": NOMES_PERIODO[p], "percentual": pct(por_periodo[p], total_periodo)} for p in PERIODOS],
        "dropPct": round(100 * sum(float(r["drop_pct_medio"]) for r in conc) / len(conc), 2),
    }


# ============================================================ 9. associações

def associacoes(d: dict) -> list[dict]:
    a = d["assinantes"]
    testes = [
        ("Renda × aparelho premium", "income_cluster", "flag_flagship"),
        ("Renda × região de moradia", "income_cluster", "cluster"),
        ("Renda × padrão de mobilidade", "income_cluster", "mobility_pattern"),
        ("Idade × padrão de mobilidade", "age_group", "mobility_pattern"),
        ("Idade × renda", "age_group", "income_cluster"),
    ]
    saida = []
    for nome, x, y in testes:
        lx = sorted({r[x] for r in a})
        ly = sorted({r[y] for r in a})
        res = qui_quadrado(lx, ly, [(r[x], r[y]) for r in a])
        saida.append({"teste": nome, **res})
    return saida


# ============================================================ 10. mapa

def mapa(d: dict, pool: dict, mob: dict) -> list[dict]:
    coords = defaultdict(list)
    for a in d["antenas"]:
        coords[a["cluster"]].append((float(a["lat"]), float(a["lon"])))
    centroides = {c: (sum(p[0] for p in v) / len(v), sum(p[1] for p in v) / len(v)) for c, v in coords.items()}
    for r in d["od"]:
        if r["valida"]:
            centroides.setdefault(r["origem"], (float(r["lat_origem"]), float(r["lon_origem"])))
            centroides.setdefault(r["destino"], (float(r["lat_destino"]), float(r["lon_destino"])))
    for c, v in COORDENADAS_APROX.items():
        centroides.setdefault(c, v)

    cd = Counter(r["cluster"] for r in d["assinantes"] if r["income_cluster"] in ("C", "D"))
    municipio_do_cluster = {r["cluster"]: r["home_municipio"] for r in d["assinantes"]}
    saida = []
    for c, n in pool["cluster"].most_common():
        lat, lon = centroides[c]
        km = mob["distOrigem"].get(c)
        saida.append(
            {
                "id": c,
                "nome": NOMES_CLUSTER[c],
                "municipio": municipio_do_cluster[c],
                "lat": round(lat, 5),
                "lon": round(lon, 5),
                "talentos": n,
                "percentual": pct(n, pool["n"]),
                "pctRendaCD": pct(cd[c], n),
                "distMediaKm": round(km, 1) if km is not None else None,
                "coordenadaAproximada": c in COORDENADAS_APROX,
            }
        )
    return saida


# ============================================================ 11. insights

def gerar_insights(pool, cen, mob, dig, ativ) -> list[dict]:
    rep = {r["municipio"]: r for r in cen["representatividade"]}
    flp = rep["Florianópolis"]
    rota = mob["rotas"][0]
    return [
        {
            "tipo": "Censo 2022",
            "texto": f"{fmt(cen['pctNegros'])}% da população da Grande Florianópolis é negra (preta ou parda). "
            "Esse é o patamar mínimo de referência para a meta de contratação.",
        },
        {
            "tipo": "Estimativa",
            "texto": f"Pela composição de cada município, o pool deve ter cerca de "
            f"{fmt(cen['estimativaPool']['negros'] / 1000, 0)} mil talentos negros "
            f"({fmt(cen['estimativaPool']['pctNegros'])}%).",
        },
        {
            "tipo": "Observado",
            "texto": f"{fmt(pool['pctCD'])}% dos talentos são das classes C e D "
            f"(IC 95%: {fmt(pool['icCD'][0])}–{fmt(pool['icCD'][1])}%). Auxílio-transporte amplia o alcance.",
        },
        {
            "tipo": "Estimativa",
            "texto": f"{fmt(mob['talentosDistantes'] / 1000, 0)} mil talentos ({fmt(mob['pctTalentosDistantes'])}%) "
            f"moram em regiões com trajeto médio acima de {LIMITE_DESLOCAMENTO_KM} km. Vagas híbridas reduzem essa barreira.",
        },
        {
            "tipo": "Observado",
            "texto": f"{fmt(dig['C/D']['pctSemPremium'])}% dos talentos C/D não têm aparelho topo de linha "
            f"(contra {fmt(dig['A/B']['pctSemPremium'])}% nas classes A/B). O processo seletivo precisa rodar bem "
            "em celulares simples.",
        },
        {
            "tipo": "Observado",
            "texto": f"Quem sai de {mob['maisLonge']['nome']} percorre em média {fmt(mob['maisLonge']['km'])} km por "
            f"trajeto; a rota mais usada é {rota['origem']} → {rota['destino']} ({fmt(rota['viagens'], 0)} viagens).",
        },
        {
            "tipo": "Limitação",
            "texto": f"A amostra sobre-representa Florianópolis ({fmt(flp['percentual'])}% dos talentos contra "
            f"{fmt(flp['pctPopulacao'])}% da população). Compare regiões com cautela.",
        },
    ]


# ============================================================ relatório

def relatorio(q, pool, cen, mob, dig, ativ, assoc, kanon) -> str:
    L = []
    w = L.append
    w("# Análise de dados: App BiT")
    w("")
    w("> Documento gerado por `scripts/processar_dados.py`. Não edite à mão: rode o script de novo.")
    w("")
    w("## 1. Objetivo")
    w("")
    w("Entender onde estão os talentos da Grande Florianópolis, qual o perfil socioeconômico deles e que "
      "barreiras de acesso ao trabalho enfrentam, para apoiar metas de diversidade e ESG das empresas no App BiT.")
    w("")
    w("## 2. Fontes")
    w("")
    w("| Fonte | Conteúdo | Uso |")
    w("|---|---|---|")
    w(f"| `SVG/assinantes.csv` | {fmt(pool['n'], 0)} assinantes anonimizados: região, renda, idade, mobilidade | Pool de talentos |")
    w(f"| `SVG/antenas_flp.csv` | {len(set(r['ecgi'] for r in ler_csv(DADOS / 'antenas_flp.csv')))} antenas com coordenadas | Posição das regiões no mapa |")
    w(f"| `SVG/tensor_od.csv` | {q['paresOd']} pares origem-destino entre regiões | Deslocamento |")
    w(f"| `SVG/tensor_concentracao.csv` | Usuários por antena, dia e período ({ativ['inicio']} a {ativ['fim']}) | Atividade na rede |")
    w("| `SVG/sumario_kanon.csv` | Resumo do k-anonimato | Governança de dados |")
    w("| `dados_externos/ibge_censo2022_grande_florianopolis.csv` | Censo 2022: população por sexo e cor ou raça | Referência de diversidade |")
    w("")
    w("Os dados do hackathon **não têm** gênero, raça, deficiência nem orientação sexual. A diversidade vem do Censo 2022, como referência da população, e não como medida do pool.")
    w("")
    w("## 3. Qualidade dos dados")
    w("")
    w(f"- Assinantes duplicados: {q['assinantesDuplicados']}. Campos vazios: {q['camposVazios']}.")
    w(f"- {q['paresOdSemCoordenada']} dos {q['paresOd']} pares origem-destino (todos com a região Roçado) vieram sem "
      f"município, com coordenada 0 e distância 0 ({fmt(q['viagensSemCoordenada'], 0)} viagens). Ficam fora das métricas de distância; o município foi completado pelos assinantes.")
    w(f"- Regiões sem antena: {', '.join(q['clustersSemAntena'])}. No mapa usam coordenada aproximada.")
    w(f"- Regiões sem nenhum par origem-destino: {', '.join(q['clustersSemOd'])}.")
    if q["percentisDistanciaIguais"]:
        w("- Em `tensor_tempo_deslocamento.csv` os percentis 25 e 75 são iguais à média: o arquivo não traz a dispersão real das distâncias.")
    w(f"- {q['geojsonDescartado']}")
    w("")
    w("## 4. Perfil do pool de talentos")
    w("")
    w("| Indicador | Valor | IC 95% |")
    w("|---|---|---|")
    w(f"| Classes C e D | {fmt(pool['pctCD'])}% | {fmt(pool['icCD'][0])}–{fmt(pool['icCD'][1])}% |")
    w(f"| Moram fora de Florianópolis | {fmt(pool['pctFora'])}% | {fmt(pool['icFora'][0])}–{fmt(pool['icFora'][1])}% |")
    for c in ("A", "B", "C", "D"):
        w(f"| Classe {c} | {fmt(pct(pool['renda'][c], pool['n']))}% | |")
    w("")
    w("Faixa etária: " + ", ".join(f"{f} {fmt(pct(pool['idade'][f], pool['n']))}%" for f in sorted(pool["idade"])) + ".")
    w("")
    w("## 5. Representatividade da amostra")
    w("")
    w(f"Os {fmt(pool['n'], 0)} assinantes equivalem a {fmt(cen['pctCobertura'])}% da população dos 7 municípios "
      f"({fmt(cen['populacao'], 0)} pessoas no Censo 2022).")
    w("")
    w("| Município | % dos talentos | % da população | Razão | Cobertura |")
    w("|---|---|---|---|---|")
    for r in cen["representatividade"]:
        w(f"| {r['municipio']} | {fmt(r['percentual'])}% | {fmt(r['pctPopulacao'])}% | {fmt(r['razao'], 2)} | {fmt(r['cobertura'])}% |")
    w("")
    w("Razão acima de 1 indica município sobre-representado na amostra. Florianópolis aparece bem acima do seu peso "
      "populacional e Palhoça e Biguaçu abaixo. Totais regionais tendem a refletir mais a capital.")
    w("")
    w("## 6. Referência de diversidade (Censo 2022)")
    w("")
    w("| Grupo | % da população |")
    w("|---|---|")
    for r in cen["referencia"]:
        w(f"| {r['grupo']} | {fmt(r['percentual'], 2 if r['grupo'] == 'Indígenas' else 1)}% |")
    w("")
    est = cen["estimativaPool"]
    w(f"**Estimativa para o pool (pós-estratificação por município):** cerca de {fmt(est['negros'], 0)} talentos negros "
      f"({fmt(est['pctNegros'])}%) e {fmt(est['mulheres'], 0)} mulheres ({fmt(est['pctMulheres'])}%). A estimativa supõe que, "
      "dentro de cada município, o pool tem a mesma composição da população. Como a base de assinantes não tem raça nem "
      "sexo, esse número não pode ser validado e deve ser tratado como ordem de grandeza.")
    w("")
    w("## 7. Mobilidade e acesso ao trabalho")
    w("")
    w(f"- {fmt(mob['viagens'], 0)} viagens entre regiões. Distância média por trajeto: **{fmt(mob['distMediaKm'])} km**.")
    w(f"- {fmt(mob['pctLongas'])}% das viagens passam de {LIMITE_DESLOCAMENTO_KM} km e {fmt(mob['pctIntermunicipais'])}% cruzam municípios.")
    w(f"- **{fmt(mob['talentosDistantes'], 0)} talentos ({fmt(mob['pctTalentosDistantes'])}%)** moram em regiões cujo trajeto médio passa de "
      f"{LIMITE_DESLOCAMENTO_KM} km: {', '.join(mob['regioesDistantes'])}. Desses, {fmt(mob['pctCDentreDistantes'])}% são das classes C e D.")
    w(f"- Região com trajeto mais longo: {mob['maisLonge']['nome']} ({fmt(mob['maisLonge']['km'])} km).")
    w("")
    w("| Faixa de distância | Viagens | % |")
    w("|---|---|---|")
    for r in mob["distribuicao"]:
        w(f"| {r['faixa']} | {fmt(r['viagens'], 0)} | {fmt(r['percentual'])}% |")
    w("")
    w("Polos que mais recebem viagens: " + ", ".join(f"{p['cluster']} ({fmt(p['percentual'])}%)" for p in mob["polos"]) + ".")
    w("")
    w("## 8. Inclusão digital")
    w("")
    w("| Grupo | Sem aparelho topo de linha | IC 95% |")
    w("|---|---|---|")
    for g, v in dig.items():
        w(f"| Classes {g} | {fmt(v['pctSemPremium'])}% | {fmt(v['ic'][0])}–{fmt(v['ic'][1])}% |")
    w("")
    w("Usamos `flag_flagship` como indicador de aparelho topo de linha. A diferença entre os grupos é grande e "
      "consistente com a renda, o que também ajuda a validar a variável de renda.")
    w("")
    w("## 9. Atividade na rede")
    w("")
    w(f"- Período: {ativ['inicio']} a {ativ['fim']} ({ativ['dias']} dias).")
    w(f"- Fim de semana tem {fmt(abs(ativ['variacaoFimDeSemana']))}% {'menos' if ativ['variacaoFimDeSemana'] < 0 else 'mais'} usuários que dia útil.")
    w("- Distribuição por período: " + ", ".join(f"{p['periodo']} {fmt(p['percentual'])}%" for p in ativ["periodo"]) + ".")
    w(f"- Taxa média de queda de conexão: {fmt(ativ['dropPct'], 2)}%.")
    w("")
    w("## 10. Testes de associação")
    w("")
    w("Qui-quadrado de independência com V de Cramér (0 = nenhuma associação, 1 = associação total). Com 200 mil "
      "registros quase tudo dá p-valor baixo, por isso a leitura é feita pelo V.")
    w("")
    w("| Teste | χ² | gl | V de Cramér | Leitura |")
    w("|---|---|---|---|---|")
    for t in assoc:
        w(f"| {t['teste']} | {fmt(t['qui2'], 1)} | {t['gl']} | {fmt(t['vCramer'], 3)} | {t['leitura']} |")
    w("")
    w("Só renda × aparelho premium tem associação relevante. Renda, idade e mobilidade são praticamente independentes "
      "entre si e da região de moradia, o que é pouco realista e sugere uma base sintética ou balanceada. Por isso o "
      "painel **não** compara renda entre regiões.")
    w("")
    w("## 11. Privacidade")
    w("")
    w(f"K usado: {kanon['K_usado']}. Pares origem-destino k-anônimos: {kanon['pares_k_anonimos']} de {kanon['total_pares_od']} "
      f"({kanon['pct_cobertura']}). Recomendação para produção: K = 5.")
    w("")
    w("## 12. Limitações")
    w("")
    w("- Assinantes de telefonia não são candidatos: o pool é uma aproximação da população economicamente ativa.")
    w("- As estimativas de diversidade vêm do Censo, não de autodeclaração dos talentos.")
    w("- O período observado é de 15 dias (março de 2026), sem sazonalidade.")
    w("- Distâncias são entre centros de região, não de porta a porta, e não consideram tempo de viagem.")
    w("")
    w("## 13. Como reproduzir")
    w("")
    w("```bash")
    w("python3 scripts/processar_dados.py")
    w("```")
    w("")
    return "\n".join(L)


# ============================================================ 12. exportação para download

def escrever_csv(nome: str, colunas: list[str], linhas: list[list]) -> dict:
    """CSV em UTF-8 com BOM (acentos abrem certo no Excel), separador vírgula, decimal ponto."""
    caminho = SAIDA_DOWNLOADS / nome
    with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(colunas)
        w.writerows(linhas)
    return {"arquivo": nome, "linhas": len(linhas), "colunas": colunas}


def exportar(d, pool, cen, dig, assoc, regioes) -> dict:
    """
    Gera os dados tratados para download. Só sai dado agregado:
    nenhuma linha individual de assinante é exportada.
    """
    import zipfile

    SAIDA_DOWNLOADS.mkdir(parents=True, exist_ok=True)
    for antigo in SAIDA_DOWNLOADS.iterdir():
        antigo.unlink()

    arquivos = []

    def registrar(meta: dict, titulo: str, descricao: str, origem: str) -> None:
        meta.update({"titulo": titulo, "descricao": descricao, "origem": origem})
        arquivos.append(meta)

    # 1. Talentos por região
    registrar(
        escrever_csv(
            "talentos_por_regiao.csv",
            ["regiao_id", "regiao", "municipio", "lat", "lon", "talentos", "pct_talentos",
             "pct_renda_cd", "dist_media_trajeto_km", "coordenada_aproximada"],
            [[r["id"], r["nome"], r["municipio"], r["lat"], r["lon"], r["talentos"], r["percentual"],
              r["pctRendaCD"], "" if r["distMediaKm"] is None else r["distMediaKm"],
              int(r["coordenadaAproximada"])] for r in regioes],
        ),
        "Talentos por região",
        "Quantidade de talentos, participação das classes C e D e distância média do trajeto em cada uma das 27 regiões.",
        "Hackathon",
    )

    # 2. Municípios x Censo
    censo_mun = {r["municipio"]: r for r in d["censo"]}
    registrar(
        escrever_csv(
            "talentos_por_municipio.csv",
            ["municipio", "codigo_ibge", "talentos", "pct_talentos", "populacao_censo2022",
             "pct_populacao", "razao_representatividade", "cobertura_pct", "pct_negros_censo2022"],
            [[r["municipio"], censo_mun[r["municipio"]]["codigo_ibge"], r["talentos"], r["percentual"],
              censo_mun[r["municipio"]]["populacao"], r["pctPopulacao"], r["razao"], r["cobertura"],
              r["pctNegros"]] for r in cen["representatividade"]],
        ),
        "Talentos por município x Censo 2022",
        "Comparação entre a amostra de talentos e a população de cada município, com a razão de representatividade.",
        "Hackathon + IBGE",
    )

    # 3. Perfil agregado dos talentos
    n = pool["n"]
    linhas = []
    for c in ("A", "B", "C", "D"):
        linhas.append(["renda", f"Classe {c}", pool["renda"][c], pct(pool["renda"][c], n), "", ""])
    for f in sorted(pool["idade"]):
        linhas.append(["faixa_etaria", f, pool["idade"][f], pct(pool["idade"][f], n), "", ""])
    for m in ("BAIXA", "MODERADA", "INTENSA"):
        linhas.append(["mobilidade", m.capitalize(), pool["mobilidade"][m], pct(pool["mobilidade"][m], n), "", ""])
    for g, v in dig.items():
        linhas.append(["sem_aparelho_premium", f"Classes {g}", v["n"], v["pctSemPremium"], v["ic"][0], v["ic"][1]])
    registrar(
        escrever_csv("perfil_talentos.csv",
                     ["dimensao", "categoria", "talentos", "percentual", "ic95_inferior", "ic95_superior"], linhas),
        "Perfil dos talentos",
        "Distribuição por renda, faixa etária e mobilidade, e acesso a aparelho topo de linha com intervalo de confiança.",
        "Hackathon",
    )

    # 4. Origem-destino tratada
    od = sorted(d["od"], key=lambda r: r["n_viagens"], reverse=True)
    registrar(
        escrever_csv(
            "origem_destino.csv",
            ["regiao_origem", "municipio_origem", "regiao_destino", "municipio_destino", "intermunicipal",
             "n_usuarios", "n_viagens", "dist_media_km", "coordenada_valida"],
            [[NOMES_CLUSTER[r["origem"]], r["municipio_origem"], NOMES_CLUSTER[r["destino"]], r["municipio_destino"],
              int(r["municipio_origem"] != r["municipio_destino"]), int(r["n_usuarios"]), r["n_viagens"],
              r["dist_media_km"] if r["valida"] else "", int(r["valida"])] for r in od],
        ),
        "Matriz origem-destino",
        "Viagens entre regiões com nomes legíveis e municípios completados. Pares sem coordenada ficam sem distância.",
        "Hackathon",
    )

    # 5. Atividade na rede por dia e período
    acc = defaultdict(lambda: [0, 0])
    for r in d["concentracao"]:
        chave = (r["day_date"], r["periodo"])
        acc[chave][0] += int(r["n_usuarios"])
        acc[chave][1] += int(r["n_sessoes"])
    dias_semana = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]
    registrar(
        escrever_csv(
            "atividade_rede.csv",
            ["data", "dia_semana", "periodo", "usuarios", "sessoes"],
            [[dia, dias_semana[date.fromisoformat(dia).weekday()], NOMES_PERIODO[p], v[0], v[1]]
             for (dia, p), v in sorted(acc.items(), key=lambda x: (x[0][0], PERIODOS.index(x[0][1])))],
        ),
        "Atividade na rede",
        "Usuários e sessões somados em todas as antenas, por dia e período (março de 2026).",
        "Hackathon",
    )

    # 6. Censo 2022
    cols = ["codigo_ibge", "municipio", "populacao", "homens", "mulheres", "branca", "preta", "parda", "indigena", "amarela"]
    registrar(
        escrever_csv("censo2022_grande_florianopolis.csv", cols, [[r[c] for c in cols] for r in d["censo"]]),
        "Censo 2022: sexo e cor ou raça",
        "População residente dos 7 municípios por sexo e cor ou raça (IBGE, tabelas SIDRA 4709, 9514 e 9605).",
        "IBGE",
    )

    # 7. Testes estatísticos
    registrar(
        escrever_csv(
            "testes_associacao.csv",
            ["teste", "qui_quadrado", "graus_liberdade", "v_cramer", "leitura"],
            [[t["teste"], t["qui2"], t["gl"], t["vCramer"], t["leitura"]] for t in assoc],
        ),
        "Testes de associação",
        "Qui-quadrado e V de Cramér entre renda, idade, mobilidade, região e aparelho.",
        "Hackathon",
    )

    # 8. Relatório
    (SAIDA_DOWNLOADS / "relatorio_analise.md").write_text(SAIDA_RELATORIO.read_text(encoding="utf-8"), encoding="utf-8")
    arquivos.append({
        "arquivo": "relatorio_analise.md", "linhas": None, "colunas": [],
        "titulo": "Relatório da análise",
        "descricao": "Método, qualidade dos dados, resultados, estimativas e limitações.",
        "origem": "Análise",
    })

    for a in arquivos:
        a["tamanhoBytes"] = (SAIDA_DOWNLOADS / a["arquivo"]).stat().st_size

    # Pacote com tudo
    pacote = "dados_tratados_app_bit.zip"
    with zipfile.ZipFile(SAIDA_DOWNLOADS / pacote, "w", zipfile.ZIP_DEFLATED) as z:
        for a in arquivos:
            z.write(SAIDA_DOWNLOADS / a["arquivo"], a["arquivo"])

    return {
        "pacote": {"arquivo": pacote, "tamanhoBytes": (SAIDA_DOWNLOADS / pacote).stat().st_size},
        "formato": "CSV em UTF-8, separador vírgula e decimal com ponto",
        "arquivos": arquivos,
    }


# ============================================================ main

def main() -> None:
    d = carregar()
    q = qualidade(d)
    pool = perfil_pool(d)
    cen = censo(d, pool)
    mob = mobilidade(d, pool)
    dig = inclusao_digital(d)
    ativ = atividade(d)
    assoc = associacoes(d)
    kanon = d["kanon"]

    resultado = {
        "fonte": {
            "descricao": "Dados anonimizados do Hackathon Wongola 2026 e Censo 2022 (IBGE)",
            "periodo": f"{ativ['inicio']} a {ativ['fim']}",
        },
        "resumo": {
            "talentos": pool["n"],
            "municipios": len(pool["municipio"]),
            "regioes": len(pool["cluster"]),
            "pctRendaCD": pool["pctCD"],
            "pctForaCapital": pool["pctFora"],
            "distMediaKm": mob["distMediaKm"],
            "viagens": mob["viagens"],
            "pctViagensIntermunicipais": mob["pctIntermunicipais"],
            "pctViagensLongas": mob["pctLongas"],
            "talentosDistantes": mob["talentosDistantes"],
            "pctTalentosDistantes": mob["pctTalentosDistantes"],
            "limiteKm": LIMITE_DESLOCAMENTO_KM,
            "pctNegrosRegiao": cen["pctNegros"],
            "pctMulheresRegiao": cen["pctMulheres"],
            "pctCDSemPremium": dig["C/D"]["pctSemPremium"],
        },
        "renda": [
            {"classe": f"Classe {c}", "talentos": pool["renda"][c], "percentual": pct(pool["renda"][c], pool["n"])}
            for c in ("A", "B", "C", "D")
        ],
        "municipios": cen["representatividade"],
        "diversidadeReferencia": cen["referencia"],
        "estimativaPool": cen["estimativaPool"],
        "distanciaDeslocamento": mob["distribuicao"],
        "principaisRotas": mob["rotas"],
        "polos": mob["polos"],
        "qualidade": {
            "paresOdSemCoordenada": q["paresOdSemCoordenada"],
            "viagensSemCoordenada": q["viagensSemCoordenada"],
        },
        "privacidade": {
            "k": int(kanon["K_usado"]),
            "paresTotal": int(kanon["total_pares_od"]),
            "paresAnonimos": int(kanon["pares_k_anonimos"]),
            "cobertura": float(kanon["pct_cobertura"].rstrip("%")),
            "kRecomendado": 5,
        },
        "mapa": mapa(d, pool, mob),
        "insights": gerar_insights(pool, cen, mob, dig, ativ),
    }

    SAIDA_JSON.parent.mkdir(parents=True, exist_ok=True)
    SAIDA_JSON.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    SAIDA_RELATORIO.parent.mkdir(parents=True, exist_ok=True)
    SAIDA_RELATORIO.write_text(relatorio(q, pool, cen, mob, dig, ativ, assoc, kanon), encoding="utf-8")

    fontes = exportar(d, pool, cen, dig, assoc, resultado["mapa"])
    SAIDA_FONTES.write_text(json.dumps(fontes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Gerado {SAIDA_JSON.relative_to(RAIZ)} e {SAIDA_RELATORIO.relative_to(RAIZ)}")
    print(f"Gerados {len(fontes['arquivos'])} arquivos para download em {SAIDA_DOWNLOADS.relative_to(RAIZ)}")
    print(json.dumps(resultado["resumo"], ensure_ascii=False, indent=2))
    for t in assoc:
        print(f"  {t['teste']}: V={t['vCramer']} ({t['leitura']})")
    for i in resultado["insights"]:
        print(f"- [{i['tipo']}] {i['texto']}")


if __name__ == "__main__":
    main()
