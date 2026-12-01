# PRD — ArchPath — Modelagem Orientada a Objetos

> Documento derivado do PRD original. Esta versão torna obrigatória a modelagem dos componentes da jornada por classes/objetos que trocam mensagens entre si.

## 1. Visão do produto

O ArchPath é um simulador pedagógico que torna visível a jornada de um dado desde a captura de uma tecla até a transmissão simulada pela interface de rede. O produto representa, em etapas observáveis, componentes de I/O, CPU, sistema operacional, memória, DMA e rede.

O backend executa a simulação como uma sequência controlada por uma máquina de estados finita (FSM). O cliente envia comandos por HTTP e recebe, por Server-Sent Events (SSE), eventos que descrevem as transformações e os componentes percorridos. O aluno pode pausar, retomar ou avançar uma transição de componente por vez para acompanhar o percurso no próprio ritmo. O contrato de eventos é definido independentemente do transporte e entregue por SSE.

### Modelo obrigatório em orientação a objetos

Os componentes da jornada devem ser representados por objetos do domínio, com identidade, estado encapsulado e métodos ou mensagens bem definidos. É obrigatório que objetos como teclado, microcontrolador, barramento, CPU, memória, gerenciador de memória, controlador DMA, camadas de rede, MAC, FIFO e PHY existam como componentes separados e interajam entre si.

A implementação inicial pode manter o estado interno de cada componente simples ou vazio. O que não pode ser simplificado é a comunicação entre componentes: a mensagem enviada de um objeto ao próximo deve conservar uma interface estável, assim como o retorno de resultado ou evento. Por exemplo, um objeto `CPU` pode no momento receber uma mensagem simples contendo o scancode e encaminhar o resultado ao objeto seguinte, mas futuramente poderá delegar internamente essa operação a objetos `UC`, `ULA`, `Registradores` e `Cache`, sem alterar o contrato externo observado pela jornada.

Da mesma forma, o objeto `MemoriaRAM` pode agora ter uma implementação mínima e o objeto `BufferTemporario` pode existir como estado simples. Futuramente, esses objetos poderão incorporar tradução complexa, tabelas de páginas ou hierarquia de memória, desde que a troca de mensagens continue compatível com o motor.

- Cada componente concreto deve ser instanciável e modularizado em uma unidade própria ou em um módulo coeso.
- A comunicação entre componentes deve ser explícita; um componente não deve implementar indiretamente ou invadir diretamente o estado de outro.
- O objeto que inicia uma etapa deve enviar dados e contexto por um método público ou mensagem definida pela interface do componente receptor.
- A jornada e a FSM devem orquestrar componentes, mas não substituir suas responsabilidades internas por funções anônimas e globais.
- Enums podem identificar componentes, porém não podem ser a única representação dos componentes no código.
- A saída pública, os eventos SSE e a sequência didática continuam idênticos mesmo quando a implementação interna dos objetos aumentar de complexidade.
- Componentes ainda não detalhados nesta versão podem ser classes simples ou cascas vazias apenas no sentido de estados/algoritmos internos não implementados; suas interfaces de entrada, saída e interação devem existir.

## 2. Problema e objetivos

O funcionamento interno de um computador costuma ser abstrato para quem está aprendendo arquitetura de computadores e sistemas operacionais. O ArchPath busca conectar os conceitos a uma narrativa visual e sequencial, mostrando como um dado muda ao atravessar diferentes subsistemas.

### Objetivos

- Simular uma jornada pedagógica coerente, da entrada física à saída de rede.
- Explicar as transformações do dado e a participação dos componentes em cada etapa.
- Permitir controle didático granular por pausa, retomada e avanço unitário.
- Manter a lógica de simulação independente da tecnologia visual do cliente.
- Comunicar atualizações de forma assíncrona e estruturada.
- Integrar a visualização dos subsistemas de entrada e saída, barramentos, memória, CPU e rede em uma única jornada didática.
- Representar o ciclo de instrução da CPU em etapas observáveis de fetch, decode e execute.
- Disponibilizar uma interface gráfica básica e interativa que consume os eventos do motor sem alterar sua lógica ou ritmo.

## 3. Usuários e necessidades

| Usuário | Necessidade |
|---|---|
| Aluno | Acompanhar a sequência, entender o papel dos componentes e inspecionar cada transformação no próprio ritmo. |
| Professor ou demonstrador | Controlar a execução para explicar conceitos, destacar etapas e demonstrar o tratamento de uma falha de memória. |
| Cliente frontend | Receber eventos ordenados e apresentar a simulação sem controlar a velocidade interna do motor. |

