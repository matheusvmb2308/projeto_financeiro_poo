from dataclasses import dataclass

import pytest

from financeiro.infraestrutura.barramento_em_memoria import BarramentoEmMemoria


@dataclass(frozen=True)
class Ping:
    n: int


@dataclass(frozen=True)
class Pong:
    n: int


class TestBarramentoEmMemoria:

    def test_entrega_o_evento_a_quem_se_inscreveu_no_seu_tipo(self) -> None:
        barramento, recebidos = BarramentoEmMemoria(), []
        barramento.inscrever(Ping, recebidos.append)
        barramento.publicar(Ping(1))
        assert recebidos == [Ping(1)]

    def test_nao_entrega_eventos_de_outros_tipos(self) -> None:
        barramento, recebidos = BarramentoEmMemoria(), []
        barramento.inscrever(Ping, recebidos.append)
        barramento.publicar(Pong(1))
        assert recebidos == []

    def test_publicar_sem_assinantes_nao_faz_nada(self) -> None:
        BarramentoEmMemoria().publicar(Ping(1))

    def test_varios_manipuladores_recebem_na_ordem_da_inscricao(self) -> None:
        barramento, ordem = BarramentoEmMemoria(), []
        barramento.inscrever(Ping, lambda e: ordem.append("a"))
        barramento.inscrever(Ping, lambda e: ordem.append("b"))
        barramento.publicar(Ping(1))
        assert ordem == ["a", "b"]

    def test_por_padrao_o_erro_de_um_manipulador_sobe_e_os_seguintes_nao_rodam(self) -> None:
        barramento, ordem = BarramentoEmMemoria(), []

        def quebra(evento) -> None:
            raise RuntimeError("falhou")

        barramento.inscrever(Ping, quebra)
        barramento.inscrever(Ping, lambda e: ordem.append("depois"))
        with pytest.raises(RuntimeError):
            barramento.publicar(Ping(1))
        assert ordem == []

    def test_com_ao_falhar_o_erro_e_isolado_e_os_seguintes_continuam(self) -> None:
        falhas, ordem = [], []
        barramento = BarramentoEmMemoria(ao_falhar=lambda e, m, erro: falhas.append((e, str(erro))))

        def quebra(evento) -> None:
            raise RuntimeError("falhou")

        barramento.inscrever(Ping, quebra)
        barramento.inscrever(Ping, lambda e: ordem.append("depois"))
        barramento.publicar(Ping(7))
        assert ordem == ["depois"]
        assert falhas == [(Ping(7), "falhou")]

    def test_manipulador_pode_ser_objeto_com_call(self) -> None:
        class Contador:
            total = 0

            def __call__(self, evento: Ping) -> None:
                self.total += evento.n

        contador, barramento = Contador(), BarramentoEmMemoria()
        barramento.inscrever(Ping, contador)
        barramento.publicar(Ping(2))
        barramento.publicar(Ping(3))
        assert contador.total == 5
