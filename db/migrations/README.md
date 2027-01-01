# Migrações do banco

Migrações em SQL puro, numeradas em ordem de aplicação, sem ferramenta
nova e sem banco provisionado. O PostgreSQL do `compose.yaml` é somente
para desenvolvimento local; produção depende de fornecedor aprovado por
Vitor, conforme a ADR 0004.

Os schemas previstos no modelo lógico de `docs/03-dados` são `bruto`,
`normalizado`, `editorial` e `publico`. A primeira migração cria só
`bruto` e `normalizado`, o recorte da ingestão inicial; `editorial`,
da revisão e aprovação com evidência, e `publico`, da camada de
leitura pública, entram nas issues seguintes da Etapa 1 e ainda não
existem no banco. Este diretório existia vazio antes da primeira
migração justamente para reservar o lugar das migrações numeradas sem
antecipar schema nenhum.

## Lista

- `0001_entes_federativos.sql`, issue #11. Recorte mínimo do modelo
  lógico de `docs/03-dados` para a primeira ingestão: execução de coleta
  em `bruto.ingestion_runs` e, em `normalizado`, registro central de
  identidade, unidades territoriais versionadas, identificadores
  externos com emissor e relações de hierarquia. Nenhuma versão nasce
  aprovada; evidências, transformações, catálogo de fontes e camada
  pública entram nas issues seguintes da Etapa 1.

## Como aplicar localmente

```bash
docker compose up -d db
psql "postgresql://veritasbr_dev@localhost:5432/veritasbr_dev" \
  -f db/migrations/0001_entes_federativos.sql
```

A senha é a variável local `POSTGRES_PASSWORD` do seu `.env`, só de
desenvolvimento. A carga inicial dos entes é gerada por
`apps/api/app/ingestion/ibge_localidades.py`, ver
`docs/03-dados/cadastro-entes-federativos.md`.