## 4. Escopo

### Incluído

- Uma simulação ativa por processo/servidor, em estado mantido na memória.
- Implantação da primeira versão em uma única instância/processo, acessível em localhost ou rede privada confiável; sem autenticação definida e sem exposição pública.
- Início de uma simulação a partir de um caractere de entrada.
- Simulação de oito etapas, em ordem, desde o teclado até a saída física de rede.
- Eventos assíncronos de progresso, com schema único, ID ordenado e replay em memória na sessão atual/última concluída.
- Comandos para pausar, retomar e executar um passo.
- Tradução de scancode para caractere lógico pelo driver do sistema operacional.
- Tradução de endereço virtual, alocação em buffer na RAM e cenário opcional de Page Fault fatal, que encerra a jornada antes da alocação.
- Leitura do buffer por DMA e encaminhamento à pilha de rede sem ciclos de processamento da CPU nessa transferência.
- Encapsulamento lógico de rede, formação de quadro Ethernet e conversão final simulada em sinal físico.

### Fora do escopo desta versão

- Concorrência entre usuários ou isolamento de sessões por usuário.
- Emulação fiel de circuitos, temporização elétrica, desempenho real de hardware ou tráfego em uma rede externa.
- Ajuste da velocidade da simulação pelo backend ou sincronização das animações do cliente com o tempo de processamento do motor.
- Escolha pelo usuário dos endereços, portas ou demais parâmetros de rede: a demonstração usa valores pedagógicos fixos/ilustrativos, sem garantir frame válido para transmissão real ou cálculo bit-exato de CRC.
- Persistência de sessões ou de histórico após o término do processo.
- Implantação multi-processo/multi-instância, autenticação e autorização, metas quantitativas de desempenho ou avaliação mensurável da eficácia pedagógica.

## 5. Jornada principal

Uma execução percorre as etapas abaixo sem saltos. Cada transição completa de componente gera um evento para o cliente. As oito linhas são fases pedagógicas agrupadas; `step` avança uma transição de componente, não necessariamente uma linha inteira da tabela. A FSM verifica o estado de controle entre transições.

| # | Etapa | Comportamento simulado | Marco observável |
|---:|---|---|---|
| 1 | Nascimento do dado (teclado) | A matriz de contatos fecha o circuito; a variação de tensão é varrida pelo microcontrolador, que gera um scancode e o encaminha como sinal USB. | Ação física capturada e scancode gerado. |
| 2 | I/O na placa-mãe | A porta e o controlador de interface recebem e decodificam os pulsos; o chipset retém o dado e sinaliza a interrupção via APIC. | Pulsos decodificados e IRQ levantada. |
| 3 | Processamento na CPU | A unidade de controle atende a interrupção e executa o ciclo didático em três operações encadeadas: busca o scancode no barramento (fetch), decodifica a instrução simulada (decode) e executa sua transformação mínima (execute), atualizando registradores ou estado didático. Nesta versão, UC, ULA e registradores podem ser representados dentro de objetos simples da CPU; futuramente poderão ser objetos internos sem alterar a interface externa. | Estados observáveis de fetch, decode, execute e registradores. |
| 4 | Tradução pelo sistema operacional | O driver do teclado aplica o mapa ativo e traduz o scancode para o caractere lógico correspondente (por exemplo, ASCII/UTF-8). | Scancode e caractere resultante. |
| 5 | Alocação na RAM | O gerenciador de memória traduz o endereço virtual, consulta/atualiza a tabela de páginas e aloca o dado em um buffer físico. No cenário opcional `page_fault`, a tabela de páginas gera uma exceção fatal antes da alocação e a jornada termina sem prosseguir para DMA/rede; não há recuperação por swapping nesta versão. | Mapeamento e endereço físico ou evento fatal de Page Fault. |
| 6 | Bypass por DMA | O controlador DMA busca o dado no buffer e o envia pelo barramento de expansão, sem usar ciclos da CPU para a transferência simulada. | Leitura direta e envio à placa de rede. |
| 7 | Encapsulamento de rede | O dado percorre as camadas lógicas L7 a L3; a camada de transporte adiciona cabeçalho UDP, a camada de rede adiciona IP e o controlador MAC forma uma representação didática de quadro Ethernet. O quadro passa pela fila FIFO da NIC; endereços, campos de frame e CRC são ilustrativos, não cálculos bit-exatos. | Cabeçalhos e representação do quadro. |
| 8 | Saída física | O controlador PHY converte os bits do quadro em sinais simulados e os encaminha ao conector de saída. | Conversão física simulada concluída. |

