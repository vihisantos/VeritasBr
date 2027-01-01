# Veritas Brasil, web

Esqueleto web da Etapa 1, Next.js com App Router, TypeScript strict e
Tailwind CSS. Sem funcionalidade de negócio, sem busca, sem login, sem
fonte externa e sem telemetria ou rastreamento de leitor.

## Como rodar localmente

Pré-requisito, Node.js 22 ou superior.

```bash
cd apps/web
npm ci
npm run dev
```

A página inicial fica em http://localhost:3000 e declara que é um
esqueleto em construção, sem dado publicado nesta base ainda.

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
- Nenhuma chamada a API, banco ou serviço externo.
- Este esqueleto não está publicado. A produção atual segue na raiz do
  repositório e não foi tocada por esta entrega.
