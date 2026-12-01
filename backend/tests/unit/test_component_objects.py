from app.domain.components import (
    CPU,
    CanalDMA,
    ComponentMessage,
    ComponentRegistry,
    ComposedTabelaPaginas,
    ConectorSaida,
    ControladorDMA,
    ControladorMAC,
    FrameEthernet,
    InstrucaoDidatica,
    MatrizContatos,
    MemoriaRAM,
    TabelaPaginas,
)
from app.domain.journey import Journey
from app.domain.models import JourneyComponent, MemoryScenario, SimulationSession


def message_for(session: SimulationSession) -> ComponentMessage:
    return ComponentMessage(
        tecla_entrada=session.input_character,
        scancode=session.scancode,
        cenario_memoria=session.scenario,
        cabecalhos=tuple(session.data.get("cabecalhos", [])),
    )


def test_registry_exposes_instantiable_component_objects():
    registry = ComponentRegistry()

    assert isinstance(registry.get("MatrizContatos"), MatrizContatos)
    assert isinstance(registry.get("CPU"), CPU)
    assert len(registry.components) >= 21


def test_component_receives_message_and_returns_result_without_mutating_session():
    session = SimulationSession.create("A")
    original = session.data_snapshot()

    result = MatrizContatos().process(message_for(session))

    assert result.data_updates["circuito_fechado"] is True
    assert session.data_snapshot() == original


def test_cpu_has_fetch_decode_execute_cycle():
    session = SimulationSession.create("A")
    cpu = CPU()

    result = cpu.process(message_for(session))

    assert result.data_updates["cpu_fetch_executado"] is True
    assert result.data_updates["cpu_decode_executado"] is True
    assert result.data_updates["cpu_execute_executado"] is True
    assert result.data_updates["registradores"] == {"RAX": "0x1E"}


def test_cpu_decode_returns_didactic_instruction_dto():
    cpu = CPU()
    instruction = cpu.decode("0x1E")

    assert isinstance(instruction, InstrucaoDidatica)
    assert instruction.operacao == "mov"
    assert instruction.argumento == "0x1E"


def test_all_registered_components_implement_process_protocol():
    registry = ComponentRegistry()

    for component in registry.components.values():
        assert callable(getattr(component, "process", None))


def test_dma_composition_and_mac_frame_preserve_external_results():
    session = SimulationSession.create("A")
    message = message_for(session)

    dma = ControladorDMA()
    dma_result = dma.process(message).data_updates
    assert dma_result["dma_leu_buffer"] is True
    assert dma_result["dma_usou_cpu"] is False
    assert CanalDMA().process(message).data_updates["dma_leu_buffer"] is True

    mac = ControladorMAC()
    mac_result = mac.process(message).data_updates
    frame_result = FrameEthernet().process(message).data_updates
    assert mac_result["quadro_ethernet"] == frame_result["quadro_ethernet"]
    assert mac_result["fila_fifo"] == frame_result["fila_fifo"]


def test_structural_components_return_results_without_snapshot_keys():
    session = SimulationSession.create("A")
    message = message_for(session)

    assert MemoriaRAM().process(message).data_updates == {}
    assert ConectorSaida().process(message).data_updates == {}


def test_simple_and_composed_page_tables_have_equivalent_external_result():
    simple_session = SimulationSession.create("A", MemoryScenario.NORMAL)
    composed_session = SimulationSession.create("A", MemoryScenario.NORMAL)

    simple = (
        TabelaPaginas()
        .process(
            ComponentMessage(
                tecla_entrada=simple_session.input_character,
                scancode=simple_session.scancode,
                cenario_memoria=simple_session.scenario,
            )
        )
        .data_updates
    )
    composed = (
        ComposedTabelaPaginas()
        .process(
            ComponentMessage(
                tecla_entrada=composed_session.input_character,
                scancode=composed_session.scancode,
                cenario_memoria=composed_session.scenario,
            )
        )
        .data_updates
    )

    assert simple["pagina_mapeada"] is True
    assert composed["pagina_mapeada"] is True
    assert composed["endereco_fisico"] == simple["endereco_fisico"]


def test_composed_page_table_can_produce_terminal_page_fault():
    session = SimulationSession.create("A", MemoryScenario.PAGE_FAULT)

    result = ComposedTabelaPaginas().process(message_for(session))

    assert result.continue_journey is False
    assert result.data_updates["page_fault"] is True
    assert result.data_updates["buffer_alocado"] is False


def test_journey_applies_cpu_object_cycle_to_session_snapshot():
    session = SimulationSession.create("A")

    while session.transition_index < 8:
        Journey().advance(session)

    event = Journey().advance(session)

    assert event.component is JourneyComponent.CPU_CONTROL_UNIT
    assert event.snapshot["estado_do_dado"]["cpu_fetch_executado"] is True
    assert event.snapshot["estado_do_dado"]["cpu_decode_executado"] is True
    assert event.snapshot["estado_do_dado"]["cpu_execute_executado"] is True


def test_normal_journey_uses_component_objects_for_full_integrity_chain():
    session = SimulationSession.create("A")
    journey = Journey()

    while not session.is_terminal:
        journey.advance(session)

    assert session.data["scancode"] == "0x1E"
    assert session.data["caractere_traduzido"] == "A"
    assert session.data["endereco_fisico"] == "0x1A2B"
    assert session.data["dma_usou_cpu"] is False
    assert session.data["cabecalhos"] == ["UDP", "IP"]
    assert session.data["phy_conversao_concluida"] is True