## 6. Requisitos funcionais

| ID | Requisito |
|---|---|
| RF01 | `POST /api/simulacao/iniciar` deve receber um caractere lógico: uma letra maiúscula `A`–`Z`, algarismo `0`–`9` ou espaço. O make code set 1 é uma associação didática; o driver preserva o caractere lógico recebido sem simular Shift. O campo `cenario_memoria` é opcional (`normal` ou `page_fault`, default `normal`). Entrada inválida retorna 400; se houver execução ativa, retorna 409 sem alterar seu contexto. Em OCIOSO, cria o contexto e inicia a FSM. |
| RF02 | O sistema deve emitir eventos JSON via SSE após cada transição completa. Cada evento inclui `sessao_id`, timestamp ISO 8601, status da FSM, módulo, componente, tipo, ação e estado do dado. Eventos têm IDs sequenciais e replay em memória via `Last-Event-ID` durante a sessão atual/última concluída; não há persistência após reinício. |
| RF03 | O sistema deve permitir pausar, retomar e avançar uma transição completa de componente. `pause` conclui a transição em curso e suspende antes da próxima. `step`, aceito somente em PAUSADO, passa por AGUARDANDO_STEP, executa uma transição e retorna a PAUSADO; a resposta ocorre após a conclusão. |
| RF04 | O sistema deve representar a conversão da ação de teclado em variação de tensão, geração de scancode, trânsito pela interface/chipset e interrupção via APIC. |
| RF05 | O sistema deve representar o ciclo didático da CPU em três operações encadeadas: fetch do scancode pelo barramento, decode da instrução simulada e execute da operação mínima. A implementação pode manter UC, ULA e registradores como partes simples da CPU nesta versão, mas cada operação deve existir como responsabilidade ou mensagem testável e poderá ser delegada a objetos internos futuramente. |
| RF06 | O sistema deve representar tradução de endereço virtual para físico e alocação em buffer da RAM. Deve aceitar um cenário opcional `page_fault`, que gera uma exceção fatal antes da alocação, encerra a jornada e emite evento terminal de erro sem executar etapas posteriores. |
| RF07 | O sistema deve representar a transferência do buffer para o barramento de expansão por DMA, sem utilizar ciclos da CPU para essa transferência simulada. |
| RF08 | O sistema deve representar o percurso descendente pelas camadas lógicas de rede, a adição de cabeçalho UDP e IP, a formação da representação didática de quadro Ethernet pelo MAC e a conversão de bits em sinais pelo PHY. Não deve transmitir para rede externa nem exigir cálculo bit-exato de frame/CRC. |
| RF09 | O sistema deve preservar a ordem das etapas e exigir a conclusão/validação da etapa atual antes de liberar a próxima. |
| RF10 | `GET /api/simulacao/status` deve retornar o estado da execução ativa; sem execução ativa, deve responder 404 com `estado_fsm: OCIOSO`. |
| RF11 | A interface gráfica deve ser básica e interativa, consumir os eventos SSE e mostrar componente atual, fase, transformação do dado e estado terminal sem implementar regras da FSM ou controlar o ritmo lógico do motor. |
| RF12 | O frontend deve permitir iniciar jornadas, pausar, retomar e executar passos, além de apresentar respostas 400/409/500 de forma compreensível. A interface não pode determinar a próxima transição nem a velocidade lógica da simulação. |
| RF13 | Os testes automatizados devem validar a integridade encadeada dos dados, incluindo a preservação da entrada, scancode, endereço, alocação, cabeçalhos de rede e sinal físico em toda a jornada normal. |
| RF14 | No cenário Page Fault ou em erro terminal, testes devem confirmar a ausência de etapas posteriores a memória/DMA/rede e a limpeza da sessão antes de permitir uma nova execução. |
| RF15 | Todo componente modelado deve possuir uma implementação simples inicial e uma interface pública estável para uma evolução futura por composição. A substituição ou ampliação interna de um componente não pode alterar mensagens externas, eventos SSE, sequência da jornada ou saída didática. |
| RF16 | É obrigatório que componentes como matriz, microcontrolador, barramentos, Tabela de Páginas, RAM, buffer, DMA, camadas OSI, MAC, FIFO e PHY possam delegar internamente a objetos especializados futuros. Cada componente composto deve devolver o mesmo tipo de resultado produzido pela implementação simples correspondente. |

## 7. Regras de negócio e estados

### Regras de negócio

