# Migrações do banco

Nenhuma migração existe ainda. Este diretório nasce vazio de propósito no
esqueleto da issue #10, sem SQL criado agora.

Os schemas bruto, normalizado, editorial e público previstos na ADR 0001
entram nas issues seguintes da Etapa 1, junto do modelo de dados e da
proveniência. Criar tabela antes do modelo aprovado seria inventar
estrutura sem decisão registrada.

O PostgreSQL do `compose.yaml` é somente para desenvolvimento local.
Nenhum banco foi provisionado e produção depende de fornecedor aprovado
por Vitor, conforme a ADR 0004.
