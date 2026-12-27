# Dados territoriais e população municipal — Censo 2022

## Endpoints públicos do VERITAS

A interface consome endpoints próprios hospedados como funções serverless na Vercel:

| Endpoint | Conteúdo |
| --- | --- |
| `/api/v1/territorio/malha` | GeoJSON municipal do IBGE, com código IBGE normalizado em `veritas_code`. |
| `/api/v1/territorio/municipios` | Cadastro municipal com nome, UF e código IBGE. |
| `/api/v1/indicadores/populacao?year=2022` | População residente municipal do Censo 2022. |

Os endpoints aceitam somente GET, validam a resposta upstream e retornam erro 502 quando a fonte oficial falha. As respostas usam cache HTTP da plataforma Vercel (`s-maxage=86400`, `stale-while-revalidate=604800`). Não há credenciais no navegador.

## Fontes e conceitos

### Território e localidades
- Fonte: IBGE, API de Malhas e API de Localidades.
- Nível territorial: municípios.
- Identificador de relacionamento: código IBGE de sete dígitos.
- A geometria só é publicada após validação de GeoJSON e cobertura mínima de 5.000 feições com código municipal válido.

### População
- Fonte: IBGE, Censo Demográfico 2022, SIDRA, tabela 4709.
- Variável 93: população residente.
- Nível territorial: município (N6).
- Período: 2022.
- Data de referência censitária: 1º de agosto de 2022.
- API SIDRA: https://apisidra.ibge.gov.br/values/t/4709/n6/all/v/93/p/2022
- Tabela oficial: https://sidra.ibge.gov.br/tabela/4709
- Unidade: habitantes.

## Regras editoriais e técnicas
- O código IBGE é a chave de relacionamento; nomes não são usados para cruzamentos.
- Censo 2022 não é estimativa anual. Não misturar as séries.
- O valor deve sempre aparecer junto do conceito, ano, data de referência e fonte.
- Valores ausentes não são estimados ou preenchidos artificialmente.
- A indisponibilidade de dados complementares não deve impedir a renderização do mapa.
- Cada endpoint informa fonte, URL, identificador, nível territorial, horário de coleta e cobertura em `metadata.coverage`.
- A API não persiste cópias históricas dos arquivos brutos nesta etapa; o cache HTTP reduz chamadas repetidas, mas não substitui armazenamento histórico.

## Cobertura nos metadados

Cada endpoint publica `metadata.coverage`, calculado na coleta, sem remover nem mudar o significado dos campos que já existiam:

- `status`: `complete`, `partial` ou `unverified`.
- `referenceUniverse`, `referenceSource` e `referenceSourceUrl`: em relação a quê a cobertura é medida. Para malha e população, o universo de referência é o cadastro de municípios da API de Localidades do IBGE. Para o próprio cadastro, a referência é a resposta da fonte, e a completude dela em relação ao universo real de municípios não é verificada de forma independente nesse endpoint.
- `referenceCount` e `returnedCount`: tamanho do universo de referência e quantidade retornada pelo endpoint.
- `missingCount`, `missingCodes` e `missingMunicipalities`: municípios do cadastro ausentes no conjunto retornado, com código, nome e UF vindos do cadastro.
- `unexpectedCount` e `unexpectedCodes`: códigos retornados que não constam no cadastro de referência.
- `limitation`: o que a ausência significa e o que não é afirmado.

Malha e população consultam o cadastro de referência em paralelo à fonte principal. Se essa consulta complementar falhar, o dado principal continua publicado e a cobertura sai como `unverified`, com contagens de referência e de ausentes nulas: cobertura não verificada nunca deve ser lida como completa. Município ausente não recebe geometria nem população estimada ou preenchida, e a causa de uma ausência na fonte oficial não é afirmada sem verificação.

Divergência conhecida, revalidada contra as fontes oficiais em 27/12/2026: o cadastro tem 5.571 municípios, a malha tem 5.570 feições e a população do Censo 2022 tem 5.570 registros. O único divergente é 5101837, Boa Esperança do Norte (MT), presente no cadastro e ausente na malha e na população, ou seja, cobertura parcial de 5.570 de 5.571 nesses dois conjuntos. A causa oficial da ausência não foi verificada. Como a divulgação é calculada a cada coleta, uma correção na fonte aparece nos metadados sem mudança de código.

## Limitações e próxima evolução
A primeira versão oferece malha municipal, cadastro territorial e população do Censo 2022. Estimativas anuais, séries históricas e outros indicadores serão integrados separadamente, com ano, data de referência, conceito e metodologia próprios.