- **RN01 — Integridade sequencial:** o dado não pode saltar etapas; a FSM só avança quando a etapa atual termina.
- **RN02 — Exclusividade:** apenas uma jornada pode estar ativa no servidor. Uma nova solicitação de início durante uma execução ativa deve ser rejeitada com HTTP `409 Conflict`, sem modificar a sessão em andamento.
- **RN03 — Controle pedagógico:** ao pausar, o motor deve reter o contexto e não executar a etapa seguinte até receber uma ordem de retomada ou avanço.
- **RN04 — Avanço unitário:** o comando de passo libera uma transição completa de componente, passa por AGUARDANDO_STEP e retorna a PAUSADO. A resposta HTTP ocorre somente após a transição e a publicação do evento resultante.
- **RN05 — Exceção de memória:** o Page Fault é uma ocorrência pedagógica opcional, ativada por `cenario_memoria: "page_fault"` no início. Quando ocorre, é fatal para a jornada: não há alocação, DMA ou encapsulamento subsequente, nem recuperação por swapping.
- **RN06 — Rede demonstrativa:** UDP é o protocolo fixo da camada de transporte; endereços e campos de rede são valores pedagógicos fixos/ilustrativos e não são fornecidos pelo usuário.
- **RN07 — Transições de API:** comandos incompatíveis com o estado atual são rejeitados com `400 Bad Request`; início concorrente é rejeitado com `409 Conflict`.
- **RN08 — Finalização:** conclusão normal ou fatal publica evento `FINALIZADO`, libera o lock/recursos e retorna o serviço a OCIOSO. A sessão concluída permanece no histórico SSE em memória até o próximo início aceito.
- **RN09 — Erro interno irrecuperável:** encerra a execução, publica evento terminal de erro, libera lock/recursos e retorna o serviço a OCIOSO; erros recuperáveis não são presumidos.
- **RN10 — Concorrência e deployment:** comandos que alteram a FSM são serializados por lock atômico em uma única instância/processo. Multi-processo/multi-instância está fora do escopo desta versão.
- **RN11 — Acesso:** a primeira versão destina-se a localhost/rede privada confiável e não define autenticação; não deve ser exposta publicamente sem requisitos próprios de controle de acesso. A interface deve usar mesma origem sempre que possível; CORS cross-origin deve restringir-se a uma origem explicitamente configurada, sem wildcard.

### Estados do fluxo

- **OCIOSO:** não há simulação ativa; estado reportado pelo endpoint de status quando o motor está livre.
- **RODANDO:** o motor pode executar a próxima etapa.
- **PAUSADO:** o motor retém o contexto até receber comando de controle.
- **AGUARDANDO_STEP:** estado transitório distinto de PAUSADO e RODANDO durante a execução de uma única transição solicitada por `/step`.
- **FINALIZADO:** estado terminal publicado no evento de conclusão normal ou fatal; após publicar o evento, o serviço libera recursos e retorna a OCIOSO.

A execução verifica o estado da FSM entre transições completas de componente. Um comando de passo só é aceito em PAUSADO e transita temporariamente por AGUARDANDO_STEP; depois da transição e publicação do evento, retorna a PAUSADO. A retomada libera a sequência normal. A pausa conclui a transição atual e suspende antes da seguinte. Page Fault e erro interno irrecuperável encerram a sessão como FINALIZADO com resultado de erro. O serviço volta a OCIOSO após a emissão terminal e liberação dos recursos. Não existe comando explícito de cancelamento/reset.

## 8. Requisitos não funcionais

