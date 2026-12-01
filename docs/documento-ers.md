# Especificação de Requisitos de Software — ArchPath — Modelagem Orientada a Objetos

> Documento derivado do ERS original. Nesta versão, a modelagem orientada a objetos dos componentes e a interação por troca de mensagens são requisitos obrigatórios de arquitetura e didática.

## 1. Visão geral e escopo arquitetural

O ArchPath é um simulador pedagógico de backend que representa a jornada de um dado desde a captura de uma tecla até a saída simulada por uma interface de rede. A execução é sequencial e controlada por uma Máquina de Estados Finita (FSM); o cliente envia comandos por HTTP e recebe eventos por Server-Sent Events (SSE).

A primeira versão é single-user, mantém no máximo uma simulação ativa na memória de uma única instância/processo do serviço e destina-se a execução em localhost ou rede privada confiável. Não há persistência após reinício do servidor, suporte a múltiplas réplicas, tráfego de rede externo ou emulação física fiel.

## 2. Requisitos funcionais

**RF01 — Início da simulação:** `POST /api/simulacao/iniciar` deve receber `tecla_entrada` com exatamente uma letra maiúscula de `A` a `Z`, um algarismo de `0` a `9` ou espaço. A entrada representa o caractere lógico, não uma sequência física de teclas. Para a demonstração, o mapeamento associa esse caractere ao make code didático do conjunto 1 conforme a tabela do Apêndice A; o driver preserva o caractere lógico recebido, inclusive sua caixa, sem modelar Shift, outros modificadores, break codes, acentos, pontuação ou teclas de função. Opcionalmente, recebe `cenario_memoria`, com valores `normal` ou `page_fault`; a ausência equivale a `normal`. Entrada malformada ou fora do conjunto suportado retorna `400 Bad Request`. Se já houver execução ativa, retorna `409 Conflict` sem alterar ou descartar o contexto. Em OCIOSO, o sistema limpa recursos da execução anterior e cria novo contexto em RODANDO.

**RF02 — Eventos da simulação:** o backend deve publicar eventos JSON por `GET /api/simulacao/eventos` usando SSE (`Content-Type: text/event-stream`). Cada evento deve conter `sessao_id`, timestamp ISO 8601, `status_fsm`, módulo, componente, tipo do evento, ação executada e estado do dado. Eventos são ordenados por sequência dentro da sessão e identificados no campo SSE `id`. O serviço mantém em memória o histórico da sessão atual e da última sessão concluída para replay via `Last-Event-ID`; o histórico é descartado ao iniciar outra sessão e não sobrevive ao reinício do processo.

**RF03 — Controle pedagógico:** o sistema deve expor `POST /api/simulacao/pause`, `/resume` e `/step`. A unidade de avanço é uma transição completa de componente da jornada. `pause` solicitado durante RODANDO permite concluir a transição em curso e suspende antes da próxima. `step` só é aceito em PAUSADO, passa transitoriamente por AGUARDANDO_STEP, executa uma transição, publica o evento resultante e retorna a PAUSADO. A resposta HTTP de `step` ocorre após a transição. Comandos incompatíveis com o estado atual retornam `400 Bad Request`.

**RF04 — Nascimento do dado (I/O):** o sistema deve representar o fechamento do circuito do teclado, a variação de tensão, a geração de scancode pelo microcontrolador, a transmissão/decodificação na interface e o disparo de IRQ via APIC.

**RF05 — Processamento e tradução:** o sistema deve representar o atendimento da interrupção e o ciclo didático da CPU em três etapas encadeadas: fetch do scancode pelo barramento para o estado/registrador didático, decode da instrução simulada e execute da operação mínima. Na primeira versão, UC, ULA e registradores podem ser objetos simples ou internos à CPU; no futuro, poderão ser classes compostas sem alterar o contrato externo da transição. Após o ciclo, o driver do sistema operacional traduz o scancode para o caractere lógico correspondente.

