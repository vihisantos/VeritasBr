# Esqueleto da Etapa 1, issue #10

## O que é

A base técnica mínima da Etapa 1, sem funcionalidade de negócio. Web em
Next.js com TypeScript strict e Tailwind, API em Python com FastAPI,
PostgreSQL apenas local para desenvolvimento e ambientes descritos. A
CI com testes e lint está desenhada e validada localmente, mas o arquivo
do workflow ainda não entrou no repositório, ver a seção CI abaixo, e a
issue #10 segue aberta por isso. As ADRs 0001 a 0009, aprovadas por Vitor, 0001 a 0003
em 29/12/2026 e 0004 a 0009 em 01/01/2027, são a direção e as condições
deste esqueleto.

## O que não é

Não é produto, não publica dado, não coleta nada e não substitui o site
atual. A raiz em produção não foi tocada por esta entrega, `index.html`,
`app.js`, `api/v1`, `package.json` da raiz, `tests` e os documentos
existentes seguem como estavam. O esqueleto não está publicado, nenhum
deploy dele foi feito e nenhum domínio foi apontado para ele.

## Estrutura

- `apps/web`, Next.js App Router. Página inicial em pt-BR, acessível,
  declarando que é um esqueleto em construção, que nenhum dado é
  publicado nesta base ainda e listando os princípios do projeto. Sem
  busca, sem login, sem fonte externa, sem imagem externa e sem
  telemetria ou rastreamento de leitor, conforme a ADR 0009.
- `apps/api`, FastAPI com app factory e uma única rota, `GET /health`,
  retornando status, nome do serviço e versão. Documentação interativa e
  OpenAPI desabilitados, nenhuma rota de escrita e nenhuma dependência
  de banco no health. API pública formal não é prometida, conforme a
  ADR 0008.
- `compose.yaml`, PostgreSQL somente para desenvolvimento local, imagem
  pinada por major, porta com bind só em `127.0.0.1`, credenciais por
  variáveis de ambiente com defaults apenas locais e rotulados como
  só-dev, healthcheck e volume nomeado.
- `.env.example`, variáveis de web, API e banco local, sem nenhum segredo
  real. Produção depende de fornecedor aprovado por Vitor, conforme a
  ADR 0004.
- `db/migrations`, vazio de propósito. Nenhuma migração existe ainda, os
  schemas bruto, normalizado, editorial e público da ADR 0001 entram nas
  issues seguintes.
- CI, ainda sem arquivo no repositório. O workflow desenhado roda em
  pull request e em push na main, com permissão somente de leitura e
  jobs separados para a suíte existente da raiz, para a web e para a
  API, sem segredo e sem deploy, mas a integração que publica neste
  repositório não tem permissão de workflows e o GitHub recusou a
  criação de `.github/workflows/ci.yml` em 01/01/2027. Entra quando
  Vitor conceder essa permissão ou adicionar o arquivo.
- `docs/04-tecnologia/registro-licencas.md`, registro único de licenças
  das dependências diretas novas, conforme a ADR 0007.

## Como rodar cada parte localmente

Web, Node.js 22 ou superior.

```bash
cd apps/web
npm ci
npm run dev
```

API, Python 3.12 ou superior.

```bash
cd apps/api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
curl http://127.0.0.1:8000/health
```

Banco local de desenvolvimento, opcional neste esqueleto, porque nada
consome banco ainda.

```bash
docker compose up -d db
```

## Ambientes

- Desenvolvimento, tudo local, web na porta 3000, API em `127.0.0.1:8000`
  e PostgreSQL local pelo compose, com credenciais só-dev.
- Produção, a atual segue na raiz do repositório, publicada na Vercel. O
  esqueleto não tem ambiente de produção próprio. Nenhum fornecedor,
  banco ou object storage novo foi contratado ou provisionado. Quando a
  Etapa 1 for ao ar, fornecedor, custo e números em aberto voltam para
  decisão de Vitor, com residência no Brasil para as classes internas e
  pessoais e a Vercel seguindo para web e leitura pública, conforme a
  ADR 0004.

## CI, pendente de permissão

O workflow está desenhado e os comandos dele foram executados e
aprovados localmente neste ciclo, mas o arquivo
`.github/workflows/ci.yml` ainda não está no repositório, pela recusa
de permissão registrada na estrutura acima. Enquanto ele não entrar,
não há CI rodando neste repositório e a issue #10 não fecha. Quando
entrar, são três jobs independentes. Testes existentes da raiz com Node 22 e
`npm test`, sem instalar dependência. Web com `npm ci` em `apps/web`,
lint, typecheck e build. API com Python 3.12, instalação de
`apps/api/requirements-dev.txt`, ruff e pytest. Actions oficiais
pinadas por major, permissão `contents: read`, nenhum segredo e nenhum
deploy no workflow.

## O que ficou fora de propósito

- Autenticação e área interna. Leitura pública sem conta e aplicação
  interna fechada por padrão, ainda sem autenticação, conforme a
  ADR 0003.
- Banco provisionado e qualquer fornecedor novo, conforme a ADR 0004.
- Busca, ingestão, catálogo de fontes e qualquer funcionalidade de
  negócio.
- Domínio próprio do esqueleto e deploy do esqueleto.
- Telemetria e rastreamento de leitor, conforme a ADR 0009.
- API pública formal prometida, conforme a ADR 0008.

## Relação com as ADRs

Monólito modular, ADR 0002, web e API como partes do mesmo repositório e
do mesmo produto, sem microsserviços. Leitura pública sem conta e
interno fechado por padrão, ADR 0003. Nenhum fornecedor novo sem
aprovação, ADR 0004. Registro único de licenças como gate antes de
dependência nova, ADR 0007, cumprido no registro ao lado deste
documento. Sem promessa de API pública formal, ADR 0008. Sem telemetria
de leitor, ADR 0009. Schemas da ADR 0001 aguardam as próximas issues.

## Próximas issues

Na ordem da fila da Etapa 1, #11 a #15, entes federativos, catálogo de
fontes, ingestão federal, busca e metodologia e piloto territorial,
conforme a épica #5. Cada uma entra sobre este esqueleto com escopo
próprio, sem atropelar os gates das ADRs aprovadas.