| ID | Requisito |
|---|---|
| RNF01 | O produto é single-user no backend: não deve aceitar inícios concorrentes enquanto houver uma simulação ativa e deve responder `409 Conflict` nesse caso. |
| RNF02 | O núcleo de simulação não deve depender de bibliotecas visuais; deve operar sobre dados e publicar eventos. |
| RNF03 | O ritmo de processamento e emissão de eventos é determinado pelo motor. A velocidade de animação e a fila de apresentação pertencem ao cliente. |
| RNF04 | O controle de pausa e retomada deve usar uma FSM/padrão State ou uma abstração assíncrona equivalente, sem consumir processamento em espera ativa. |
| RNF05 | A API de comandos e o canal de eventos devem permanecer desacoplados: comandos síncronos via HTTP e atualizações de progresso assíncronas via SSE. |
| RNF06 | O acesso ao estado global da sessão e a aquisição/liberação da sessão devem ser protegidos por exclusão mútua atômica para evitar condições de corrida. A espera por pausa deve bloquear sem busy-wait. |
| RNF07 | A primeira versão deve operar em uma única instância/processo, em localhost ou rede privada confiável; exposição pública e autenticação não fazem parte do escopo. |
| RNF08 | O ambiente local de aplicação e testes deve ser executável por Docker Compose, com backend em um único processo/worker e sem adicionar persistência ou serviços fora do escopo. |
| RNF09 | Novas funcionalidades devem seguir TDD: escrever primeiro um teste automatizado observável, confirmar que falha pelo comportamento ausente, implementar até passar e executar a suíte de regressão. A suíte deve incluir testes unitários e de integração da API/SSE e do frontend, executáveis automaticamente em containers. |
| RNF10 | A interface deve demonstrar visualmente fetch, decode, execute, gerenciamento de memória, encapsulamento de rede e término da jornada, sem converter a apresentação em fonte de verdade do domínio. |
| RNF11 | Cada objeto da jornada deve manter seu contrato estável: o frontend, o evento SSE e o orquestrador não devem precisar conhecer objetos internos futuros adicionados a qualquer componente. |
| RNF12 | A evolução por composição deve ser testável para todos os componentes principais. Implementações simples e compostas devem aceitar a mesma entrada/mensagem e produzir o mesmo resultado externo ou snapshot relevante da transição. |
| RNF13 | Objetos internos adicionados posteriormente são detalhes de implementação encapsulados pelo componente composto. Eles não podem ser consultados diretamente pelo motor, pelo componente adjacente, pelo frontend ou pelo publicador SSE. |

Não há metas quantitativas de latência, throughput, capacidade, disponibilidade ou eficácia pedagógica nesta versão. Essas qualidades não são garantidas por serem mencionadas como objetivos.

## 9. Requisitos técnicos e arquitetura

### Componentes

1. **Cliente web:** React com TypeScript e Vite apresenta componentes, estado, histórico e animações.
2. **API REST:** recebe comandos de início, controle e consulta; valida entradas e transições. Comandos que alteram a FSM são serializados no processo único.
3. **Canal SSE:** transmite eventos unidirecionais em `text/event-stream`. Cada frame tem ID `<sessao_id>:<sequencia>` e o histórico da execução atual/última concluída fica em memória para replay via `Last-Event-ID`; não há persistência após reinício.
4. **Gerenciador da sessão/FSM:** mantém o contexto global da sessão e orquestra os subsistemas na ordem definida, com lock atômico para proteger alterações concorrentes.
5. **Subsistemas simulados:** I/O, CPU, memória/SO e rede. Cada subsistema produz mudanças de estado e eventos sem depender da interface gráfica.
6. **Emissor de eventos:** contrato comum de publicação usado pelos subsistemas e encaminhado pelo canal SSE. Os emissores representados nos diagramas por módulo devem ser tratados como pontos de emissão do mesmo fluxo de eventos da sessão.

### Tecnologias e ambiente de desenvolvimento

- Backend: Python 3.12.x, FastAPI, Pydantic 2 e Uvicorn/ASGI, em um único worker.
- Frontend: Node.js 24.x LTS, React, TypeScript e Vite.
- Dependências travadas em `uv.lock` (backend) e `package-lock.json` (frontend); builds usam imagens com versão explícita, sem `latest`.
- Docker Compose plugin v2.24 ou superior.
- Automação: Docker Compose inicia frontend e backend; perfil de teste executa testes backend, frontend e ponta a ponta em containers.
- Testes recomendados: `pytest`/`pytest-asyncio`/`httpx`, Vitest/React Testing Library e Playwright/Chromium.
- Não usar banco de dados ou broker nesta versão. Estado de sessão e eventos permanecem em memória.
- O fluxo de desenvolvimento segue TDD Red → Green → Refactor; CI executa toda a regressão de containers em cada push/pull request.

Os serviços locais publicam frontend e API somente em loopback. O backend é um processo/worker; exposição em rede privada exige configuração explícita e não autoriza exposição pública.

Os serviços Compose, os comandos de execução/teste, o ciclo TDD e os critérios de integração estão detalhados no [contrato de implementação](./contrato-implementacao-poo.md).

### Contrato HTTP

O contrato OpenAPI define os corpos e respostas. Os endpoints de controle não recebem corpo.

