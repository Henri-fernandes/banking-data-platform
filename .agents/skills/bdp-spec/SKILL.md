---
name: bdp-spec
description: 'Preparar ou revisar especificações de demandas da Banking Data Platform, delimitando escopo, critérios e autorização antes da implementação. Não usar por padrão para correções pequenas de grafia.'
---

# Especificar uma demanda

Use esta skill para transformar uma demanda identificada em uma especificação revisável, preservando as decisões do responsável.

1. Confira Git e alterações existentes. Leia [AGENTS.md](../../../AGENTS.md) e a especificação da demanda para determinar o que já está autorizado.
2. Identifique problema, responsável e resultado esperado. Consulte [entrada de uma demanda](../../../docs/development.md#entrada-de-uma-demanda) e [especificações e evidências](../../../docs/development.md#especificações-e-evidências). Pergunte apenas o que faltar para uma decisão relevante; aproveite respostas já dadas.
3. Reutilize a especificação existente quando a tarefa for sua revisão. Para demanda nova, escolha um nome livre em specs/. Consulte [arquitetura](../../../docs/architecture.md) somente ao decidir responsabilidades, interfaces, camadas ou tecnologias.
4. Distinga requisitos recebidos, fatos observados, hipóteses e propostas. Regras financeiras devem ter autoria e versão recebidas; registre lacunas sem inventar fórmulas, fontes ou prioridades.
5. Escreva uma proposta proporcional: problema e objetivo, autorização vigente, escopo e exclusões, alternativas quando relevantes, arquivos afetados, critérios verificáveis, verificações previstas, dependências e próxima ação permitida. Atualize o documento em vez de duplicar conteúdo já mantido em outra fonte.
6. Confira conteúdo, referências e escopo do diff. Apresente as decisões e pendências ao responsável antes de implementar o que ainda não foi aprovado.

Conclua com uma especificação em specs/ ou uma proposta de revisão no formato solicitado pelo usuário, identificando o documento existente e os pontos alterados. Diferencie revisão do executor de revisão independente, conforme [avaliação e handoff](../../../docs/development.md#avaliação-e-handoff).

A skill não inicia a implementação nem concede autorização para ações Git. Uma correção rotineira já delimitada pode ser atendida diretamente, sem abrir outra demanda ou impor um ciclo completo de planejamento.
