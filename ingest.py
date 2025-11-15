import pandas as pd
from datetime import datetime
from sqlalchemy.orm import Session
from database import engine, SessionLocal, Base
from models import SerieTitulo, SerieValor

ARQUIVO = "data/Séries Temporais - Tesouro Direto.xlsx"

def parse_header(arquivo_excel):
    header = pd.read_excel(arquivo_excel, header=None, skiprows=6, nrows=5)
    header = header.ffill(axis=1)

    series_info = []

    for col in range(2, header.shape[1]):
        nome_raw = str(header.iloc[0, col]).replace("\xa0", " ")
        nome = nome_raw.split(":")[-1].strip()

        periodicidade = str(header.iloc[1, col]).split(":")[-1].strip()
        fonte = str(header.iloc[2, col]).split(":")[-1].strip()
        unidade = str(header.iloc[3, col]).split(":")[-1].strip()

        raw_dt = str(header.iloc[4, col]).split(":")[-1].strip()
        try:
            data_atualizacao = datetime.strptime(raw_dt, "%d/%m/%Y").date()
        except:
            data_atualizacao = None

        tipo = "Vendas" if "Vendas" in nome_raw else "Resgates"

        if "Tesouro Direto -" in nome:
            titulo = nome.split("Tesouro Direto -", 1)[-1].strip()
        else:
            titulo = nome.split("-", 1)[-1].strip()

        series_info.append({
            "col_index": col,
            "tipo": tipo,
            "titulo": titulo,
            "periodicidade": periodicidade,
            "fonte": fonte,
            "unidade": unidade,
            "data_atualizacao": data_atualizacao,
        })

    return series_info

def parse_values(arquivo_excel, series_info):
    df = pd.read_excel(arquivo_excel, skiprows=11)

    original_cols = df.columns.tolist()

    new_cols = ["numero", "periodo"] + [
        f"{s['titulo']} - {s['tipo']}"
        for s in series_info
    ]

    if len(original_cols) != len(new_cols):
        raise ValueError(
            f"Quantidade de colunas não bate. Excel possui {len(original_cols)}, esperado {len(new_cols)}."
        )

    df.columns = new_cols

    melted = df.melt(
        id_vars=["periodo"],
        var_name="serie_col",
        value_name="valor"
    )

    series_map = {
        f"{s['titulo']} - {s['tipo']}": s
        for s in series_info
    }

    melted["meta"] = melted["serie_col"].map(series_map)

    exploded = melted.dropna(subset=["meta"]).copy()

    return exploded

def create_db_and_ingest():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    series_info = parse_header(ARQUIVO)
    merged = parse_values(ARQUIVO, series_info)

    db: Session = SessionLocal()

    try:
        titulos_cache = {}

        for _, row in merged.iterrows():
            meta = row["meta"]

            titulo = meta["titulo"]

            if titulo not in titulos_cache:
                novo_titulo = SerieTitulo(
                    titulo=titulo,
                    periodicidade=meta["periodicidade"],
                    fonte=meta["fonte"],
                    unidade=meta["unidade"],
                    data_atualizacao=meta["data_atualizacao"]
                )
                db.add(novo_titulo)
                db.flush()
                titulos_cache[titulo] = novo_titulo.id

            serie_id = titulos_cache[titulo]

            periodo = pd.to_datetime(row["periodo"], errors="coerce")
            if pd.isna(periodo):
                continue

            valor = row["valor"]
            if pd.isna(valor):
                continue

            db.add(SerieValor(
                serie_id=serie_id,
                tipo=meta["tipo"],
                periodo=periodo.replace(hour=0, minute=0, second=0),
                valor=float(valor)
            ))

        db.commit()
        print("Ingestão concluída!")

    finally:
        db.close()

if __name__ == "__main__":
    create_db_and_ingest()