# MVP: avaliações de jogos no Metacritic (1995 a 2025)

Projeto da **Sprint: Análise de Dados e Boas Práticas (40530010055_20260_02)**, PUC-Rio.

Este repositório reúne a base de dados e o código que a constrói, usados no MVP de análise exploratória e pré-processamento de avaliações de críticos e usuários do Metacritic.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `dados/metacritic_unificado.csv` | Base usada no notebook |
| `dados/brutos/` | Cópias das duas fontes originais, sem alteração |
| `scripts/construir_base.py` | Código que une as fontes |
| `.github/workflows/construir-base.yml` | Execução automática do script |

## Como carregar a base

```python
import pandas as pd

URL = "https://raw.githubusercontent.com/Ekkiron/mvp-analise-dados-jogos-puc/main/dados/metacritic_unificado.csv"
df_original = pd.read_csv(URL, low_memory=False)
```

Para reconstruir a base: `pip install pandas==3.0.5` e `python scripts/construir_base.py`.

## Fontes

As notas e os metadados têm origem no [Metacritic](https://www.metacritic.com/game/) e foram coletados por terceiros.

| | Coleta de 2025 | Coleta de 2020 |
|---|---|---|
| Autor | [StadynR](https://github.com/StadynR/metacritic-reviews-dataset) | [BrunoBVR](https://github.com/BrunoBVR/projectGames), também no [Kaggle](https://www.kaggle.com/datasets/brunovr/metacritic-videogames-data) |
| Data da coleta | 07/10/2025 | 10/11/2020 |
| Arquivo original | `metacritic_dataset_raw.csv` | `games-data.csv` |
| Versão (commit) | `e2a0e73` | `7645cad` |
| Registros | 36.831 | 17.944 |
| Condições de uso | Repositório sob licença MIT | CC0, conforme a página no Kaggle |
| O que acrescenta | Jogos até 2025 e publicadoras | Número de críticas e de avaliações de usuários, data por plataforma |

O autor da coleta de 2025 ressalva que a licença MIT cobre o código e que os dados têm origem no Metacritic, cujos termos de uso devem ser respeitados. Este repositório tem finalidade acadêmica.

## Como as fontes foram unidas

Cada linha representa um jogo em uma plataforma.

1. Os nomes das plataformas foram padronizados, e os títulos comparados sem acentos, pontuação e diferença entre maiúsculas e minúsculas.
2. Foram aceitos os pares de mesmo título e plataforma com diferença de até 10 pontos no metascore. Sem nota em 2025, exigiu-se diferença de até 365 dias entre as datas.
3. Para os títulos restantes, o ano no fim do nome foi ignorado, como em `DARK (2013)`, com diferença máxima de 3 pontos.
4. Registros sem par foram mantidos e identificados na coluna `origem`.

| Origem | Registros |
|---|---|
| `ambas` | 16.692 |
| `somente_2025` | 20.139 |
| `somente_2020` | 1.199 |
| **Total** | **38.030** |

Verificação: entre os 15.996 pares com metascore nas duas coletas, 15.596 (97,5%) têm exatamente a mesma nota.

Da coleta de 2020 foram retiradas 53 linhas idênticas, para evitar pares repetidos, e os nomes das plataformas foram padronizados. Os demais valores foram mantidos como na origem, inclusive ausências, valores `tbd`, duplicatas da coleta de 2025 e divergências. O tratamento é feito e justificado no notebook.

## Dicionário de variáveis

| Variável | Significado | Tipo | Observações |
|---|---|---|---|
| `id_registro` | Identificador criado na união | Inteiro | Sem significado analítico |
| `nome` | Título do jogo | Texto | Pode trazer o ano, para distinguir homônimos |
| `plataforma` | Plataforma da versão avaliada | Categórica | 25 categorias |
| `data_primeiro_lancamento` | Primeiro lançamento do jogo em qualquer plataforma, segundo o autor da coleta | Data | Coleta de 2025, AAAA-MM-DD |
| `data_lancamento_plataforma` | Lançamento informado para a plataforma | Data | Coleta de 2020, em inglês, como `November 23, 1998` |
| `metascore_2025`, `metascore_2020` | Nota agregada da crítica | Numérica, 0 a 100 | Vazio ou `tbd` indica ausência |
| `nota_usuarios_2025`, `nota_usuarios_2020` | Nota média dos usuários | Numérica, 0 a 10 | Vazio ou `tbd` indica ausência |
| `qtd_criticas_2020` | Número de críticas | Inteiro | Só na coleta de 2020 |
| `qtd_avaliacoes_usuarios_2020` | Número de avaliações de usuários | Inteiro | Só na coleta de 2020 |
| `genero_2025` | Gênero do jogo | Categórica | Um por jogo |
| `generos_2020` | Gêneros do jogo | Lista em texto | Vários, separados por vírgula |
| `desenvolvedora_2025`, `desenvolvedora_2020` | Estúdio desenvolvedor | Texto | Em 2020, sem espaços entre palavras |
| `publicadoras_2025` | Empresas publicadoras | Lista em texto | |
| `jogadores_2020` | Número de jogadores informado | Categórica | Vazio ou `No info` indica ausência |
| `origem` | Coletas em que o registro aparece | Categórica | `ambas`, `somente_2025` ou `somente_2020` |
| `metodo_pareamento` | Critério que uniu o par | Categórica | `titulo_exato` ou `titulo_sem_ano`; vazio sem par |

## Limitações conhecidas

- A coleta de 2020 só traz jogos com nota da crítica. O número de avaliadores não existe para registros presentes apenas na coleta de 2025.
- O ano de 2025 está incompleto.
- `data_primeiro_lancamento` pode não refletir a plataforma: em 1.255 dos 16.685 pares com as duas datas, o ano difere.
- O pareamento por título pode deixar versões do mesmo jogo sem par quando o nome mudou entre as coletas.
- A base não contém vendas nem receita.

## Relação com o projeto anterior

| | [MVP anterior](https://github.com/Ekkiron/mvp-pipeline-dados-steam-puc) | Este MVP |
|---|---|---|
| Foco | Pipeline de dados em nuvem | Análise exploratória e pré-processamento |
| Fonte | Catálogo da Steam | Avaliações do Metacritic |
| Ferramentas | Databricks, PySpark e SQL | Python e pandas no Google Colab |
| Plataformas | PC | PC, consoles, portáteis e celular |

Os dois trabalhos tratam do mercado de jogos, mas não compartilham dados nem código.
