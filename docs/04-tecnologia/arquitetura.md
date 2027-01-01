# Arquitetura inicial — visão de contexto

**Identificador:** VB-DOC-007  
**Status:** Diretriz preliminar; as decisões técnicas pendentes foram resolvidas nas ADRs 0001 a 0009, aprovadas por Vitor uma por vez, 0001 a 0003 em 29/12/2026 e 0004 a 0009 em 01/01/2027. Fornecedor, custo e números que as ADRs deixaram em aberto continuam dependendo de decisão própria dele.

## Objetivos arquiteturais

- Rastreabilidade de cada informação publicada.
- Separação entre ingestão, validação, armazenamento e publicação.
- Histórico temporal e proveniência.
- Modularidade entre domínios.
- Segurança e privacidade desde a concepção.
- Acessibilidade e desempenho.
- Possibilidade de auditoria e reprodução de transformações.
- Evolução gradual sem antecipar complexidade desnecessária.

## Stack candidata

| Camada | Opção inicial |
|---|---|
| Web | Next.js + TypeScript |
| Interface | Tailwind CSS |
| API | Python + FastAPI |
| Banco relacional | PostgreSQL |
| Autenticação | Supabase Auth |
| Cache | Redis |
| Busca | Meilisearch ou OpenSearch |
| Mapas | MapLibre + OpenStreetMap |
| Gráficos | Apache ECharts |
| ETL e análise | Python |
| Documentos | Object Storage compatível com S3 |
| Infraestrutura | Cloudflare e Vercel, a validar |

A seleção final dependerá de custo, licenças, portabilidade, segurança, limites operacionais e capacidade de manutenção.

## Domínios funcionais previstos

- Identidade e acesso.
- Catálogo de fontes e evidências.
- Ingestão e qualidade de dados.
- Finanças públicas.
- Território e entes federativos.
- Pessoas públicas, mandatos e partidos.
- Legislação e jurisprudência.
- Processos e auditorias.
- Indicadores e séries históricas.
- Relações internacionais.
- Publicação editorial e checagem.
- Comunidade e rede social futura.

## Modelo de proveniência

Informações publicadas deverão apontar para registros de fonte e evidência. A plataforma deverá manter distinção entre dado bruto, dado transformado, interpretação editorial e conteúdo apresentado ao público. Transformações relevantes terão versão, data, parâmetros e origem documentados.

## Rede social futura

A arquitetura deverá prever identidade de usuário, consentimentos, papéis, permissões, denúncias, moderação, bloqueios, auditoria e políticas de retenção. Isso não significa lançar feed ou comentários na primeira versão. O desenho deverá evitar que a futura comunidade tenha acesso indevido a dados internos ou ferramentas editoriais.

## Segurança e operação

Adotar menor privilégio, gestão segura de segredos, autenticação forte para funções administrativas, logs protegidos, backups testados, monitoramento, resposta a incidentes e revisão de dependências. Não armazenar dados sensíveis sem necessidade e base legal definida.

## Decisões resolvidas em ADR

- Modelo de dados e proveniência, [ADR 0001](adr/0001-modelo-de-dados-e-proveniencia.md), aprovada em 29/12/2026.
- Monólito modular ou serviços separados, [ADR 0002](adr/0002-monolito-modular.md), aprovada em 29/12/2026.
- Estratégia de autenticação e autorização, [ADR 0003](adr/0003-autenticacao-e-autorizacao.md), aprovada em 29/12/2026.
- Hospedagem e residência de dados, [ADR 0004](adr/0004-hospedagem-e-residencia-de-dados.md), aprovada em 01/01/2027.
- Provedor de busca, [ADR 0005](adr/0005-provedor-de-busca.md), aprovada em 01/01/2027.
- Política de preservação documental, [ADR 0006](adr/0006-preservacao-documental.md), aprovada em 01/01/2027.
- Licenças e condições de reutilização de dados, [ADR 0007](adr/0007-licencas-e-reutilizacao.md), aprovada em 01/01/2027.
- Modelo de API pública, [ADR 0008](adr/0008-api-publica.md), aprovada em 01/01/2027.
- Estratégia de observabilidade e recuperação, [ADR 0009](adr/0009-observabilidade.md), aprovada em 01/01/2027.

Cada decisão relevante nova deverá ser registrada como Architecture Decision Record (ADR), uma por vez, com aprovação explícita de Vitor; o merge do documento, sozinho, não conta como aprovação.
