# Veritas Brasil, API

Esqueleto da API da Etapa 1, Python com FastAPI. Única rota,
`GET /health`, retornando status, nome do serviço e versão. Sem rota de
escrita, sem dependência de banco no health e com documentação
interativa e OpenAPI desabilitados, porque API pública formal não é
prometida nesta etapa, conforme a ADR 0008.

## Como rodar localmente

Pré-requisito, Python 3.12 ou superior.

```bash
cd apps/api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Conferência, `curl http://127.0.0.1:8000/health` retorna
`{"status":"ok","service":"veritasbr-api","version":"0.1.0"}`.

## Verificações

```bash
ruff check .
pytest
```

## Configuração

Variáveis de ambiente opcionais, com defaults seguros e sem segredo,
`VERITASBR_API_NAME`, `VERITASBR_API_VERSION`, `VERITASBR_API_HOST` e
`VERITASBR_API_PORT`. Veja `.env.example` na raiz do repositório.

Este esqueleto não está publicado e não provisiona banco nem fornecedor
novo. Produção depende de fornecedor aprovado, conforme a ADR 0004.
