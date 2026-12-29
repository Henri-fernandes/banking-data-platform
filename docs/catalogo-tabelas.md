# Catálogo de tabelas e views

Inventário conferido no Unity Catalog em 29/12/2026. A tabela reúne **160 objetos publicados**, com **138 tabelas gerenciadas** e **22 views**. O nome completo identifica o catálogo, o schema e o objeto. O grão indica o que uma linha representa.

[Mapa do Unity Catalog](mapa-unity-catalog.html) · [Dicionário de colunas da Gold](dicionario-gold.md)

| Objeto | Tipo | O que uma linha representa | Por que existe e o que agrega |
| --- | --- | --- | --- |
| `raw.ingestao.artefato` | Tabela gerenciada | Um artefato original — captura das UFs do IBGE e arquivos de cadastro sintético | Permite reconstruir as publicações cadastrais e localizar a referência geográfica usada. |
| `raw.ingestao.boletos` | Tabela gerenciada | Um artefato original de boletos | Preserva os CSVs de boletos, eventos e liquidações para conferência e reprocessamento. |
| `raw.ingestao.canais` | Tabela gerenciada | Um artefato original — cadastro de canais e vínculos de movimentos e propostas | Preserva a evidência do canal informado para cada evento. |
| `raw.ingestao.cartoes` | Tabela gerenciada | Um artefato original de cartões | Preserva os três CSVs de cartões, transações e eventos do ciclo de vida. |
| `raw.ingestao.consorcios` | Tabela gerenciada | Um artefato de origem de consórcios | Preserva os CSVs de grupos, cotas, assembleias e contemplações. |
| `raw.ingestao.conta` | Tabela gerenciada | Um artefato original — arquivos de contas e titularidade | Preserva as contas por produto e os vínculos originais com clientes. |
| `raw.ingestao.credito` | Tabela gerenciada | Um artefato original — modalidades, contratos, parcelas e pagamentos | Permite rastrear os registros centrais de crédito até a origem. |
| `raw.ingestao.credito_evento` | Tabela gerenciada | Um artefato original — tipos de garantia, garantias, renegociações e cobranças | Mantém a evidência dos eventos vinculados a contratos e parcelas. |
| `raw.ingestao.credito_originacao` | Tabela gerenciada | Um artefato original — propostas, decisões e vínculos com contratos | Preserva o histórico de originação informado. |
| `raw.ingestao.credito_recebimento` | Tabela gerenciada | Um artefato original — recebimentos e alocações | Permite reprocessar a conciliação dos valores com os pagamentos por parcela. |
| `raw.ingestao.estornos` | Tabela gerenciada | Um artefato original — motivos e eventos de estorno | Mantém o valor, a data e a associação informados na origem. |
| `raw.ingestao.investimentos` | Tabela gerenciada | Um artefato original de investimentos | Preserva os CSVs de produtos, aplicações e resgates para auditoria e reprocessamento. |
| `raw.ingestao.meios` | Tabela gerenciada | Um artefato original — meios de pagamento e seus vínculos com recebimentos | Preserva a classificação de Pix, boleto e débito em conta usada no lote. |
| `raw.ingestao.movimento` | Tabela gerenciada | Um artefato original — arquivo de movimentos das contas | Permite conferir os lançamentos publicados. |
| `raw.ingestao.pix` | Tabela gerenciada | Um artefato original do lote Pix | Preserva os CSVs de transferências, eventos e devoluções para conferência e reprocessamento. |
| `raw.ingestao.produto` | Tabela gerenciada | Um artefato original — cadastro sintético de conta corrente e poupança | Mantém a versão dos códigos de produto usada pelo cadastro de contas. |
| `raw.ingestao.rede` | Tabela gerenciada | Um artefato original — regionais, filiais e vínculos conta–filial | Preserva a estrutura organizacional usada para atribuir as contas. |
| `raw.ingestao.seguros` | Tabela gerenciada | Um artefato original de seguros | Preserva os CSVs de produtos, apólices e avisos de sinistro para conferência e reprocessamento. |
| `raw.ingestao.sgs` | Tabela gerenciada | Um artefato original — capturas de séries do Banco Central | Permite verificar valores, fontes e recortes das séries públicas. |
| `raw.ingestao.tesouraria` | Tabela gerenciada | Um artefato original — carteiras, instrumentos, operações e posições | Separa a origem das operações executadas da origem das posições informadas. |
| `bronze.boletos.boleto` | Tabela gerenciada | Um registro de boleto no arquivo de origem | Mantém os identificadores, as datas e o valor nominal recebidos. |
| `bronze.boletos.evento_boleto` | Tabela gerenciada | Um registro de evento no arquivo de origem | Preserva o vínculo com o boleto, o tipo e a data do evento. |
| `bronze.boletos.liquidacao` | Tabela gerenciada | Um registro de liquidação no arquivo de origem | Preserva as datas e o valor liquidado informados. |
| `bronze.cadastro.canal` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.cadastro.canal`. |
| `bronze.cadastro.cliente` | Tabela gerenciada | Um registro de cliente por artefato de origem | Preserva o cadastro recebido e alimenta a publicação que associa cada cliente à UF. |
| `bronze.cadastro.conta` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.cadastro.conta`. |
| `bronze.cadastro.conta_filial` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.cadastro.conta_filial`. |
| `bronze.cadastro.conta_titular` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.cadastro.conta_titular`. |
| `bronze.cadastro.filial` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.cadastro.filial`. |
| `bronze.cadastro.produto` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.cadastro.produto`. |
| `bronze.cadastro.regional` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.cadastro.regional`. |
| `bronze.cartoes.cartao` | Tabela gerenciada | Um registro de cartão no artefato de origem | Preserva os campos recebidos e a linhagem de `silver.cartoes.cartao`. |
| `bronze.cartoes.evento_cartao` | Tabela gerenciada | Um registro de evento de cartão no artefato de origem | Preserva os campos recebidos e a linhagem de `silver.cartoes.evento_cartao`. |
| `bronze.cartoes.transacao` | Tabela gerenciada | Um registro de transação de cartão no artefato de origem | Preserva os campos recebidos e a linhagem de `silver.cartoes.transacao`. |
| `bronze.consorcios.assembleia` | Tabela gerenciada | Um registro de assembleia no arquivo de origem | Preserva o grupo e a data informados para rastrear o evento. |
| `bronze.consorcios.contemplacao` | Tabela gerenciada | Um registro de contemplação no arquivo de origem | Preserva os identificadores e a forma declarada na fonte. |
| `bronze.consorcios.cota` | Tabela gerenciada | Um registro de cota no arquivo de origem | Mantém os campos de cliente, grupo e adesão recebidos. |
| `bronze.consorcios.grupo` | Tabela gerenciada | Um registro de grupo no arquivo de origem | Preserva o tipo de bem e a data de início informada. |
| `bronze.contas.movimento` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.contas.movimento`. |
| `bronze.contas.movimento_canal` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.contas.movimento_canal`. |
| `bronze.credito.alocacao` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.alocacao`. |
| `bronze.credito.cobranca` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.cobranca`. |
| `bronze.credito.contrato` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.contrato`. |
| `bronze.credito.decisao` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.decisao`. |
| `bronze.credito.estorno` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.estorno`. |
| `bronze.credito.garantia` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.garantia`. |
| `bronze.credito.meio_pagamento` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.meio_pagamento`. |
| `bronze.credito.modalidade` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.modalidade`. |
| `bronze.credito.motivo_estorno` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.motivo_estorno`. |
| `bronze.credito.pagamento` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.pagamento`. |
| `bronze.credito.parcela` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.parcela`. |
| `bronze.credito.proposta` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.proposta`. |
| `bronze.credito.proposta_canal` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.proposta_canal`. |
| `bronze.credito.proposta_contrato` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.proposta_contrato`. |
| `bronze.credito.recebimento` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.recebimento`. |
| `bronze.credito.recebimento_meio` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.recebimento_meio`. |
| `bronze.credito.renegociacao` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.renegociacao`. |
| `bronze.credito.tipo_garantia` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.credito.tipo_garantia`. |
| `bronze.investimentos.aplicacao` | Tabela gerenciada | Um registro de aplicação no arquivo de origem | Mantém os campos informados e a linhagem da aplicação. |
| `bronze.investimentos.produto` | Tabela gerenciada | Um registro de produto no arquivo de origem | Preserva o código e o nome de cada produto de CDB na fonte. |
| `bronze.investimentos.resgate` | Tabela gerenciada | Um registro de resgate no arquivo de origem | Mantém o valor e o vínculo informados na fonte. |
| `bronze.mercado.carteira` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.mercado.carteira`. |
| `bronze.mercado.instrumento` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.mercado.instrumento`. |
| `bronze.mercado.observacao` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.mercado.observacao`. |
| `bronze.mercado.operacao` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.mercado.operacao`. |
| `bronze.mercado.posicao` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.mercado.posicao`. |
| `bronze.mercado.serie` | Tabela gerenciada | Um registro da origem, identificado pelo artefato e pelo número da linha | Preserva os campos recebidos e permite rastrear ou reprocessar os registros de `silver.mercado.serie`. |
| `bronze.pix.devolucao` | Tabela gerenciada | Um registro de devolução no arquivo de origem | Mantém o valor, a data e o vínculo informados na fonte. |
| `bronze.pix.evento_transferencia` | Tabela gerenciada | Um registro de evento no arquivo de origem | Preserva o tipo, a data e a transferência informados. |
| `bronze.pix.transferencia` | Tabela gerenciada | Um registro de transferência no arquivo de origem | Preserva os identificadores de conta, as datas e os valores recebidos. |
| `bronze.referencia.uf` | Tabela gerenciada | Uma UF por artefato de referência | Preserva códigos e nomes do IBGE usados na validação das UFs de clientes e filiais. |
| `bronze.seguros.apolice` | Tabela gerenciada | Um registro de apólice no arquivo de origem | Mantém os campos e as datas de vigência recebidos. |
| `bronze.seguros.produto` | Tabela gerenciada | Um registro de produto no arquivo de origem | Preserva os códigos e nomes usados na origem das apólices. |
| `bronze.seguros.sinistro` | Tabela gerenciada | Um registro de aviso no arquivo de origem | Preserva o tipo e as datas de ocorrência e aviso informados. |
| `silver.boletos.boleto` | Tabela gerenciada | Um boleto por identificador | Liga o cliente pagador à conta beneficiária e disponibiliza emissão, vencimento e valor nominal. |
| `silver.boletos.evento_boleto` | Tabela gerenciada | Um evento de boleto por identificador | Permite consultar o histórico de registros, pedidos de baixa e revisões informadas. |
| `silver.boletos.liquidacao` | Tabela gerenciada | Uma liquidação por identificador | Liga o pagamento ao boleto e preserva as datas de pagamento e liquidação. |
| `silver.cadastro.canal` | Tabela gerenciada | Um canal por código | Padroniza os canais usados nos vínculos, como aplicativo e agência. |
| `silver.cadastro.cliente_uf` | View | Um cliente por publicação cadastral | Permite identificar PF/PJ e consultar a UF com a referência pública do IBGE. |
| `silver.cadastro.conta` | Tabela gerenciada | Uma conta por ID | Identifica a conta e seu produto. É o ponto de partida para movimentos, titulares e filiais. |
| `silver.cadastro.conta_filial` | Tabela gerenciada | Uma atribuição de filial por conta no recorte | Permite consultar a filial responsável e navegar até a regional. |
| `silver.cadastro.conta_titular` | Tabela gerenciada | Um vínculo entre conta e cliente | Representa contas conjuntas sem duplicar o cadastro de contas. |
| `silver.cadastro.filial` | Tabela gerenciada | Uma filial por código | Liga cada filial a uma regional e a uma UF. |
| `silver.cadastro.produto` | Tabela gerenciada | Um produto por código | Distingue conta corrente de poupança e padroniza seus códigos para os vínculos com contas. |
| `silver.cadastro.regional` | Tabela gerenciada | Uma regional por código | Permite agrupar filiais por estrutura organizacional. |
| `silver.cartoes.cartao` | Tabela gerenciada | Um cartão de débito por identificador | Liga a emissão do cartão à conta corrente e ao titular. |
| `silver.cartoes.evento_cartao` | Tabela gerenciada | Um evento do ciclo de vida do cartão | Permite consultar bloqueios, desbloqueios e cancelamentos registrados. |
| `silver.cartoes.transacao` | Tabela gerenciada | Uma compra informada por identificador | Permite consultar data, valor e moeda das compras vinculadas ao cartão. |
| `silver.consorcios.assembleia` | Tabela gerenciada | Uma assembleia por identificador | Disponibiliza a data e o grupo, inclusive para assembleias sem contemplação registrada. |
| `silver.consorcios.contemplacao` | Tabela gerenciada | Uma contemplação registrada por identificador | Vincula a cota à assembleia e preserva a forma informada, sorteio ou lance. |
| `silver.consorcios.cota` | Tabela gerenciada | Uma cota por identificador | Liga a adesão ao grupo e ao cliente da publicação cadastral de referência. |
| `silver.consorcios.grupo` | Tabela gerenciada | Um grupo por identificador | Identifica o grupo de veículo ou imóvel e seu início informado. |
| `silver.contas.movimento` | Tabela gerenciada | Um movimento por ID | Permite listar os movimentos informados por conta e data. |
| `silver.contas.movimento_canal` | Tabela gerenciada | Um canal informado por movimento | Permite identificar por qual canal o movimento foi registrado. |
| `silver.controle.publicacao` | Tabela gerenciada | Uma publicação cadastral por referência e revisão | Identifica o conjunto de fontes de cada publicação e permite consultar as três referências sem misturar versões. |
| `silver.credito.alocacao` | Tabela gerenciada | Um vínculo por pagamento do recorte | Permite rastrear quais pagamentos compõem um recebimento, inclusive em parcelas distintas. |
| `silver.credito.cobranca` | Tabela gerenciada | Uma ação de cobrança por ID | Permite acompanhar as ações registradas por parcela. |
| `silver.credito.contrato` | Tabela gerenciada | Um contrato por ID | Registra o valor contratado e ancora parcelas, garantias, cobranças por parcela e renegociações. |
| `silver.credito.decisao` | Tabela gerenciada | Um evento de decisão | Preserva o resultado informado e o histórico de decisões de cada proposta. |
| `silver.credito.estorno` | Tabela gerenciada | Um evento de estorno | Rastreia a data, o valor e o motivo informado até o recebimento original. |
| `silver.credito.garantia` | Tabela gerenciada | Uma garantia registrada | Identifica a garantia vinculada ao contrato e o tipo informado. |
| `silver.credito.meio_pagamento` | Tabela gerenciada | Um meio por código | Padroniza Pix, boleto e débito em conta para consultas. |
| `silver.credito.modalidade` | Tabela gerenciada | Uma modalidade por código | Padroniza a classificação compartilhada por propostas e contratos. |
| `silver.credito.motivo_estorno` | Tabela gerenciada | Um motivo de estorno por código | Padroniza as classificações usadas para descrever estornos. |
| `silver.credito.pagamento` | Tabela gerenciada | Um pagamento informado por ID | Identifica valores pagos por parcela, inclusive pagamentos em momentos diferentes. |
| `silver.credito.parcela` | Tabela gerenciada | Uma parcela prevista | Disponibiliza o cronograma de vencimentos e valores previstos por contrato. |
| `silver.credito.proposta` | Tabela gerenciada | Uma solicitação de crédito | Identifica cliente, modalidade e valor solicitado antes da contratação. |
| `silver.credito.proposta_canal` | Tabela gerenciada | Um canal informado por proposta | Permite agrupar a origem das solicitações por canal. |
| `silver.credito.proposta_contrato` | Tabela gerenciada | Um vínculo de origem por contrato | Liga o contrato à proposta e à decisão específica que consta no lote. |
| `silver.credito.recebimento` | Tabela gerenciada | Um recebimento original | Registra o valor recebido antes de consultar sua distribuição entre pagamentos. |
| `silver.credito.recebimento_meio` | Tabela gerenciada | Um meio informado por recebimento | Permite agrupar recebimentos pelo meio utilizado. |
| `silver.credito.renegociacao` | Tabela gerenciada | Uma renegociação informada | Permite consultar o histórico de renegociações de um contrato. |
| `silver.credito.tipo_garantia` | Tabela gerenciada | Um tipo de garantia por código | Padroniza os tipos usados no cadastro de garantias. |
| `silver.investimentos.aplicacao` | Tabela gerenciada | Uma aplicação por identificador | Liga o valor aplicado ao produto e ao cliente da publicação cadastral de referência. |
| `silver.investimentos.produto` | Tabela gerenciada | Um produto de investimento por código | Identifica os CDBs prefixado e pós-fixado usados nas aplicações. |
| `silver.investimentos.resgate` | Tabela gerenciada | Um evento de resgate por identificador | Registra a data, o valor informado e a aplicação de origem, inclusive quando uma aplicação tem vários resgates. |
| `silver.mercado.carteira` | Tabela gerenciada | Uma carteira de tesouraria | Identifica a carteira comum a operações e posições sintéticas. |
| `silver.mercado.instrumento` | Tabela gerenciada | Um instrumento por ID | Identifica o ativo, sua classe e a moeda de cotação. |
| `silver.mercado.observacao` | Tabela gerenciada | Uma observação por série e data | Mantém o valor público na unidade de origem e abastece os fatos de câmbio e juros. |
| `silver.mercado.operacao` | Tabela gerenciada | Uma operação de origem por ID | Registra compra ou venda, quantidade e preço informado por carteira e instrumento. |
| `silver.mercado.posicao` | Tabela gerenciada | Uma posição por carteira, instrumento e data | Mantém a quantidade da posição informada para conciliação ou análise futura. |
| `silver.mercado.serie` | Tabela gerenciada | Uma série pública por código SGS | Identifica a série, o indicador e a unidade dos valores publicados. |
| `silver.pix.devolucao` | Tabela gerenciada | Uma devolução por identificador | Vincula cada devolução à transferência original, inclusive quando há mais de uma devolução. |
| `silver.pix.evento_transferencia` | Tabela gerenciada | Um evento de processamento por identificador | Disponibiliza as ocorrências informadas e suas datas por transferência. |
| `silver.pix.transferencia` | Tabela gerenciada | Uma transferência Pix por identificador | Permite consultar o valor e as contas de origem e destino no lote sintético. |
| `silver.seguros.apolice` | Tabela gerenciada | Uma apólice por identificador | Liga a apólice a um produto e ao cliente da publicação cadastral de referência. |
| `silver.seguros.produto` | Tabela gerenciada | Um produto por código | Identifica os produtos residencial e vida usados no lote. |
| `silver.seguros.sinistro` | Tabela gerenciada | Um aviso de sinistro por identificador | Permite acompanhar os avisos por apólice e consultar as datas de ocorrência e comunicação. |
| `gold.auxiliar.dm_data` | Tabela gerenciada | Um dia civil | Fornece um calendário comum de janeiro a junho de 2026, com atributos de data para as consultas. |
| `gold.cadastro.dm_cliente` | View | Um cliente da publicação de 31/03/2026 | Oferece um cadastro de referência para consultas de conta e crédito. |
| `gold.cadastro.dm_produto` | View | Um produto por código | Disponibiliza conta corrente e poupança como dimensão de consulta. |
| `gold.contas.conta_titular` | View | Um vínculo conta–cliente | Disponibiliza a titularidade no grão adequado a contas conjuntas. |
| `gold.contas.dm_conta` | View | Uma conta por ID | Padroniza a base para consultar contas por produto. |
| `gold.contas.ft_movimento` | View | Um movimento de conta | Disponibiliza os lançamentos para consultas por conta e data. |
| `gold.credito.dm_modalidade` | View | Uma modalidade de crédito | Dá uma classificação comum aos fatos de crédito. |
| `gold.credito.ft_cobranca` | View | Uma ação de cobrança | Disponibiliza as ações de cobrança para consultas por parcela. |
| `gold.credito.ft_contrato` | View | Um contrato de crédito | É o ponto de entrada para consultar o valor contratado por cliente e modalidade. |
| `gold.credito.ft_garantia` | View | Uma garantia | Permite consultar garantias por contrato e cruzar com seus tipos. |
| `gold.credito.ft_pagamento` | View | Um pagamento informado | Permite analisar pagamentos registrados por data e parcela. |
| `gold.credito.ft_parcela` | View | Uma parcela prevista | Permite explorar vencimentos e valores programados. |
| `gold.credito.ft_renegociacao` | View | Uma renegociação | Disponibiliza os eventos de renegociação para consultas por contrato. |
| `gold.mercado.dm_carteira` | View | Uma carteira de tesouraria | Fornece o cadastro de carteiras para consultas de posição. |
| `gold.mercado.dm_instrumento` | View | Um instrumento de tesouraria | Oferece nome, classe e moeda para interpretar as posições. |
| `gold.mercado.dm_serie` | View | Uma série pública do Banco Central | Expõe a identificação e a unidade de cada série usada nas análises. |
| `gold.mercado.ft_cambio` | View | Uma cotação por série e data | Disponibiliza cotações de compra e venda para consultas históricas ou cruzamentos por data. |
| `gold.mercado.ft_juros` | View | Uma observação de juros por série e data | Disponibiliza as séries de juros respeitando suas unidades de origem. |
| `gold.mercado.ft_posicao` | View | Uma posição por carteira, instrumento e data | Expõe snapshots de posição informados para consulta por carteira e instrumento. |
| `workspace.bdp_customer_pilot.bronze_customer_reference` | Tabela gerenciada | Um cliente por artefato de origem | Guardam a referência de clientes de cada recorte. Piloto com três clientes. |
| `workspace.bdp_customer_pilot.bronze_state_reference` | Tabela gerenciada | Uma UF por artefato de referência | Guardam as UFs do IBGE usadas para relacionar o cadastro. Piloto com três clientes. |
| `workspace.bdp_customer_pilot.dataset_release` | Tabela gerenciada | Uma publicação por data de referência e revisão | Registram as publicações de cada recorte cadastral. Piloto com três clientes. |
| `workspace.bdp_customer_pilot.raw_artifact` | Tabela gerenciada | Um arquivo original por artefato | Preservam os originais da prova com três clientes e da carga em escala. Piloto com três clientes. |
| `workspace.bdp_customer_pilot.silver_customer_geography` | View | Um cliente por publicação cadastral | Expõem os dados cadastrais associados às UFs e às publicações. Piloto com três clientes. |
| `workspace.bdp_customer_scale.bronze_customer_reference` | Tabela gerenciada | Um cliente por artefato de origem | Guardam a referência de clientes de cada recorte. Carga com 300 clientes em três referências. |
| `workspace.bdp_customer_scale.bronze_state_reference` | Tabela gerenciada | Uma UF por artefato de referência | Guardam as UFs do IBGE usadas para relacionar o cadastro. Carga com 300 clientes em três referências. |
| `workspace.bdp_customer_scale.dataset_release` | Tabela gerenciada | Uma publicação por data de referência e revisão | Registram as publicações de cada recorte cadastral. Carga com 300 clientes em três referências. |
| `workspace.bdp_customer_scale.raw_artifact` | Tabela gerenciada | Um arquivo original por artefato | Preservam os originais da prova com três clientes e da carga em escala. Carga com 300 clientes em três referências. |
| `workspace.bdp_customer_scale.silver_customer_geography` | View | Um cliente por publicação cadastral | Expõem os dados cadastrais associados às UFs e às publicações. Carga com 300 clientes em três referências. |
| `workspace.bdp_fixture.bronze_customer_current` | View | Um cliente da revisão vigente | Demonstra a seleção da revisão cadastral vigente. Primeira prova cadastral. |
| `workspace.bdp_fixture.bronze_customer_reference` | Tabela gerenciada | Um cliente por artefato de origem | Preserva os registros de cliente por artefato. Primeira prova cadastral. |
| `workspace.bdp_fixture.raw_artifact` | Tabela gerenciada | Um arquivo original por artefato | Guarda o arquivo original da primeira prova cadastral. Primeira prova cadastral. |
