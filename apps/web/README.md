# Veritas Brasil, web

Esqueleto web da Etapa 1, Next.js com App Router, TypeScript strict e
Tailwind CSS. Sem login, sem fonte externa direta e sem telemetria ou
rastreamento de leitor.

Rotas públicas estáticas, issue #14: `/` (início), `/metodologia` e
`/correcoes`, resumindo os documentos do repositório sem criar regra
nova. Registro em
`docs/04-tecnologia/paginas-publicas-metodologia-fontes-correcoes.md`.

Catálogo público de fontes, issue #12: `/fontes` e a ficha por fonte
`/fontes/[slug]` consomem no servidor `GET /fontes`, `GET
/fontes/{slug}` e o rótulo da fonte aprovada da API própria já
existente, com validação estrita do catálogo conhecido, só IBGE
Localidades aprovada com cobertura parcial 5.570 de 5.571 e Brasília
nomeada, conjuntos do TSE inventariados e não aprovados explícitos e
nenhum rótulo de dado publicado sem proveniência. Sem API configurada
ou com resposta fora do contrato, a página mantém a política de
fontes e declara o catálogo ao vivo indisponível, sem exibir status
de memória. A ficha mostra escopo, licença ou motivo de ausência,
periodicidade ou motivo de ausência e limitações conhecidas como estão
no catálogo, fonte não aprovada nunca sugere dado publicado dela, e
slug inválido ou fora do catálogo tem estado próprio sem inventar
fonte. Registro em `docs/03-dados/interface-publica-fontes.md`.

Busca pública de entes, issue #14: `/busca`, formulário GET que
funciona sem JavaScript, consultando no servidor a lista `GET /entes`
da API pública de entes já existente, sem provedor novo, sem ranking e
sem pontuação, com proveniência e cobertura parcial 5.570 de 5.571 com
Brasília nomeada ao lado do resultado. Sem API configurada, a busca
mostra dado indisponível. Busca sobre dados ingeridos além do
cadastro e canal de contestação seguem follow-ups da #14.

Rota pública estática, issue #15: `/piloto`, recorte territorial do
piloto na região imediata de Piracicaba segundo a API de Localidades
do IBGE, retrato datado conferido ao vivo em 01/01/2027, com os 11
municípios, a fonte oficial e o indicador de cobertura em estado
desconhecido, sem percentual enquanto o numerador não for medido.
Registro em `docs/03-dados/piloto-territorial.md`. A página não
consulta fonte externa em tempo de execução, exibe o retrato datado e
declara isso.

## Como rodar localmente

Pré-requisito, Node.js 22 ou superior.

```bash
cd apps/web
npm ci
npm run dev
```

A página inicial fica em http://localhost:3000 e declara que é um
esqueleto em construção, com o recorte do piloto e as páginas de
entes federativos como dados publicados nesta base, estas últimas
mostrando dado indisponível enquanto a API de entes não estiver
configurada.

## Verificações

```bash
npm run lint
npm run typecheck
npm run build
npm run start
```

## Limites deste esqueleto

- Leitura pública sem conta, conforme a ADR 0003. Não há área interna nem
  autenticação nesta base.
- Sem banco nem serviço externo direto. As únicas chamadas são à API
  pública própria, entes, busca e fontes, somente no servidor e
  somente quando VERITASBR_API_BASE_URL estiver configurada, ver
  .env.example.
- Este esqueleto não está publicado. A produção atual segue na raiz do
  repositório e não foi tocada por esta entrega.