| Método e rota | Finalidade | Comportamento requerido |
|---|---|---|
| `POST /api/simulacao/iniciar` | Iniciar jornada | Receber uma letra maiúscula `A`–`Z`, um algarismo `0`–`9` ou espaço em `tecla_entrada`, e `cenario_memoria` opcional (`normal` ou `page_fault`, default `normal`). Inicializar em OCIOSO. Retornar `409 Conflict` se houver sessão ativa, sem descartá-la; entrada inválida retorna `400 Bad Request`. |
| `POST /api/simulacao/pause` | Pausar jornada | Concluir a transição de componente em curso, suspender antes da próxima e retornar `200 OK` após PAUSADO. A resposta confirma `sessao_id`, `sequencia_evento` e o evento da transição que confirmou a pausa, para sincronizar a apresentação. Se não houver sessão ativa ou já estiver pausada, retornar `400 Bad Request`. |
| `POST /api/simulacao/resume` | Retomar jornada | Liberar o motor e retornar `200 OK`. Se já estiver RODANDO ou não houver sessão, retornar `400 Bad Request`. |
| `POST /api/simulacao/step` | Avançar uma transição | Exige PAUSADO; entra em AGUARDANDO_STEP, executa uma transição completa, publica evento e retorna a PAUSADO. A resposta `200 OK` ocorre após a conclusão e inclui sessão, sequência e evento confirmado; estado inadequado retorna `400 Bad Request`. |
| `GET /api/simulacao/status` | Consultar sessão | Consulta `estado_fsm`, `sessao_id`, módulo, componente e timestamp da última ação. Retorna `200 OK` enquanto ativa, inclusive AGUARDANDO_STEP; após término/limpeza, `404 Not Found` com `estado_fsm: OCIOSO`. |
| `GET /api/simulacao/eventos` | Receber eventos (SSE) | Mantém fluxo `text/event-stream`; sem `Last-Event-ID`, reproduz a sessão retida desde o primeiro evento; com ID válido, continua após ele. Histórico em memória, não persistido após reinício. |

**Corpos definidos:** início aceita, por exemplo, `{"tecla_entrada":"A","cenario_memoria":"normal"}`. `tecla_entrada` é obrigatória e representa o caractere lógico final: exatamente uma letra maiúscula `A`–`Z`, um algarismo `0`–`9` ou espaço. O make code scancode set 1 é uma associação didática e o driver preserva a caixa recebida; não se simula Shift, outros modificadores, break codes, acentos, pontuação ou teclas de função. O mapeamento consta no apêndice do ERS. `cenario_memoria` é opcional, com valores `normal` ou `page_fault`; omissão equivale a `normal`. Os endpoints `pause`, `resume` e `step` têm corpo vazio.

**Respostas:** início bem-sucedido (`200`) informa `mensagem`, `estado_fsm`,
`sessao_id` e `timestamp_inicio`. `pause` e `step` bem-sucedidos incluem
`sessao_id`, `sequencia_evento` e `evento` para sincronizar snapshot e
apresentação com a transição concluída. Comandos de controle incluem
`resultado: erro` se `step` ou `pause` aceito terminar em Page Fault, e
`resultado: sucesso` se `pause` concluir a última transição normalmente; erros
`400`, `409` e `500` incluem `erro`. Status (`200`) informa contexto ativo; sem
execução ativa responde `404` e OCIOSO no corpo.

**Proteção e ciclo de vida:** contexto ativo implica `409`; nunca é descartado por um início concorrente. Ao terminar normalmente ou por erro fatal, o servidor emite o evento terminal, libera lock/recursos e retorna a OCIOSO. O histórico SSE da última execução permanece em memória até o próximo início aceito. Não há rota de kill/reset.

**Concorrência de comandos:** operações que alteram a FSM são serializadas no processo único e avaliadas contra o estado resultante da operação anterior. Comandos inválidos não alteram o contexto.

### Evento de progresso

O formato de transporte é JSON sobre SSE. Cada frame usa `id: <sessao_id>:<sequencia>` e `data:` com o objeto abaixo. O histórico da sessão atual/última concluída permanece em memória; sem `Last-Event-ID`, o servidor reproduz os eventos retidos desde o primeiro; ID válido reproduz os posteriores, e um ID de outra sessão/indisponível faz replay desde o primeiro evento retido. Após reinício do processo não há replay.

```json
{
  "timestamp": "<data e hora ISO 8601>",
  "sessao_id": "<identificador único da execução>",
  "status_fsm": "RODANDO | PAUSADO | FINALIZADO",
  "modulo_atual": "<agrupamento arquitetural>",
  "componente_atual": "<componente atuante>",
  "tipo_evento": "TRANSICAO | ERRO | FINALIZACAO",
  "acao_executada": "<transformação executada>",
  "estado_do_dado": {}
}
```

