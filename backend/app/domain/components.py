from dataclasses import dataclass, field
from typing import Protocol

from app.domain.models import MemoryScenario


@dataclass(frozen=True, slots=True)
class ComponentMessage:
    tecla_entrada: str
    scancode: str
    cenario_memoria: MemoryScenario
    cabecalhos: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class InstrucaoDidatica:
    operacao: str
    argumento: str


@dataclass(frozen=True, slots=True)
class ComponentResult:
    data_updates: dict[str, object] = field(default_factory=dict)
    continue_journey: bool = True


class ComponenteSimulado(Protocol):
    def process(self, message: ComponentMessage) -> ComponentResult: ...


class _SimpleComponent:
    def __init__(self) -> None:
        self.last_result: ComponentResult | None = None

    def _finish(self, updates: dict[str, object], continue_journey: bool = True) -> ComponentResult:
        result = ComponentResult(updates, continue_journey)
        self.last_result = result
        return result


class MatrizContatos(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish(
            {
                "circuito_fechado": True,
                "linha_ativa": 2,
                "coluna_ativa": 3,
                "variacao_tensao": "5.0V",
            }
        )


class MicrocontroladorTeclado(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish(
            {
                "scancode": message.scancode,
                "scancode_gerado": message.scancode,
                "protocolo_periferico": "USB (representação didática)",
            }
        )


class CaboConexao(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish(
            {
                "pulsos_diferenciais": True,
                "protocolo_transmissao": "USB (representação didática)",
            }
        )


class PortaFisica(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({"pulsos_recebidos": True, "porta_conectada": True})


class ControladorInterface(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish(
            {
                "scancode_recebido": message.scancode,
                "interface_decodificada": True,
            }
        )


class Chipset(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({"dado_retido_no_chipset": True, "chipset_ocupado": False})


class APIC(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({"irq_levantada": True, "irq_prioridade": 1})


class BarramentoSistema(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({"dado_no_barramento_sistema": True, "via_liberada": True})


class UnidadeControle(_SimpleComponent):
    def decode(self, scancode: str) -> InstrucaoDidatica:
        return InstrucaoDidatica(operacao="mov", argumento=scancode)


class ULA(_SimpleComponent):
    def execute(self, instruction: InstrucaoDidatica) -> str:
        return instruction.argumento


class Registrador(_SimpleComponent):
    def __init__(self) -> None:
        super().__init__()
        self.value: str | None = None

    def write(self, value: str) -> None:
        self.value = value


class CPU(_SimpleComponent):
    def __init__(self) -> None:
        super().__init__()
        self.unidade_controle = UnidadeControle()
        self.ula = ULA()
        self.registrador = Registrador()

    def fetch(self, scancode: str) -> str:
        return scancode

    def decode(self, scancode: str) -> InstrucaoDidatica:
        return self.unidade_controle.decode(scancode)

    def execute(self, instruction: InstrucaoDidatica) -> str:
        scancode = self.ula.execute(instruction)
        self.registrador.write(scancode)
        return scancode

    def process(self, message: ComponentMessage) -> ComponentResult:
        fetched = self.fetch(message.scancode)
        decoded = self.decode(fetched)
        executed = self.execute(decoded)
        return self._finish(
            {
                "interrupcao_atendida": True,
                "registradores": {"RAX": executed},
                "cpu_ciclos_simulados": 1,
                "cpu_fetch_executado": True,
                "cpu_decode_executado": True,
                "cpu_execute_executado": True,
            }
        )


class DriverTecladoOS(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish(
            {
                "driver_assumiu_controle": True,
                "caractere_traduzido": message.tecla_entrada,
            }
        )


class BarramentoMemoria(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({})


class TabelaPaginas(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        if message.cenario_memoria is MemoryScenario.PAGE_FAULT:
            return self._finish(
                {
                    "endereco_virtual": "0xDEAD",
                    "pagina_mapeada": False,
                    "page_fault": True,
                    "buffer_alocado": False,
                },
                continue_journey=False,
            )
        return self._finish(
            {
                "endereco_virtual": "0x1000",
                "endereco_fisico": "0x1A2B",
                "pagina_mapeada": True,
                "page_fault": False,
            }
        )


class DiretorioPaginas(_SimpleComponent):
    def consultar(self, endereco_virtual: str) -> str:
        return endereco_virtual


class EntradaTabelaPaginas(_SimpleComponent):
    def traduzir(self, endereco_virtual: str) -> str:
        return "0x1A2B" if endereco_virtual != "0xDEAD" else ""


class TLB(_SimpleComponent):
    def consultar(self, endereco_virtual: str) -> str:
        return "0x1A2B" if endereco_virtual != "0xDEAD" else ""


class ComposedTabelaPaginas(TabelaPaginas):
    def __init__(self) -> None:
        super().__init__()
        self.diretorio = DiretorioPaginas()
        self.entrada = EntradaTabelaPaginas()
        self.tlb = TLB()

    def process(self, message: ComponentMessage) -> ComponentResult:
        if message.cenario_memoria is MemoryScenario.PAGE_FAULT:
            return self._finish(
                {
                    "endereco_virtual": "0xDEAD",
                    "pagina_mapeada": False,
                    "page_fault": True,
                    "buffer_alocado": False,
                },
                continue_journey=False,
            )
        physical = self.tlb.consultar("0x1000") or self.entrada.traduzir("0x1000")
        self.diretorio.consultar("0x1000")
        return self._finish(
            {
                "endereco_virtual": "0x1000",
                "endereco_fisico": physical,
                "pagina_mapeada": True,
                "page_fault": False,
            }
        )


class GerenciadorMemoria(_SimpleComponent):
    def __init__(self, tabela_paginas: TabelaPaginas | None = None) -> None:
        super().__init__()
        self.tabela_paginas = tabela_paginas or TabelaPaginas()

    def process(self, message: ComponentMessage) -> ComponentResult:
        return self.tabela_paginas.process(message)


class MemoriaRAM(_SimpleComponent):
    def __init__(self) -> None:
        super().__init__()
        self.buffer = None

    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({})


class BufferTemporario(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish(
            {
                "buffer_alocado": True,
                "buffer_endereco_inicio": "0x1A2B",
                "buffer_endereco_fim": "0x1A2C",
            }
        )


class CanalDMA(_SimpleComponent):
    def transferir(self) -> bool:
        return True

    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({"dma_leu_buffer": self.transferir()})


class ContadorDMA(_SimpleComponent):
    def iniciar(self) -> bool:
        return True

    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({"dma_usou_cpu": not self.iniciar()})


class BarramentoExpansao(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({"barramento_expansao": "PCIe (representação didática)"})


class ControladorDMA(_SimpleComponent):
    def __init__(self) -> None:
        super().__init__()
        self.canal = CanalDMA()
        self.contador = ContadorDMA()

    def process(self, message: ComponentMessage) -> ComponentResult:
        canal = self.canal.process(message)
        contador = self.contador.process(message)
        return self._finish(
            {
                "dma_executado": True,
                **canal.data_updates,
                **contador.data_updates,
                "barramento_expansao": "PCIe (representação didática)",
            }
        )


class L7Aplicacao(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish(
            {
                "payload_rede": message.tecla_entrada,
                "protocolo_aplicacao": "mensagem didática",
            }
        )


class L6Apresentacao(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({"dados_codificados": True, "formato_codificacao": "UTF-8 (didático)"})


class L5Sessao(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({"sessao_rede_estabelecida": True, "id_sessao_rede": "sessao-didatica"})


class L4Transporte(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        headers = list(message.cabecalhos)
        headers.append("UDP")
        return self._finish(
            {
                "cabecalhos": headers,
                "transporte": "UDP",
                "porta_origem": 49152,
                "porta_destino": 9000,
            }
        )


class L3Rede(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        headers = list(message.cabecalhos)
        headers.append("IP")
        return self._finish(
            {
                "cabecalhos": headers,
                "ip_origem": "192.0.2.10",
                "ip_destino": "192.0.2.20",
            }
        )


class FrameEthernet(_SimpleComponent):
    def montar(self) -> list[str]:
        return ["quadro didático"]

    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({"fila_fifo": self.montar(), "quadro_ethernet": True})


class ControladorMAC(_SimpleComponent):
    def __init__(self) -> None:
        super().__init__()
        self.frame = FrameEthernet()

    def process(self, message: ComponentMessage) -> ComponentResult:
        frame = self.frame.process(message)
        return self._finish(
            {
                "mac_origem": "02:00:00:00:00:01",
                "mac_destino": "02:00:00:00:00:02",
                **frame.data_updates,
            }
        )


class SRAM(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({"fifo_liberada": True, "quadros_na_fila": 0})


class ControladorPHY(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish(
            {
                "phy_conversao_concluida": True,
                "sinais_phy": "sinais_fisicos_simulados",
                "transmissao_externa": False,
            }
        )


class ConectorSaida(_SimpleComponent):
    def process(self, message: ComponentMessage) -> ComponentResult:
        return self._finish({})


class ComponentRegistry:
    def __init__(self) -> None:
        self.components: dict[str, ComponenteSimulado] = {
            "MatrizContatos": MatrizContatos(),
            "MicrocontroladorTeclado": MicrocontroladorTeclado(),
            "CaboConexao": CaboConexao(),
            "PortaFisica": PortaFisica(),
            "ControladorInterface": ControladorInterface(),
            "Chipset": Chipset(),
            "APIC": APIC(),
            "BarramentoSistema": BarramentoSistema(),
            "CPU": CPU(),
            "DriverTecladoOS": DriverTecladoOS(),
            "BarramentoMemoria": BarramentoMemoria(),
            "GerenciadorMemoria": GerenciadorMemoria(),
            "TabelaPaginas": TabelaPaginas(),
            "MemoriaRAM": MemoriaRAM(),
            "BufferTemporario": BufferTemporario(),
            "ControladorDMA": ControladorDMA(),
            "BarramentoExpansao": BarramentoExpansao(),
            "L7Aplicacao": L7Aplicacao(),
            "L6Apresentacao": L6Apresentacao(),
            "L5Sessao": L5Sessao(),
            "L4Transporte": L4Transporte(),
            "L3Rede": L3Rede(),
            "ControladorMAC": ControladorMAC(),
            "SRAM": SRAM(),
            "ControladorPHY": ControladorPHY(),
            "ConectorSaida": ConectorSaida(),
        }

    def get(self, name: str) -> ComponenteSimulado:
        aliases = {
            "UnidadeControle": "CPU",
            "GerenciadorMemoria": "GerenciadorMemoria",
            "L7_Aplicacao": "L7Aplicacao",
            "L6_Apresentacao": "L6Apresentacao",
            "L5_Sessao": "L5Sessao",
            "L4_Transporte": "L4Transporte",
            "L3_Rede": "L3Rede",
        }
        resolved = aliases.get(name, name)
        try:
            return self.components[resolved]
        except KeyError as error:
            raise KeyError(f"Componente desconhecido: {name}") from error
