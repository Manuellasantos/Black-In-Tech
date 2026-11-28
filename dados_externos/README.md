# Dados externos

## ibge_censo2022_grande_florianopolis.csv

População residente do Censo Demográfico 2022 (IBGE) nos 7 municípios que aparecem
nos dados do hackathon. Baixado da API de agregados do IBGE (SIDRA) em 28/11/2026.

| Coluna | Tabela SIDRA | Descrição |
|---|---|---|
| `populacao` | [4709](https://sidra.ibge.gov.br/tabela/4709) | População residente total |
| `homens`, `mulheres` | [9514](https://sidra.ibge.gov.br/tabela/9514) | População residente por sexo |
| `branca`, `preta`, `parda`, `indigena`, `amarela` | [9605](https://sidra.ibge.gov.br/tabela/9605) | População residente por cor ou raça |

Consultas usadas (variável 93 = população residente):

```
https://servicodados.ibge.gov.br/api/v3/agregados/4709/periodos/2022/variaveis/93?localidades=N6[4205407,4216602,4211900,4202305,4215703,4206009,4201208]
https://servicodados.ibge.gov.br/api/v3/agregados/9605/periodos/2022/variaveis/93?localidades=N6[...]&classificacao=86[allxt]
https://servicodados.ibge.gov.br/api/v3/agregados/9514/periodos/2022/variaveis/93?localidades=N6[...]&classificacao=2[4,5]|287[100362]
```

Na tabela 9605 a soma das categorias de cor ou raça pode diferir levemente do total
porque o IBGE não divulga a categoria "sem declaração" separadamente nessa consulta.
