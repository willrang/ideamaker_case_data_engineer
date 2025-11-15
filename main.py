from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from database import SessionLocal, engine, Base
from models import SerieTitulo, SerieValor
from schemas import ValorCreate, ValorUpdate, ValorResponse, HistoricoItem, HistoricoResponse, CompararGrupo, VendaMes, VendaAno, VendaResponse, ResgateMes, ResgateAno, ResgateResponse
from datetime import datetime, date

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Tesouro API")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/titulo_tesouro", response_model=ValorResponse)
def adicionar_valor(payload: ValorCreate, db: Session = Depends(get_db)):

    acao_formatado = "Vendas" if payload.acao == "venda" else "Resgates"

    serie = db.query(SerieTitulo).filter(
        SerieTitulo.titulo == payload.titulo
    ).first()

    if not serie:
        serie = SerieTitulo(
            titulo=payload.titulo,
            periodicidade="Mensal",
            fonte="Tesouro Direto",
            unidade="R$ (milhões)",
            data_atualizacao=date.today()
        )
        db.add(serie)
        db.flush()

    try:
        periodo_dt = datetime(payload.ano, payload.mes, 1)
    except ValueError:
        raise HTTPException(status_code=400, detail="Data inválida (ano/mês).")

    novo_valor = SerieValor(
        serie_id=serie.id,
        tipo=acao_formatado,
        periodo=periodo_dt,
        valor=payload.valor
    )

    db.add(novo_valor)

    serie.data_atualizacao = date.today()

    db.commit()

    db.refresh(novo_valor)
    db.refresh(serie)

    return ValorResponse(
        success=True,
        id=novo_valor.id,
        serie_id=serie.id,
        titulo=serie.titulo,
        tipo=novo_valor.tipo,
        periodo=novo_valor.periodo,
        valor=novo_valor.valor,
        data_atualizacao=serie.data_atualizacao
    )

@app.delete("/titulo_tesouro/{valor_id}")
def remover_valor(valor_id: int, db: Session = Depends(get_db)):

    valor = db.query(SerieValor).filter(SerieValor.id == valor_id).first()

    if not valor:
        raise HTTPException(404, "Valor não encontrado.")

    serie = db.query(SerieTitulo).filter(
        SerieTitulo.id == valor.serie_id
    ).first()

    if not serie:
        raise HTTPException(404, "Série associada não encontrada (erro inesperado).")

    periodo_str = valor.periodo.strftime("%Y-%m-%d")

    db.delete(valor)

    serie.data_atualizacao = date.today()

    db.commit()

    return {
        "success": True,
        "id": valor_id,
        "periodo": periodo_str,
        "mensagem": "Valor removido com sucesso!",
        "data_atualizacao": serie.data_atualizacao.strftime("%Y-%m-%d")
    }

@app.patch("/titulo_tesouro/{valor_id}", response_model=ValorResponse)
def atualizar_valor(valor_id: int, payload: ValorUpdate, db: Session = Depends(get_db)):

    valor_obj = db.query(SerieValor).filter(SerieValor.id == valor_id).first()
    if not valor_obj:
        raise HTTPException(404, "Valor não encontrado.")

    serie = valor_obj.serie

    valor_obj.valor = payload.valor

    ano_atual = valor_obj.periodo.year
    mes_atual = valor_obj.periodo.month

    novo_ano = payload.ano or ano_atual
    novo_mes = payload.mes or mes_atual

    try:
        valor_obj.periodo = datetime(novo_ano, novo_mes, 1)
    except ValueError:
        raise HTTPException(400, "Data inválida (ano/mês).")

    if payload.acao:
        valor_obj.tipo = "Vendas" if payload.acao == "venda" else "Resgates"

    serie.data_atualizacao = date.today()

    db.commit()
    db.refresh(valor_obj)

    return ValorResponse(
        success=True,
        id=valor_obj.id,
        serie_id=serie.id,
        titulo=serie.titulo,
        tipo=valor_obj.tipo,
        periodo=valor_obj.periodo,
        valor=valor_obj.valor,
        data_atualizacao=serie.data_atualizacao
    )

