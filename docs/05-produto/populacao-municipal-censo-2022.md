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
- Cada endpoint informa fonte, URL, identificador, nível territorial e horário de coleta.
- A API não persiste cópias históricas dos arquivos brutos nesta etapa; o cache HTTP reduz chamadas repetidas, mas não substitui armazenamento histórico.

## Limitações e próxima evolução
A primeira versão oferece malha municipal, cadastro territorial e população do Censo 2022. Estimativas anuais, séries históricas e outros indicadores serão integrados separadamente, com ano, data de referência, conceito e metodologia próprios.