**RF06 — Memória e Page Fault:** no cenário `normal`, o sistema deve representar a tradução de endereço virtual para físico e a alocação no buffer da RAM. No cenário `page_fault`, deve emitir uma exceção fatal antes da alocação, concluir a sessão com resultado de erro e não executar DMA nem rede. Nesta versão não há recuperação por swapping.

**RF07 — Transferência DMA:** o sistema deve representar a leitura do dado diretamente do buffer da RAM e seu encaminhamento ao barramento de expansão sem ciclos de CPU para essa transferência simulada.

**RF08 — Encapsulamento e saída de rede:** o sistema deve representar o percurso descendente pelas camadas lógicas de rede, a inclusão de cabeçalho UDP e IP, a formação de uma representação didática de quadro Ethernet pelo MAC, a fila da NIC e a conversão simulada de bits pelo PHY. UDP é o protocolo fixo da demonstração. Não há transmissão para rede externa nem exigência de cálculo bit-exato de frame ou CRC.

**RF09 — Consulta de estado:** `GET /api/simulacao/status` deve retornar os dados da sessão ativa. Quando não houver execução ativa, deve retornar `404 Not Found` com `estado_fsm: "OCIOSO"`. A conclusão normal ou fatal é comunicada pelo evento `FINALIZADO`; após sua publicação, os recursos são liberados e o serviço volta a OCIOSO.

**RF10 — Modelagem orientada a objetos obrigatória:** cada componente de hardware ou sistema operacional da jornada deve ser implementado como objeto concreto com identidade e interface própria. CPU, memória, DMA, barramentos, teclado/I/O e componentes de rede não podem ser representados apenas por enums, nomes textuais ou funções globais.

**RF11 — Interação por troca de mensagens:** os objetos devem interagir por métodos públicos ou contratos de mensagem definidos. Um objeto receptor recebe o contexto necessário, executa ou delega sua responsabilidade e devolve o resultado à etapa seguinte; não pode invadir diretamente o estado privado de outro componente.

**RF12 — Evolução modular futura:** cada objeto pode iniciar com implementação simples ou conter uma casca funcional mínima. Objetos internos futuros poderão ser adicionados por composição sem alterar o contrato externo da jornada. Exemplos não limitantes: UC, ULA, registradores e cache na CPU; diretório/tabela/entrada/TLB na Tabela de Páginas; canal/endereço/contador/arbitração no DMA; arbitração e fila nos barramentos; serialização/segmentação nas camadas de rede; frame/endereçamento MAC; prioridades e descritores na FIFO; codificação e sinalização no PHY.

A implementação inicial de cada componente deve manter uma interface pública única e estável de entrada e resultado. Uma implementação composta pode delegar internamente a diversos objetos especializados, mas deve aceitar a mesma mensagem e produzir o mesmo resultado externo ou snapshot que a implementação simples. O orquestrador, o componente adjacente, o frontend e o publicador SSE não devem conhecer os objetos internos dessa composição.

**RF13 — Interface gráfica educativa:** o frontend deve oferecer uma interface básica e interativa que acompanhe a jornada por eventos SSE, destacando o componente ativo, a fase atual, o estado do dado e o resultado normal ou terminal. O frontend pode enfileirar eventos e controlar sua apresentação, mas não pode implementar regras da FSM nem escolher quais transições serão executadas.

**RF14 — Integridade encadeada do dado:** testes funcionais automatizados devem verificar que o dado preserva os marcos esperados em todo o percurso, incluindo entrada lógica, scancode, caractere traduzido, endereço virtual/físico, alocação ou Page Fault, cabeçalhos UDP/IP, representação Ethernet e sinal físico simulado.

**RF15 — Controles didáticos visuais:** a interface deve permitir iniciar jornada, pausar, retomar e executar um passo, além de apresentar estados de carregamento, erro, reconexão e conclusão. A implementação visual deve indicar uma operação incompatível sem transformar o backend em árbitro secundário.

## 3. Requisitos não funcionais

