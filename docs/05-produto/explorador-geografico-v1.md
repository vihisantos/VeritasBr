# Explorador geográfico — primeira entrega

## Escopo
A homepage passa a priorizar a exploração territorial, com mapa interativo MapLibre GL, busca por município e página individual por código IBGE.

## Fontes
- Malha municipal: API de Malhas do IBGE, nível país com recorte intrarregional de município, qualidade mínima, TopoJSON compacto (`formato=application/json`).
  - https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?intrarregiao=municipio&qualidade=minima&formato=application/vnd.geo+json
- Cadastro de municípios: API de Localidades do IBGE.
  - https://servicodados.ibge.gov.br/api/v1/localidades/municipios

## Como a visualização funciona
- A geometria municipal é carregada em TopoJSON compacto, convertido no navegador para GeoJSON a partir do serviço do IBGE.
- O cadastro de localidades é associado pelo código oficial de sete dígitos; o nome não é usado como chave.
- O mapa usa extrusão 3D apenas como recurso de visualização. A altura não representa altitude, população, orçamento ou qualquer indicador.
- A busca e a página de perfil consultam o cadastro oficial do IBGE.
- A página municipal ainda é uma estrutura inicial; indicadores socioeconômicos, eleitorais, fiscais e de gestão não foram integrados nesta entrega.

## Limites conhecidos
- O mapa depende de disponibilidade da API do IBGE e do provedor de mapa base CARTO.
- A malha de referência 2025 do IBGE possui 5.569 municípios, além de outros geocódigos territoriais (como DF, Fernando de Noronha e áreas operacionais). Por isso, o total de feições cartográficas não deve ser apresentado como contagem simples de municípios.
- A interface ainda não contém bandeiras ou brasões municipais. Não serão exibidos símbolos sem fonte oficial validada.
- População não é exibida até a integração de dados com ano, tipo de levantamento e fonte explícitos.

## Próximas etapas
1. Validar visualmente o carregamento e o desempenho da malha completa.
2. Preparar camadas progressivas por UF e níveis de detalhe.
3. Integrar população com Censo 2022 e estimativas anuais, preservando referência temporal e fonte.
4. Criar a ficha municipal com fontes, indicadores, gestores e histórico documentado.
