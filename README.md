# IdeaMaker - Case Data Engineer

## Requisitos

Python 3.12.12

## Instalação

``` bash
pip install -r requirements.txt
```

Execute a ingestão inicial:

``` bash
python ingest.py
```

Inicie o servidor:

``` bash
uvicorn main:app --reload
```

## Testes de Endpoints (via cURL)

### 1. Adicionar valor

``` bash
curl -X POST "http://127.0.0.1:8000/titulo_tesouro" -H "Content-Type: application/json" -d '{
  "titulo": "NTN-B Principal",
  "mes": 1,
  "ano": 2025,
  "acao": "resgate",
  "valor": 111.49
}'
```

### 2. Deletar valor

``` bash
curl -X DELETE "http://127.0.0.1:8000/titulo_tesouro/1400"
```

### 3. Atualizar valor

#### 3.1 Apenas valor

``` bash
curl -X PATCH "http://127.0.0.1:8000/titulo_tesouro/1470" -H "Content-Type: application/json" -d '{"valor": 189.12}'
```

#### 3.2 Vários campos

``` bash
curl -X PATCH "http://127.0.0.1:8000/titulo_tesouro/1470" -H "Content-Type: application/json" -d '{
  "mes": 5,
  "ano": 2026,
  "valor": 202.30,
  "acao": "venda"
}'
```

### 4. Histórico

#### 4.1 Completo

``` bash
curl "http://127.0.0.1:8000/titulo_tesouro/4"
```

#### 4.2 Agrupado por ano

``` bash
curl "http://127.0.0.1:8000/titulo_tesouro/4?group_by=ano"
```

### 5. Comparar títulos

#### 5.1 Intervalo

``` bash
curl "http://127.0.0.1:8000/titulo_tesouro/comparar/?ids=2&ids=5&data_inicio=2004-01-01&data_fim=2008-01-01"
```

#### 5.2 Agrupado por ano

``` bash
curl "http://127.0.0.1:8000/titulo_tesouro/comparar/?ids=2&ids=5&group_by=ano"
```

### 6. Buscar vendas

#### 6.1 Simples

``` bash
curl "http://127.0.0.1:8000/titulos_tesouro/venda/5"
```

#### 6.2 Período

``` bash
curl "http://127.0.0.1:8000/titulos_tesouro/venda/5?data_inicio=2012-01-01&data_fim=2014-01-01"
```

#### 6.3 Agrupado

``` bash
curl "http://127.0.0.1:8000/titulos_tesouro/venda/5?group_by=ano"
```

### 7. Buscar resgates

#### 7.1 Simples

``` bash
curl "http://127.0.0.1:8000/titulos_tesouro/resgate/2"
```

#### 7.2 Período

``` bash
curl "http://127.0.0.1:8000/titulos_tesouro/resgate/2?data_inicio=2006-01-01&data_fim=2014-01-01"
```

#### 7.3 Agrupado

``` bash
curl "http://127.0.0.1:8000/titulos_tesouro/resgate/2?group_by=ano"
```