**RNF01 — Exclusividade e topologia:** deve haver no máximo uma execução ativa na única instância/processo suportado. A aquisição da sessão é atômica e comandos que alteram a FSM são serializados. Multi-processo/multi-instância não é suportado nesta versão.

**RNF02 — Desacoplamento:** o núcleo de simulação não deve depender de bibliotecas visuais; deve operar sobre estruturas de dados e publicar eventos por uma abstração independente do transporte.

**RNF03 — Ritmo de execução:** a velocidade de apresentação/animação pertence ao cliente. O frontend pode enfileirar eventos, mas não altera o ritmo lógico do motor.

**RNF04 — Espera de controle:** pausa e retomada devem aguardar por mecanismo bloqueante/sinalização, sem busy-wait.

**RNF05 — Contexto de acesso:** a primeira versão destina-se a localhost ou rede privada confiável e não define autenticação. A exposição em rede pública não está autorizada por esta especificação e requer decisão e controles de acesso próprios.

**RNF06 — Origem web:** a interface deve preferencialmente ser servida na mesma origem da API. Se forem usadas origens distintas no desenvolvimento, CORS deve permitir somente a origem explicitamente configurada do frontend; wildcard não é permitido.

**RNF07 — Ambiente reproduzível:** a aplicação local e os testes automatizados devem ser executáveis com Docker Compose. O backend deve usar um único processo/worker; Compose não deve introduzir banco de dados, broker ou serviços externos não requeridos pelo produto.

**RNF08 — TDD e regressão automatizada:** cada funcionalidade nova ou alterada deve seguir Red → Green → Refactor: criar primeiro o teste, executar e confirmar a falha por comportamento ainda não implementado, escrever a menor implementação que o faz passar e então executar a suíte completa de regressão. A suíte deve cobrir testes unitários e de integração da API/SSE, além dos testes automatizados do frontend, e deve poder ser executada em containers.

**RNF09 — Modularidade orientada a objetos:** cada componente público da jornada deve estar isolado em uma classe ou grupo modular coeso, não depender diretamente de HTTP/React e possuir um contrato testável de entrada e saída. Dependências entre objetos devem ser injetadas ou obtidas por abstrações, não por acesso global ao estado da sessão. Uma implementação simples não elimina a obrigatoriedade do encapsulamento e das interfaces.

**RNF10 — Compatibilidade com expansão interna:** objetos simples devem antecipar a forma como receberão mensagens do componente anterior e entregarão mensagens ao componente posterior. Adicionar complexidade interna não pode exigir que clientes HTTP, evento SSE, componentes adjacentes ou orquestrador conheçam detalhes internos do hardware/software simulado.

Todo componente principal — I/O, barramentos, CPU/SO, memória, DMA, camadas de rede, MAC, FIFO, PHY e conector — deve seguir o mesmo padrão: `Mensagem externa -> implementação simples ou composta -> Resultado externo compatível`. Esse padrão vale para todos os componentes, não apenas para CPU e memória.

**RNF11 — Visualização integrada:** o frontend deve representar o ciclo da CPU, o gerenciamento de memória e o encapsulamento de rede como partes de uma mesma jornada contínua. A apresentação não deve ser considerada parte do domínio nem alterar o snapshot produzido pelo motor.

**RNF12 — Testabilidade funcional:** a integridade encadeada do dado deve ser coberta por testes unitários do domínio e por testes HTTP/SSE/frontend em containers. A mudança de comportamento visual não pode substituir ou enfraquecer a validação do motor.

Não são definidos limites quantitativos de desempenho, disponibilidade, capacidade ou eficácia pedagógica nesta versão.

## 4. Regras de negócio

**RN01 — Integridade sequencial:** uma transição só pode ocorrer após a conclusão da transição precedente; não é permitido saltar componentes da jornada.

**RN02 — Proteção da sessão:** uma requisição de início durante uma sessão ativa recebe `409 Conflict` e não altera estado, dado, eventos ou lock da sessão existente.