`timestamp` segue ISO 8601 (`date-time`); `estado_do_dado` contém o snapshot após a ação do componente, como scancode/caractere, registrador, mapeamento ou cabeçalhos. `status_fsm` é o estado imediatamente após a ação e antes da próxima transição: RODANDO durante execução contínua, PAUSADO após pausa/step e FINALIZADO em conclusão/erro terminal. AGUARDANDO_STEP pode ser observado temporariamente em `GET status`, mas não é o estado do evento da transição concluída. Page Fault gera evento `ERRO` com estado FINALIZADO, sem swapping nem eventos posteriores. `OCIOSO` aparece em `GET status` quando não há execução ativa, não em eventos. Endereços, MAC e campos de frame/CRC são ilustrativos; não existe garantia de quadro válido para rede real nem cálculo bit-exato.

### Modelo conceitual

- **Objetos da simulação:** componentes hardware/SO e entidades da sessão são instâncias com responsabilidades encapsuladas.
- **Mensagens entre objetos:** os componentes recebem dados/contexto por métodos ou contratos explícitos e retornam o resultado da etapa sem acesso direto ao estado interno uns dos outros.
- **Expansibilidade:** a estrutura interna pode evoluir, mas interfaces externas e eventos públicos devem permanecer estáveis.
- **Dado da sessão:** entidade compartilhada pelos módulos, com payload, estado atual e histórico de transformações.
- **Componentes e subsistemas:** representam os elementos conceituais de hardware e software e as operações aplicadas ao dado.
- **FSM:** controla o ciclo de vida e o avanço da sessão.
- **Evento:** registro de uma mudança de componente/estado e da transformação correspondente.

O modelo é uma simulação pedagógica e não pretende reproduzir integralmente a implementação física de um computador ou o comportamento completo de um sistema operacional.

## 10. Critérios de aceitação

1. Ao iniciar com um caractere válido e sem sessão ativa, a simulação começa no estado inicial e o cliente consegue acompanhar o progresso pelo canal de eventos.
2. Ao tentar iniciar outra simulação enquanto uma execução está ativa, a API responde `409 Conflict` e o contexto da primeira sessão permanece intacto; não há sobrescrita nem descarte de contexto ativo.
3. O fluxo registra, em ordem, as transições de componente de todas as oito fases e não avança antes da transição atual.
4. Ao pausar, a transição de componente atual termina, mas o motor suspende antes da seguinte até retomada ou passo.
5. Ao executar um passo enquanto pausada, a FSM entra em AGUARDANDO_STEP, conclui exatamente uma transição, publica seu evento e volta a PAUSADO antes de responder.
6. A etapa de tradução relaciona o scancode recebido ao caractere lógico resultante conforme o mapa de teclado ativo simulado.
7. Com `cenario_memoria: "normal"`, a alocação demonstra a tradução de endereço virtual/físico. Com `page_fault`, é emitido evento terminal de erro antes da alocação, a FSM termina a sessão e não há eventos DMA/rede subsequentes.
8. A transferência DMA é representada como leitura do buffer e envio ao barramento de expansão sem ciclos de CPU para essa transferência.
9. O percurso de rede registra os cabeçalhos e a formação do quadro Ethernet, seguido da conversão simulada pelo PHY.
10. A apresentação mantém o intervalo visual configurado de `1000 ms` entre
    eventos, sem alterar o ritmo lógico do motor.
11. Comandos incompatíveis com o estado atual retornam `400 Bad Request`; início concorrente retorna `409 Conflict`; status sem sessão ativa retorna `404 Not Found` com estado OCIOSO.
12. Cada evento contém o schema obrigatório, timestamp ISO 8601 e ID SSE sequencial; replay via `Last-Event-ID` retorna eventos posteriores disponíveis em memória.
13. Erro interno irrecuperável publica evento terminal, libera recursos/lock e deixa o serviço OCIOSO para nova sessão.
14. `docker compose up --build` inicia a aplicação local com frontend e backend; o backend permanece em uma única instância/processo e a simulação não depende de serviços externos ou banco de dados.
15. O fluxo automatizado de testes via Compose executa os testes unitários e de integração de backend (incluindo HTTP/SSE), os testes do frontend e o smoke test ponta a ponta browser → frontend → API/SSE; falha em qualquer grupo resulta em comando não-zero e bloqueia considerar a mudança aprovada.
16. O processo de desenvolvimento demonstra Red → Green: o teste da funcionalidade é criado antes do código e sua falha inicial é verificada como falha da asserção/comportamento esperado, não como erro de ambiente ou coleta.
17. CI executa a suíte completa de regressão em containers em cada push/pull request e exige aprovação antes do merge; nenhum conjunto de testes pode ser omitido.
18. Os componentes pedagógicos existem como objetos instanciáveis e a interação entre componentes adjacentes é testada por mensagens/interfaces públicas.
19. A implementação atual pode usar estado interno simples ou casca mínima, mas deve possuir interfaces prontas para composição futura com objetos internos mais complexos, sem alterar os eventos externos.
20. A CPU demonstra fetch, decode e execute separadamente ou por mensagens encadeadas, mantendo UC/ULA/registradores simples nesta versão e preparados para expansão futura.
21. A interface gráfica mostra de forma integrada componente atual, ciclo da CPU, transformação do dado, memória, encapsulamento de rede e estado terminal, sem implementar ou alterar o motor.
22. Testes funcionais comprovam a integridade encadeada da jornada normal e o encerramento antes de alocação/DMA/rede no Page Fault.
23. Todos os componentes principais podem ser substituídos por implementações compostas sem alterar mensagem externa, resultado da transição, evento SSE ou sequência didática.
24. A matriz simples/composta cobre I/O, barramentos, CPU, Tabela de Páginas, RAM, DMA, camadas de rede, MAC, FIFO e PHY.

