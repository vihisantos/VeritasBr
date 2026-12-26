# Arquitetura inicial — visão de contexto

**Identificador:** VB-DOC-007  
**Status:** Diretriz preliminar; decisões técnicas sujeitas a protótipo e ADRs.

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

## Decisões pendentes

- Monólito modular ou serviços separados.
- Estratégia de autenticação e autorização.
- Hospedagem e residência de dados.
- Provedor de busca.
- Política de preservação documental.
- Licenças e condições de reutilização de dados.
- Modelo de API pública.
- Estratégia de observabilidade e recuperação.

Cada decisão relevante deverá ser registrada como Architecture Decision Record (ADR).
