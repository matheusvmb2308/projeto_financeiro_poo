from decimal import Decimal

from financeiro.aplicacao.resultado_simulacao import ResultadoSimulacao
from financeiro.dominio.estrategia_rendimento import EstrategiaRendimento
from financeiro.dominio.investimento import Investimento


class SimularInvestimento:
    """Caso de uso: quanto uma aplicação renderia em `meses`, pela estratégia escolhida."""

    def executar(
        self,
        nome: str,
        valor_aplicado: Decimal | int | float | str,
        meses: int,
        estrategia: EstrategiaRendimento,
    ) -> ResultadoSimulacao:
        investimento = Investimento(nome, valor_aplicado, estrategia)
        return ResultadoSimulacao(
            nome=investimento.nome,
            valor_aplicado=investimento.valor_aplicado,
            meses=meses,
            rendimento=investimento.rendimento(meses),
            montante=investimento.montante(meses),
        )
