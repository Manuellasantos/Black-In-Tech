# Análise de dados: App BiT

> Documento gerado por `scripts/processar_dados.py`. Não edite à mão: rode o script de novo.

## 1. Objetivo

Entender onde estão os talentos da Grande Florianópolis, qual o perfil socioeconômico deles e que barreiras de acesso ao trabalho enfrentam, para apoiar metas de diversidade e ESG das empresas no App BiT.

## 2. Fontes

| Fonte | Conteúdo | Uso |
|---|---|---|
| `SVG/assinantes.csv` | 200.000 assinantes anonimizados: região, renda, idade, mobilidade | Pool de talentos |
| `SVG/antenas_flp.csv` | 132 antenas com coordenadas | Posição das regiões no mapa |
| `SVG/tensor_od.csv` | 506 pares origem-destino entre regiões | Deslocamento |
| `SVG/tensor_concentracao.csv` | Usuários por antena, dia e período (2026-03-01 a 2026-03-15) | Atividade na rede |
| `SVG/sumario_kanon.csv` | Resumo do k-anonimato | Governança de dados |
| `dados_externos/ibge_censo2022_grande_florianopolis.csv` | Censo 2022: população por sexo e cor ou raça | Referência de diversidade |

Os dados do hackathon **não têm** gênero, raça, deficiência nem orientação sexual. A diversidade vem do Censo 2022, como referência da população, e não como medida do pool.

## 3. Qualidade dos dados

- Assinantes duplicados: 0. Campos vazios: 0.
- 44 dos 506 pares origem-destino (todos com a região Roçado) vieram sem município, com coordenada 0 e distância 0 (327.381 viagens). Ficam fora das métricas de distância; o município foi completado pelos assinantes.
- Regiões sem antena: Antônio Carlos, Gov. Celso Ramos, Palhoça BR-101 Sul, Santo Amaro. No mapa usam coordenada aproximada.
- Regiões sem nenhum par origem-destino: Antônio Carlos, Gov. Celso Ramos, Palhoça BR-101 Sul, Santo Amaro.
- Em `tensor_tempo_deslocamento.csv` os percentis 25 e 75 são iguais à média: o arquivo não traz a dispersão real das distâncias.
- Os GeoJSON geoportal_* são de São Paulo (IBGE 3550308), não da Grande Florianópolis.

## 4. Perfil do pool de talentos

| Indicador | Valor | IC 95% |
|---|---|---|
| Classes C e D | 64,0% | 63,8–64,2% |
| Moram fora de Florianópolis | 36,5% | 36,2–36,7% |
| Classe A | 8,1% | |
| Classe B | 27,9% | |
| Classe C | 42,1% | |
| Classe D | 21,9% | |

Faixa etária: 18-24 20,0%, 25-34 20,0%, 35-44 19,9%, 45-54 20,1%, 55+ 20,0%.

## 5. Representatividade da amostra

Os 200.000 assinantes equivalem a 17,2% da população dos 7 municípios (1.162.292 pessoas no Censo 2022).

| Município | % dos talentos | % da população | Razão | Cobertura |
|---|---|---|---|---|
| Florianópolis | 63,5% | 46,2% | 1,37 | 23,7% |
| São José | 19,3% | 23,3% | 0,83 | 14,3% |
| Palhoça | 10,1% | 19,2% | 0,53 | 9,1% |
| Biguaçu | 3,2% | 6,6% | 0,48 | 8,4% |
| Santo Amaro da Imperatriz | 1,6% | 2,3% | 0,70 | 11,9% |
| Governador Celso Ramos | 1,1% | 1,5% | 0,73 | 12,9% |
| Antônio Carlos | 1,1% | 1,0% | 1,10 | 19,3% |

Razão acima de 1 indica município sobre-representado na amostra. Florianópolis aparece bem acima do seu peso populacional e Palhoça e Biguaçu abaixo. Totais regionais tendem a refletir mais a capital.

## 6. Referência de diversidade (Censo 2022)

