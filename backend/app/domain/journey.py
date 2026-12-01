from dataclasses import dataclass
from datetime import UTC, datetime

from app.domain.components import (
    ComponenteSimulado,
    ComponentMessage,
    ComponentRegistry,
)
from app.domain.models import (
    InvalidSimulationInput,
    JourneyComponent,
    JourneyPhase,
    SimulationEvent,
    SimulationEventType,
    SimulationSession,
    SimulationState,
)


@dataclass(frozen=True, slots=True)
class _Transition:
    phase: JourneyPhase
    component: JourneyComponent
    action: str
    component_name: str


_TRANSITIONS = (
    _Transition(
        JourneyPhase.DATA_BIRTH,
        JourneyComponent.CONTACT_MATRIX,
        "Circuito da tecla fechado e variação de tensão gerada",
        "MatrizContatos",
    ),
    _Transition(
        JourneyPhase.DATA_BIRTH,
        JourneyComponent.KEYBOARD_CONTROLLER,
        "Scancode didático set 1 gerado",
        "MicrocontroladorTeclado",
    ),
    _Transition(
        JourneyPhase.DATA_BIRTH,
        JourneyComponent.CONNECTION_CABLE,
        "Scancode transmitido como pulsos diferenciais didáticos",
        "CaboConexao",
    ),
    _Transition(
        JourneyPhase.IO,
        JourneyComponent.PHYSICAL_PORT,
        "Pulsos recebidos pela porta física",
        "PortaFisica",
    ),
    _Transition(
        JourneyPhase.IO,
        JourneyComponent.INTERFACE_CONTROLLER,
        "Sinal recebido e scancode decodificado",
        "ControladorInterface",
    ),
    _Transition(
        JourneyPhase.IO,
        JourneyComponent.CHIPSET,
        "Dado retido temporariamente no chipset",
        "Chipset",
    ),
    _Transition(
        JourneyPhase.IO,
        JourneyComponent.APIC,
        "IRQ levantada para atendimento da CPU",
        "APIC",
    ),
    _Transition(
        JourneyPhase.IO,
        JourneyComponent.SYSTEM_BUS,
        "Dado disponibilizado no barramento do sistema",
        "BarramentoSistema",
    ),
    _Transition(
        JourneyPhase.CPU,
        JourneyComponent.CPU_CONTROL_UNIT,
        "Interrupção atendida e ciclo fetch/decode/execute concluído",
        "UnidadeControle",
    ),
    _Transition(
        JourneyPhase.OPERATING_SYSTEM,
        JourneyComponent.KEYBOARD_DRIVER,
        "Driver traduziu o scancode para o caractere lógico",
        "DriverTecladoOS",
    ),
    _Transition(
        JourneyPhase.MEMORY,
        JourneyComponent.MEMORY_MANAGER,
        "Endereço virtual traduzido e mapeamento validado",
        "GerenciadorMemoria",
    ),
    _Transition(
        JourneyPhase.MEMORY,
        JourneyComponent.TEMPORARY_BUFFER,
        "Dado alocado no buffer físico da RAM",
        "BufferTemporario",
    ),
    _Transition(
        JourneyPhase.DMA,
        JourneyComponent.DMA_CONTROLLER,
        "DMA leu o buffer sem ciclos simulados da CPU",
        "ControladorDMA",
    ),
    _Transition(
        JourneyPhase.NETWORK,
        JourneyComponent.APPLICATION_LAYER,
        "Camada de aplicação preparou o payload",
        "L7_Aplicacao",
    ),
    _Transition(
        JourneyPhase.NETWORK,
        JourneyComponent.PRESENTATION_LAYER,
        "Camada de apresentação codificou o payload",
        "L6_Apresentacao",
    ),
    _Transition(
        JourneyPhase.NETWORK,
        JourneyComponent.SESSION_LAYER,
        "Camada de sessão estabeleceu sessão didática",
        "L5_Sessao",
    ),
    _Transition(
        JourneyPhase.NETWORK,
        JourneyComponent.TRANSPORT_LAYER,
        "Cabeçalho de transporte UDP adicionado",
        "L4_Transporte",
    ),
    _Transition(
        JourneyPhase.NETWORK,
        JourneyComponent.NETWORK_LAYER,
        "Cabeçalho de rede IP adicionado",
        "L3_Rede",
    ),
    _Transition(
        JourneyPhase.NETWORK,
        JourneyComponent.MAC_CONTROLLER,
        "Quadro Ethernet didático enfileirado na FIFO",
        "ControladorMAC",
    ),
    _Transition(
        JourneyPhase.NETWORK,
        JourneyComponent.NETWORK_FIFO,
        "FIFO liberou o quadro para o PHY",
        "SRAM",
    ),
    _Transition(
        JourneyPhase.PHYSICAL_OUTPUT,
        JourneyComponent.PHY_CONTROLLER,
        "PHY converteu o quadro em sinais físicos simulados",
        "ControladorPHY",
    ),
)

_ACTIONS_BY_COMPONENT = {
    JourneyComponent.MEMORY_MANAGER: "Page Fault fatal antes da alocação do buffer",
}


class Journey:
    components = tuple(transition.component for transition in _TRANSITIONS)

    def __init__(
        self,
        registry: ComponentRegistry | None = None,
    ) -> None:
        self.registry = registry or ComponentRegistry()

    def advance(self, session: SimulationSession) -> SimulationEvent:
        if session.is_terminal:
            raise InvalidSimulationInput("A jornada já foi encerrada.")
        if session.transition_index >= len(_TRANSITIONS):
            raise InvalidSimulationInput("A jornada não possui transições restantes.")

        transition = _TRANSITIONS[session.transition_index]
        session.current_phase = transition.phase
        session.current_component = transition.component

        component: ComponenteSimulado = self.registry.get(transition.component_name)
        message = ComponentMessage(
            tecla_entrada=session.input_character,
            scancode=session.scancode,
            cenario_memoria=session.scenario,
            cabecalhos=tuple(session.data.get("cabecalhos", [])),
        )
        result = component.process(message)
        session.data.update(result.data_updates)

        session.transition_index += 1
        session.last_action_at = datetime.now(UTC)

        terminal_result: str | None = None
        event_type = SimulationEventType.TRANSITION
        action = transition.action

        if transition.component is JourneyComponent.MEMORY_MANAGER and not result.continue_journey:
            session.state = SimulationState.FINISHED
            event_type = SimulationEventType.ERROR
            action = _ACTIONS_BY_COMPONENT[transition.component]
            terminal_result = "erro"
        elif session.transition_index == len(_TRANSITIONS):
            session.state = SimulationState.FINISHED
            event_type = SimulationEventType.FINALIZATION
            terminal_result = "sucesso"

        return SimulationEvent(
            timestamp=session.last_action_at,
            session_id=session.session_id,
            state=session.state,
            phase=transition.phase,
            component=transition.component,
            action=action,
            event_type=event_type,
            data_snapshot=session.data_snapshot(),
            terminal_result=terminal_result,
        )
