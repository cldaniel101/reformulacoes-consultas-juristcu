# Integração do pacote ao repositório e Notion (registro histórico arquivado)

> **Nota de arquivo (01/12/2026):** este documento foi o roteiro operacional
> usado para integrar a revisão humana G2/G3 (commit `ff2d649`). Ele está
> preservado apenas como histórico; **não contém instruções ativas** nem reflete
> a estrutura atual de pastas. Para instruções ativas e estado atual, consulte
> [`../../AGENTS.md`](../../AGENTS.md) e
> [`../metodologia/decisoes.md`](../metodologia/decisoes.md).

Repositório: `cldaniel101/reformulacoes-consultas-juristcu`. Última revisão conhecida nesta conversa: `a9c40a4671899fa1fbe32b63cd8e3c3722d512da` (não reconfirmada nesta etapa devido à indisponibilidade do conector).

Copiar os quatro arquivos da pasta `docs/` deste pacote para `docs/` do repositório, sem sobrescrever a triagem original. Antes de editar, consultar `AGENTS.md`, `README.md`, `docs/decisoes.md`, `docs/protocolo-experimental.md`, `docs/pareamento-g2-g3.md` e o estado Git atual. Integrar de forma localizada, preservando alterações mais recentes.

- `README.md`: atualizar contagens (37/13 assistida, 46/4 humana, quatro novas aprovadas); marcar revisão humana, novas variantes e elegibilidade curta concluídas; linkar histórico e CSVs; manter conjunto completo pendente.
- `docs/decisoes.md`: acrescentar entrada datada de 01/12/2026 com as decisões e validação humana, linkar histórico; atualizar pendências; não sobrescrever histórico.
- `docs/protocolo-experimental.md`: preservar v0.4 e suas decisões, registrar estado de preparação atualizado (50 curtas, 46 cruzada, 37 concordantes); os 100 textos adicionais e o manifesto final continuam pendentes. Atualizar itens correspondentes do checklist. Não inventar execução.
- `docs/dataset.md`: linkar evidência humana e manifesto, manter as limitações de origem e cobertura.
- `docs/pareamento-g2-g3.md` e `src/robustez_recuperacao/query_pairing.py`: preservar tabela de triagem assistida e ajustar texto de status que dizia que a validação humana estava pendente; se o documento for gerado automaticamente, atualizar também o gerador e verificar reprodução. Não confundir classificações assistidas com as humanas. Atualizar testes se necessários.
- `AGENTS.md`: registrar estado atual e indicar que os CSVs humanos são registros imutáveis; próximas tarefas são procedimentos e variantes coloquiais/ortográficas, além do piloto e avaliador.
- `results/README.md`: indicar amostras elegíveis, ausência de resultados e referência ao manifesto. Não alterar experimentos já implementados sem necessidade.
- Conferir IDs, contagens, hashes dos CSVs, `git diff --check`, executar testes existentes e revisar alterações. Somente após confirmação, criar commit e atualizar branch conforme o fluxo do usuário. Mensagem sugerida: `docs: registra validação humana G2/G3 e elegibilidade experimental`.
- No Notion, usar a página Guia e checklist — TCC I 2026.2 (`40dff85e-ba7d-8145-b054-d3736ea034e1`): inserir histórico ou link para subpágina; atualizar a subseção “Validação do pareamento das consultas e ameaças à validade experimental”, distinguindo proposta inicial de decisão confirmada. Marcar somente as tarefas metodológicas e de validação concluídas; preservar os demais itens administrativos e técnicos. Não marcar integração externa como feita até verificar a gravação.