## 11. Premissas e pontos para detalhamento posterior

- A execução é mantida em memória e há apenas uma sessão ativa em uma única instância/processo; a aplicação local e as suítes automatizadas usam Docker Compose.
- SSE transporta atualizações unidirecionais; comandos de controle são chamadas HTTP. Replay cobre a sessão atual/última concluída e não persiste após reinício.
- Os parâmetros concretos de rede (endereços, portas, endereços MAC e protocolo de transporte) serão valores pedagógicos fixos definidos pela implementação, não entradas do usuário.
- O cenário de Page Fault é opcional e fatal, sem swapping/recuperação. Os endereços e limites são didáticos, não parâmetros de memória real.
- A primeira versão opera em localhost/rede privada confiável; exposição pública requer requisitos próprios e não está coberta.
- Não há metas quantitativas de desempenho nem medição de eficácia pedagógica no MVP.
- O mecanismo de cancelamento/reset de uma sessão ativa não está especificado e não faz parte dos requisitos desta versão.
- O TDD é validado pela evidência de execução do teste direcionado em vermelho antes da implementação; CI verifica as suítes em verde, não executa a etapa vermelha esperada.
- A imagem e os serviços de desenvolvimento/teste são definidos no contrato de implementação; não se adiciona banco de dados, broker ou serviço externo para satisfazer Docker Compose ou testes.

## 12. Fontes de requisitos e modelagem

- [Contrato de implementação](./contrato-implementacao-poo.md)
- [Divisão progressiva de tarefas](./divisao-tarefas-poo.md)
- [ERS](./documento-ers.md)
- [Diagrama de componentes](../modelagem-plantuml/1-Diagrama%20de%20Componentes.txt)
- [Módulo 1 — I/O e nascimento do dado](../modelagem-plantuml/2-Diagrama%20de%20Classes%20Módulo%201%20%28I%20e%20O%20e%20Nascimento%20do%20Dado%29.txt)
- [Módulo 2 — CPU e tradução](../modelagem-plantuml/2-Diagrama%20de%20Classes%20Módulo%202%20%28CPU%20e%20Tradução%29.txt)
- [Módulo 3 — Memória e sistema operacional](../modelagem-plantuml/2-Diagrama%20de%20Classes%20Módulo%203%20%28Memória%20e%20SO%29.txt)
- [Módulo 4 — Rede e encapsulamento OSI](../modelagem-plantuml/2-Diagrama%20de%20Classes%20Módulo%204%20%28Rede%20e%20Encapsulamento%20OSI%29.txt)
- [Diagrama de atividades — jornada do dado sob a FSM](../modelagem-plantuml/3-Diagrama%20de%20Atividades%20-%20A%20Jornada%20do%20Dado%20sob%20o%20FSM.txt)
- [Diagrama de atividades — pausa e retomada](../modelagem-plantuml/3-Diagrama%20de%20Atividades%20-%20O%20Fluxo%20de%20Controle%20%28Pause%20e%20Resume%29.txt)
- [Especificação OpenAPI da API REST](../documentos-extras/1-Especificação%20OpenAPI%20%28Swagger%29%20da%20API%20REST.txt)
- [Catálogo de eventos SSE e schemas JSON](../documentos-extras/2-Catálogo%20de%20Eventos%20SSE%20e%20Schemas%20JSON.txt)
- [Arquitetura de tratamento de erros e concorrência](../documentos-extras/3-Arquitetura%20de%20Tratamento%20de%20Erros%20e%20Concorrência.txt)