@app.get("/titulo_tesouro/{serie_id}", response_model=HistoricoResponse)
def buscar_historico(
    serie_id: int,
    data_inicio: Optional[date] = Query(None),
    data_fim: Optional[date] = Query(None),
    group_by: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    serie = db.query(SerieTitulo).filter(SerieTitulo.id == serie_id).first()
    if not serie:
        raise HTTPException(404, "Série não encontrada.")

    query = db.query(SerieValor).filter(SerieValor.serie_id == serie_id)

    if data_inicio:
        query = query.filter(SerieValor.periodo >= datetime(data_inicio.year, data_inicio.month, 1))
    if data_fim:
        query = query.filter(SerieValor.periodo <= datetime(data_fim.year, data_fim.month, 1))

    valores = query.all()

    if group_by == "ano":
        agrupado = {}

        for v in valores:
            ano = v.periodo.year
            if ano not in agrupado:
                agrupado[ano] = {"valor_venda": 0.0, "valor_resgate": 0.0}

            if v.tipo == "Vendas":
                agrupado[ano]["valor_venda"] += v.valor
            else:
                agrupado[ano]["valor_resgate"] += v.valor

        historico = [
            HistoricoItem(
                ano=ano,
                mes=None,
                valor_venda=data["valor_venda"],
                valor_resgate=data["valor_resgate"],
            )
            for ano, data in sorted(agrupado.items())
        ]

        return HistoricoResponse(
            id=serie.id,
            categoria_titulo=serie.titulo,
            historico=historico
        )

    historico = []
    for v in valores:
        historico.append(
            HistoricoItem(
                ano=v.periodo.year,
                mes=v.periodo.month,
                valor_venda=v.valor if v.tipo == "Vendas" else 0.0,
                valor_resgate=v.valor if v.tipo == "Resgates" else 0.0
            )
        )

    return HistoricoResponse(
        id=serie.id,
        categoria_titulo=serie.titulo,
        historico=historico
    )

@app.get("/titulo_tesouro/comparar/", response_model=List[CompararGrupo])
def comparar_titulos(
    ids: list[int] = Query(..., description="Lista de IDs de títulos para comparar"),
    data_inicio: Optional[date] = None,
    data_fim: Optional[date] = None,
    group_by: Optional[str] = None,
    db: Session = Depends(get_db)
):

    if not ids:
        raise HTTPException(400, "Você deve fornecer pelo menos um ID.")

    series = db.query(SerieTitulo).filter(SerieTitulo.id.in_(ids)).all()
    if not series:
        raise HTTPException(404, "Nenhuma série encontrada para os IDs informados.")

    def formatar(v: float) -> str:
        return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    resultados = []

    for serie in series:

        query = db.query(SerieValor).filter(SerieValor.serie_id == serie.id)

        if data_inicio:
            query = query.filter(
                SerieValor.periodo >= datetime(data_inicio.year, data_inicio.month, 1)
            )
        if data_fim:
            query = query.filter(
                SerieValor.periodo <= datetime(data_fim.year, data_fim.month, 1)
            )

        valores = query.all()

        for v in valores:
            resultados.append({
                "id": serie.id,
                "categoria_titulo": serie.titulo,
                "ano": v.periodo.year,
                "mes": v.periodo.month,
                "tipo": v.tipo,
                "valor": v.valor
            })

    if not resultados:
        return []

    grupos = {}

    for item in resultados:
        ano = item["ano"]
        mes = item["mes"]

        chave = (ano,) if group_by == "ano" else (ano, mes)

        if chave not in grupos:
            grupos[chave] = {
                "ano": ano,
                **({} if group_by == "ano" else {"mes": mes}),
                "valores": []
            }

        existente = next(
            (v for v in grupos[chave]["valores"] if v["id"] == item["id"]),
            None
        )

        if not existente:
            existente = {
                "id": item["id"],
                "categoria_titulo": item["categoria_titulo"],
                "valor_venda": 0.0,
                "valor_resgate": 0.0
            }
            grupos[chave]["valores"].append(existente)

        if item["tipo"] == "Vendas":
            existente["valor_venda"] += item["valor"]
        else:
            existente["valor_resgate"] += item["valor"]

    resposta = sorted(
        grupos.values(),
        key=lambda x: (x["ano"], x.get("mes", 0))
    )

    return resposta

@app.get("/titulos_tesouro/venda/{id}", response_model=VendaResponse)
def buscar_vendas_titulo(
    id: int,
    data_inicio: Optional[date] = None,
    data_fim: Optional[date] = None,
    group_by: Optional[str] = None,
    db: Session = Depends(get_db)
):

    serie = db.query(SerieTitulo).filter(SerieTitulo.id == id).first()
    if not serie:
        raise HTTPException(404, "Título não encontrado.")

    query = db.query(SerieValor).filter(
        SerieValor.serie_id == id,
        SerieValor.tipo == "Vendas"
    )

    if data_inicio:
        query = query.filter(SerieValor.periodo >= datetime(data_inicio.year, data_inicio.month, 1))
    if data_fim:
        query = query.filter(SerieValor.periodo <= datetime(data_fim.year, data_fim.month, 1))

    valores = query.all()

    if not valores:
        return VendaResponse(
            id=id,
            titulo=serie.titulo,
            grupo=group_by,
            resultados=[]
        )

    if group_by != "ano":
        resultados = [
            VendaMes(
                ano=v.periodo.year,
                mes=v.periodo.month,
                valor=v.valor
            )
            for v in valores
        ]

        return VendaResponse(
            id=id,
            titulo=serie.titulo,
            grupo="mes",
            resultados=resultados
        )

    grupos = {}

    for v in valores:
        ano = v.periodo.year
        grupos.setdefault(ano, 0)
        grupos[ano] += v.valor

    resultados = [
        VendaAno(
            ano=ano,
            valor_total=valor
        )
        for ano, valor in sorted(grupos.items())
    ]

    return VendaResponse(
        id=id,
        titulo=serie.titulo,
        grupo="ano",
        resultados=resultados
    )

@app.get("/titulos_tesouro/resgate/{id}", response_model=ResgateResponse)
def buscar_resgates_titulo(
    id: int,
    data_inicio: Optional[date] = None,
    data_fim: Optional[date] = None,
    group_by: Optional[str] = None,
    db: Session = Depends(get_db)
):

    serie = db.query(SerieTitulo).filter(SerieTitulo.id == id).first()
    if not serie:
        raise HTTPException(404, "Título não encontrado.")

    query = db.query(SerieValor).filter(
        SerieValor.serie_id == id,
        SerieValor.tipo == "Resgates"
    )

    if data_inicio:
        query = query.filter(SerieValor.periodo >= datetime(data_inicio.year, data_inicio.month, 1))

    if data_fim:
        query = query.filter(SerieValor.periodo <= datetime(data_fim.year, data_fim.month, 1))

    valores = query.all()

    if group_by != "ano":
        resultados = [
            ResgateMes(
                ano=v.periodo.year,
                mes=v.periodo.month,
                valor=v.valor
            )
            for v in valores
        ]

        return ResgateResponse(
            id=id,
            titulo=serie.titulo,
            grupo=None,
            resultados=resultados
        )

    grupos = {}

    for v in valores:
        ano = v.periodo.year
        grupos.setdefault(ano, 0)
        grupos[ano] += v.valor

    resultados = [
        ResgateAno(ano=ano, valor_total=valor_total)
        for ano, valor_total in sorted(grupos.items())
    ]

    return ResgateResponse(
        id=id,
        titulo=serie.titulo,
        grupo="ano",
        resultados=resultados
    )