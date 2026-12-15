"""Une duas coletas públicas do Metacritic em uma única base, sem tratar os valores.

Fontes (versões fixadas por commit):
  2025: github.com/StadynR/metacritic-reviews-dataset  (coleta de 07/10/2025)
  2020: github.com/BrunoBVR/projectGames               (coleta de 10/11/2020)

Ausências, "tbd", duplicatas e divergências são mantidas de propósito:
o tratamento é feito e justificado no notebook.
"""
import re
import unicodedata
from pathlib import Path
from urllib.request import urlretrieve

import pandas as pd

RAW = "https://raw.githubusercontent.com"
FONTES = {
    "metacritic_2025_bruto.csv": f"{RAW}/StadynR/metacritic-reviews-dataset/"
    "e2a0e73bf31cf33cde711945c8d39e9aa581e581/metacritic_dataset_raw.csv",
    "metacritic_2020_bruto.csv": f"{RAW}/BrunoBVR/projectGames/"
    "7645cadc4badfab17b754620b7ed15939df57d8c/games-data.csv",
    "LICENCA_MIT_StadynR.txt": f"{RAW}/StadynR/metacritic-reviews-dataset/"
    "e2a0e73bf31cf33cde711945c8d39e9aa581e581/LICENSE",
}
DADOS = Path(__file__).resolve().parents[1] / "dados"
BRUTOS = DADOS / "brutos"
SAIDA = DADOS / "metacritic_unificado.csv"

COLUNAS_2025 = {
    "name": "nome", "platform": "plataforma",
    "release_date": "data_primeiro_lancamento", "metascore": "metascore_2025",
    "user_score": "nota_usuarios_2025", "developer": "desenvolvedora_2025",
    "publisher": "publicadoras_2025", "genre": "genero_2025",
}
COLUNAS_2020 = {
    "name": "nome_2020", "platform": "plataforma_2020",
    "r-date": "data_lancamento_plataforma", "score": "metascore_2020",
    "user score": "nota_usuarios_2020", "developer": "desenvolvedora_2020",
    "genre": "generos_2020", "players": "jogadores_2020",
    "critics": "qtd_criticas_2020", "users": "qtd_avaliacoes_usuarios_2020",
}
PLATAFORMAS_2020 = {
    "PlayStation": "PlayStation", "PlayStation2": "PlayStation 2",
    "PlayStation3": "PlayStation 3", "PlayStation4": "PlayStation 4",
    "PlayStation5": "PlayStation 5", "PlayStationVita": "PlayStation Vita",
    "Xbox360": "Xbox 360", "XboxOne": "Xbox One", "XboxSeriesX": "Xbox Series X",
    "Switch": "Nintendo Switch", "WiiU": "Wii U", "Nintendo64": "Nintendo 64",
    "GameBoyAdvance": "Game Boy Advance",
}
DIFERENCA_MAXIMA = 10  # pontos de metascore; acima disso, tratamos como homônimos
ANO_NO_NOME = r"\s*\((?:19|20)\d{2}\)$"


def normalizar(texto):
    """Reduz um título a letras e números minúsculos, para comparação."""
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = texto.encode("ascii", "ignore").decode().lower()
    texto = texto.replace("&", "and").replace("+", "plus")
    return re.sub(r"[^a-z0-9]", "", texto)


def baixar_fontes():
    BRUTOS.mkdir(parents=True, exist_ok=True)
    for arquivo, url in FONTES.items():
        if not (BRUTOS / arquivo).exists():
            urlretrieve(url, BRUTOS / arquivo)


def carregar():
    """Lê tudo como texto, para não alterar nenhum valor original."""
    opcoes = {"dtype": str, "keep_default_na": False}
    novo = pd.read_csv(BRUTOS / "metacritic_2025_bruto.csv", **opcoes)
    antigo = pd.read_csv(BRUTOS / "metacritic_2020_bruto.csv", **opcoes)
    novo = novo.rename(columns=COLUNAS_2025)
    antigo = antigo.rename(columns=COLUNAS_2020).drop_duplicates()
    antigo["plataforma_2020"] = antigo["plataforma_2020"].replace(PLATAFORMAS_2020)
    return novo.reset_index(drop=True), antigo.reset_index(drop=True)


