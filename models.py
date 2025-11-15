from sqlalchemy import Column, Integer, String, Float, Date, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class SerieTitulo(Base):
    __tablename__ = "serietitulo"

    id = Column(Integer, primary_key=True, index=True)

    titulo = Column(String(100), nullable=False, unique=True)
    periodicidade = Column(String(50))
    fonte = Column(String(100))
    unidade = Column(String(50))
    data_atualizacao = Column(Date)

    valores = relationship("SerieValor", back_populates="serie", cascade="all, delete")

class SerieValor(Base):
    __tablename__ = "serievalor"

    id = Column(Integer, primary_key=True, index=True)
    serie_id = Column(Integer, ForeignKey("serietitulo.id"), nullable=False)

    tipo = Column(String(20), nullable=False)
    periodo = Column(DateTime, nullable=False)
    valor = Column(Float, nullable=False)

    serie = relationship("SerieTitulo", back_populates="valores")