**RN03 — Pausa:** a pausa solicitada durante uma transição é aplicada ao término dessa transição, antes de iniciar a próxima.

**RN04 — Passo:** cada chamada válida a `/step` executa exatamente uma transição de componente e retorna a FSM a PAUSADO.

**RN05 — Page Fault:** `page_fault` é cenário opcional de início. É fatal para a jornada e não inicia recuperação nem etapas subsequentes.

**RN06 — Finalização e limpeza:** ao concluir normalmente ou por erro fatal, o serviço publica o evento terminal, libera o lock e os recursos da execução e passa a OCIOSO. O evento da sessão concluída permanece no histórico em memória até o próximo início aceito.

**RN07 — Valores de rede:** valores de endereço e exemplos de frame/CRC são didáticos/ilustrativos. Não são configuráveis pelo usuário e não representam garantia de quadro válido para transmissão real.

## 5. Máquina de estados

| Estado atual | Comando/evento | Condição | Estado resultante | Resultado |
|---|---|---|---|---|
| OCIOSO | `iniciar` | Entrada válida | RODANDO | Cria sessão e inicia jornada. |
| OCIOSO | `iniciar` | Entrada inválida | OCIOSO | HTTP 400; nenhum contexto criado. |
| RODANDO | `iniciar` | Sessão ativa | RODANDO | HTTP 409; sessão existente não é alterada. |
| RODANDO | `pause` | Transição atual termina | PAUSADO | Suspende antes da próxima transição; HTTP 200. |
| PAUSADO | `resume` | Sessão ativa | RODANDO | Retoma execução; HTTP 200. |
| PAUSADO | `step` | Sessão ativa | AGUARDANDO_STEP → PAUSADO | Uma transição, evento publicado; HTTP 200 após conclusão. |
| RODANDO | `step` | — | RODANDO | HTTP 400; nenhuma ação. |
| PAUSADO | `pause` | — | PAUSADO | HTTP 400; nenhuma ação. |
| RODANDO | `resume` | — | RODANDO | HTTP 400; nenhuma ação. |
| OCIOSO | `pause`, `resume` ou `step` | Sem sessão ativa | OCIOSO | HTTP 400; nenhuma ação. |
| RODANDO ou AGUARDANDO_STEP | Page Fault | Cenário habilitado | FINALIZADO → OCIOSO | Evento terminal de erro, limpeza e liberação do lock. |
| RODANDO | Última transição concluída | Jornada normal | FINALIZADO → OCIOSO | Evento terminal de sucesso, limpeza e liberação do lock. |
| RODANDO ou AGUARDANDO_STEP | Erro interno irrecuperável | Falha não recuperável | FINALIZADO → OCIOSO | Evento terminal de erro, limpeza e liberação do lock. |

`AGUARDANDO_STEP` é transitório e pode ser observado por `GET status` durante a execução do passo. O evento da transição concluída informa o estado pós-transição (`PAUSADO`, `RODANDO` ou `FINALIZADO`), não o estado transitório de espera.

## 6. Critérios gerais de aceitação