def candidatos(novo, antigo, chave_novo):
    """Lista os pares de mesma plataforma e título compatível."""
    esquerda = pd.DataFrame({
        "i": novo.index, "chave": chave_novo, "plataforma": novo["plataforma"],
        "nota_i": pd.to_numeric(novo["metascore_2025"], errors="coerce"),
        "data_i": pd.to_datetime(novo["data_primeiro_lancamento"], errors="coerce"),
    })
    direita = pd.DataFrame({
        "j": antigo.index, "chave": antigo["nome_2020"].map(normalizar),
        "plataforma": antigo["plataforma_2020"],
        "nota_j": pd.to_numeric(antigo["metascore_2020"], errors="coerce"),
        "data_j": pd.to_datetime(
            antigo["data_lancamento_plataforma"], format="%B %d, %Y", errors="coerce"),
    })
    pares = esquerda.merge(direita, on=["chave", "plataforma"])
    pares["dif_nota"] = (pares["nota_i"] - pares["nota_j"]).abs()
    pares["dif_dias"] = (pares["data_i"] - pares["data_j"]).abs().dt.days
    return pares


def parear(novo, antigo):
    """Associa cada linha de 2020 a no máximo uma de 2025, do critério mais ao menos rígido."""
    exatos = candidatos(novo, antigo, novo["nome"].map(normalizar))
    sem_ano = novo["nome"].str.replace(ANO_NO_NOME, "", regex=True).map(normalizar)
    flexiveis = candidatos(novo, antigo, sem_ano)

    # Sem nota em 2025 não há como conferir pela nota: exige data próxima.
    def aceitos(pares, limite_nota):
        por_nota = pares["dif_nota"] <= limite_nota
        por_data = pares["dif_nota"].isna() & (pares["dif_dias"] <= 365)
        return pares[por_nota | por_data]

    etapas = [
        ("titulo_exato", aceitos(exatos, DIFERENCA_MAXIMA)),
        ("titulo_sem_ano", aceitos(flexiveis, 3)),
    ]
    usados_i, usados_j, resultado = set(), set(), []
    for metodo, pares in etapas:
        for par in pares.sort_values(["dif_nota", "dif_dias", "i", "j"]).itertuples():
            if par.i not in usados_i and par.j not in usados_j:
                usados_i.add(par.i)
                usados_j.add(par.j)
                resultado.append((par.i, par.j, metodo))
    return pd.DataFrame(resultado, columns=["i", "j", "metodo_pareamento"])


def unificar(novo, antigo):
    pares = parear(novo, antigo)
    base = (
        novo.rename_axis("i").reset_index()
        .merge(pares, on="i", how="left")
        .merge(antigo.rename_axis("j").reset_index(), on="j", how="outer")
        .sort_values(["i", "j"])
    )
    base["origem"] = "ambas"
    base.loc[base["j"].isna(), "origem"] = "somente_2025"
    base.loc[base["i"].isna(), "origem"] = "somente_2020"
    base["nome"] = base["nome"].fillna(base["nome_2020"])
    base["plataforma"] = base["plataforma"].fillna(base["plataforma_2020"])
    base.insert(0, "id_registro", range(1, len(base) + 1))
    ordem = [
        "id_registro", "nome", "plataforma", "data_primeiro_lancamento",
        "data_lancamento_plataforma", "metascore_2025", "metascore_2020",
        "nota_usuarios_2025", "nota_usuarios_2020", "qtd_criticas_2020",
        "qtd_avaliacoes_usuarios_2020", "genero_2025", "generos_2020",
        "desenvolvedora_2025", "desenvolvedora_2020", "publicadoras_2025",
        "jogadores_2020", "origem", "metodo_pareamento",
    ]
    return base[ordem]


def main():
    baixar_fontes()
    novo, antigo = carregar()
    base = unificar(novo, antigo)

    origem = base["origem"]
    assert (origem != "somente_2020").sum() == len(novo)
    assert (origem != "somente_2025").sum() == len(antigo)

    base.to_csv(SAIDA, index=False, lineterminator="\n")
    print(f"{len(base)} registros em {SAIDA.name}")
    print(origem.value_counts().to_string())
    print(base["metodo_pareamento"].value_counts().to_string())


if __name__ == "__main__":
    main()
