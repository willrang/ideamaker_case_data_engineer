from pydantic import BaseModel, Field, PositiveInt
from datetime import date, datetime
from typing import Optional, Literal, List

class ValorCreate(BaseModel):
    titulo: str = Field(..., example="NTN-B")
    mes: PositiveInt = Field(..., ge=1, le=12)
    ano: PositiveInt
    acao: Literal["venda", "resgate"]
    valor: float

class ValorUpdate(BaseModel):
    valor: float
    mes: Optional[PositiveInt] = Field(None, ge=1, le=12)
    ano: Optional[PositiveInt] = None
    acao: Optional[Literal["venda", "resgate"]] = None

class ValorResponse(BaseModel):
    success: bool
    id: int
    serie_id: int
    titulo: str
    tipo: str
    periodo: datetime
    valor: float
    data_atualizacao: date

    class Config:
        orm_mode = True

class HistoricoItem(BaseModel):
    mes: Optional[int] = None
    ano: int
    valor_venda: float
    valor_resgate: float

class HistoricoResponse(BaseModel):
    id: int
    categoria_titulo: str
    historico: list[HistoricoItem]

class CompararItem(BaseModel):
    id: int
    categoria_titulo: str
    valor_venda: float
    valor_resgate: float

class CompararGrupo(BaseModel):
    ano: int
    mes: Optional[int] = None
    valores: List[CompararItem]

class VendaMes(BaseModel):
    ano: int
    mes: int
    valor: float

class VendaAno(BaseModel):
    ano: int
    valor_total: float

class VendaResponse(BaseModel):
    id: int
    titulo: str
    grupo: Optional[str] = None
    resultados: List

class ResgateMes(BaseModel):
    ano: int
    mes: int
    valor: float

class ResgateAno(BaseModel):
    ano: int
    valor_total: float

class ResgateResponse(BaseModel):
    id: int
    titulo: str
    grupo: Optional[str] = None
    resultados: List