1. A jornada normal percorre os componentes na ordem definida, sem saltos.
2. Cada evento é JSON, tem os campos obrigatórios, timestamp ISO 8601 e ID SSE crescente dentro da sessão.
3. `step` aceito em PAUSADO conclui exatamente uma transição completa e retorna a PAUSADO; `step` em outro estado é rejeitado.
4. `pause` não interrompe a transição em curso e impede a seguinte.
5. Início concorrente não altera a sessão ativa e responde 409.
6. Page Fault termina a sessão antes da alocação e não há eventos DMA ou rede depois dele.
7. Término normal e erro fatal publicam evento terminal antes de liberar recursos.
8. Reconexão com `Last-Event-ID` reproduz os eventos seguintes do histórico em memória; após reinício do processo não há replay persistente.
9. Entrada não suportada retorna 400; omissão de `cenario_memoria` inicia cenário normal.
10. A aplicação inicia pelo Docker Compose em localhost com frontend e backend, sem mais de um processo/worker de backend.
11. Um comando automatizado de testes via Docker Compose executa testes unitários e de integração do backend (incluindo API/SSE), testes do frontend e smoke tests ponta a ponta de browser com frontend/API reais, falhando se qualquer suíte falhar.
12. Para cada nova funcionalidade, o registro de desenvolvimento comprova que o teste foi executado primeiro e falhou pela ausência do comportamento requerido antes da implementação; a suíte de regressão passa após o código.
13. CI executa todas as suítes de regressão em containers em cada push/pull request; merge é bloqueado se alguma falhar ou for omitida.
14. Os componentes principais da jornada existem como objetos instanciáveis e realizam a sequência por mensagens entre objetos, não por funções globais que substituam diretamente todos os componentes.
15. Um teste unitário verifica pelo menos um fluxo de interação entre objetos adjacentes e comprova que o objeto receptor recebeu o dado pela interface pública definida, não por acesso direto ao estado privado do emissor.
16. Componentes simples podem ter algoritmos internos mínimos, mas suas classes, dependências e interfaces devem permitir substituição ou composição por objetos internos mais complexos sem alteração do resultado externo da jornada.
17. O ciclo da CPU representa separadamente fetch, decode e execute em responsabilidades ou mensagens observáveis, ainda que UC/ULA/registradores sejam simples nesta implementação.
18. A interface gráfica é uma consumidora dos eventos e uma ferramenta didática; não decide transições, não mantém a fonte de verdade da FSM e não altera o ritmo lógico do motor.
19. Testes funcionais verificam a integridade encadeada do dado em pelo menos uma jornada normal e em uma jornada Page Fault, comprovando o término antes de DMA/rede no cenário fatal.
20. O frontend deve permitir observar os marcos de CPU, memória e rede e apresentar o estado terminal sem ocultar ou reordenar eventos recebidos.
21. Todo componente pode evoluir por composição interna sem alterar sua interface externa, o resultado da transição, o evento SSE ou a sequência da jornada.
22. Implementações simples e compostas de Tabela de Páginas, I/O, barramentos, DMA, camadas de rede, MAC, FIFO e PHY devem ser comprovadas por testes como equivalentes em entrada e resultado externo.
23. Objetos internos criados por uma composição futura são privados ao componente composto; motor, componentes adjacentes e frontend não podem depender diretamente desses objetos.

## Apêndice A — Mapeamento didático de scancode

Usa-se scancode set 1, make code, para manter uma tabela determinística entre a entrada lógica e o valor didático apresentado nos eventos. A entrada textual é o caractere lógico final: por exemplo, `A` associa-se ao make code da tecla A e o driver retorna `A`, sem simular a tecla Shift. Este mapeamento é uma abstração pedagógica; não modela relatórios HID USB, modificadores, break codes, layout físico completo ou transmissão elétrica.

| Entrada | Scancode | Entrada | Scancode | Entrada | Scancode |
|---|---:|---|---:|---|---:|
| A | `0x1E` | J | `0x24` | S | `0x1F` |
| B | `0x30` | K | `0x25` | T | `0x14` |
| C | `0x2E` | L | `0x26` | U | `0x16` |
| D | `0x20` | M | `0x32` | V | `0x2F` |
| E | `0x12` | N | `0x31` | W | `0x11` |
| F | `0x21` | O | `0x18` | X | `0x2D` |
| G | `0x22` | P | `0x19` | Y | `0x15` |
| H | `0x23` | Q | `0x10` | Z | `0x2C` |
| I | `0x17` | R | `0x13` | Espaço | `0x39` |

| Entrada | Scancode |
|---|---:|
| 1 | `0x02` |
| 2 | `0x03` |
| 3 | `0x04` |
| 4 | `0x05` |
| 5 | `0x06` |
| 6 | `0x07` |
| 7 | `0x08` |
| 8 | `0x09` |
| 9 | `0x0A` |
| 0 | `0x0B` |