| Grupo | % da população |
|---|---|
| Mulheres | 51,8% |
| Pessoas negras | 24,4% |
| Pardas | 17,7% |
| Pretas | 6,6% |
| Indígenas | 0,22% |

**Estimativa para o pool (pós-estratificação por município):** cerca de 47.545 talentos negros (23,8%) e 103.868 mulheres (51,9%). A estimativa supõe que, dentro de cada município, o pool tem a mesma composição da população. Como a base de assinantes não tem raça nem sexo, esse número não pode ser validado e deve ser tratado como ordem de grandeza.

## 7. Mobilidade e acesso ao trabalho

- 3.040.468 viagens entre regiões. Distância média por trajeto: **12,9 km**.
- 36,9% das viagens passam de 15 km e 37,1% cruzam municípios.
- **57.913 talentos (29,0%)** moram em regiões cujo trajeto médio passa de 15 km: Barreiros, Biguaçu, Campeche, Canasvieiras, Ingleses, Jurerê, Norte da Ilha, Palhoça Centro, Pedra Branca. Desses, 64,1% são das classes C e D.
- Região com trajeto mais longo: Ingleses (22,5 km).

| Faixa de distância | Viagens | % |
|---|---|---|
| Até 5 km | 416.398 | 15,3% |
| 5–10 km | 718.478 | 26,5% |
| 10–20 km | 1.055.009 | 38,9% |
| 20–30 km | 490.930 | 18,1% |
| Mais de 30 km | 32.272 | 1,2% |

Polos que mais recebem viagens: Beira-Mar (8,6%), Estreito/Capoeiras (8,6%), Corredor SC-401 (7,7%), Kobrasol (6,6%), Campeche (6,0%).

## 8. Inclusão digital

| Grupo | Sem aparelho topo de linha | IC 95% |
|---|---|---|
| Classes A/B | 64,8% | 64,5–65,2% |
| Classes C/D | 89,9% | 89,8–90,1% |

Usamos `flag_flagship` como indicador de aparelho topo de linha. A diferença entre os grupos é grande e consistente com a renda, o que também ajuda a validar a variável de renda.

## 9. Atividade na rede

- Período: 2026-03-01 a 2026-03-15 (15 dias).
- Fim de semana tem 1,9% menos usuários que dia útil.
- Distribuição por período: Madrugada 9,2%, Manhã 25,5%, Tarde 34,2%, Noite 31,1%.
- Taxa média de queda de conexão: 6,86%.

## 10. Testes de associação

Qui-quadrado de independência com V de Cramér (0 = nenhuma associação, 1 = associação total). Com 200 mil registros quase tudo dá p-valor baixo, por isso a leitura é feita pelo V.

| Teste | χ² | gl | V de Cramér | Leitura |
|---|---|---|---|---|
| Renda × aparelho premium | 18.827,2 | 3 | 0,307 | associação forte |
| Renda × região de moradia | 53,0 | 78 | 0,009 | sem associação relevante |
| Renda × padrão de mobilidade | 13,9 | 6 | 0,006 | sem associação relevante |
| Idade × padrão de mobilidade | 6,2 | 8 | 0,004 | sem associação relevante |
| Idade × renda | 7,4 | 12 | 0,004 | sem associação relevante |

Só renda × aparelho premium tem associação relevante. Renda, idade e mobilidade são praticamente independentes entre si e da região de moradia, o que é pouco realista e sugere uma base sintética ou balanceada. Por isso o painel **não** compara renda entre regiões.

## 11. Privacidade

K usado: 3. Pares origem-destino k-anônimos: 506 de 506 (100.0%). Recomendação para produção: K = 5.

## 12. Limitações

- Assinantes de telefonia não são candidatos: o pool é uma aproximação da população economicamente ativa.
- As estimativas de diversidade vêm do Censo, não de autodeclaração dos talentos.
- O período observado é de 15 dias (março de 2026), sem sazonalidade.
- Distâncias são entre centros de região, não de porta a porta, e não consideram tempo de viagem.

## 13. Como reproduzir

```bash
python3 scripts/processar_dados.py
```
