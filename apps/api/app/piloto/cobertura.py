"""Indicador de cobertura do piloto territorial, issue #15, corte parcial.

Módulo puro, sem rede, sem banco e sem rota: recebe o conjunto esperado
(denominador vindo de fonte oficial) e o conjunto observado de um tipo de
registro e devolve o indicador com faltantes, duplicados e inesperados
nomeados. As regras de honestidade do projeto valem como código:

- cobertura parcial nunca é vendida como completa: ``complete`` exige
  correspondência exata entre esperado e observado único, sem faltante,
  sem duplicado e sem inesperado;
- valor ausente nunca é estimado: sem denominador conhecido
  (``esperado=None``) ou sem observação (``observado=None``) o status é
  ``unknown`` e a razão é ``None``, nunca zero nem chute;
- duplicado não mascara ausência: a razão conta registros únicos e o
  duplicado é nomeado à parte;
- falha de tipo complementar nunca derruba o principal: o resumo guarda
  o status do principal intacto e só impede declarar o piloto inteiro
  completo enquanto houver complementar parcial ou desconhecido.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class StatusCobertura(StrEnum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class MunicipioPiloto:
    codigo_ibge: str
    nome: str


@dataclass(frozen=True)
class RecortePiloto:
    """Recorte territorial do piloto, conferido na fonte oficial.

    É um retrato datado, não uma verdade permanente: antes de publicar
    qualquer conteúdo do piloto, reconferir na URL da fonte e atualizar
    ``conferido_em`` se a composição mudar.
    """

    regiao_imediata_codigo: str
    regiao_imediata_nome: str
    regiao_intermediaria_codigo: str
    regiao_intermediaria_nome: str
    uf_sigla: str
    municipios: tuple[MunicipioPiloto, ...]
    fonte_url: str
    conferido_em: str

    @property
    def codigos_esperados(self) -> tuple[str, ...]:
        return tuple(m.codigo_ibge for m in self.municipios)


# Região geográfica imediata de Piracicaba (IBGE 350040), na região
# intermediária de Campinas (3510), SP. Composição conferida ao vivo na
# API de Localidades do IBGE em 01/01/2027: 11 municípios.
RECORTE_PILOTO = RecortePiloto(
    regiao_imediata_codigo="350040",
    regiao_imediata_nome="Piracicaba",
    regiao_intermediaria_codigo="3510",
    regiao_intermediaria_nome="Campinas",
    uf_sigla="SP",
    municipios=(
        MunicipioPiloto("3500600", "Águas de São Pedro"),
        MunicipioPiloto("3510401", "Capivari"),
        MunicipioPiloto("3511706", "Charqueada"),
        MunicipioPiloto("3526407", "Laranjal Paulista"),
        MunicipioPiloto("3530904", "Mombuca"),
        MunicipioPiloto("3538709", "Piracicaba"),
        MunicipioPiloto("3542107", "Rafard"),
        MunicipioPiloto("3544004", "Rio das Pedras"),
        MunicipioPiloto("3545159", "Saltinho"),
        MunicipioPiloto("3547007", "Santa Maria da Serra"),
        MunicipioPiloto("3550407", "São Pedro"),
    ),
    fonte_url=(
        "https://servicodados.ibge.gov.br/api/v1/localidades/"
        "regioes-imediatas/350040/municipios"
    ),
    conferido_em="2027-01-01",
)


@dataclass(frozen=True)
class IndicadorCobertura:
    tipo: str
    status: StatusCobertura
    esperado: int | None
    observado_unico: int | None
    razao: float | None
    faltantes: tuple[str, ...]
    duplicados: tuple[str, ...]
    inesperados: tuple[str, ...]
    divulgacao: str

    @property
    def percentual(self) -> float | None:
        """Percentual só quando a razão é conhecida, nunca estimado."""
        if self.razao is None:
            return None
        return self.razao * 100


def _validar_ids(ids: object, rotulo: str) -> list[str]:
    if isinstance(ids, (str, bytes)) or not isinstance(ids, (list, tuple)):
        raise TypeError(f"{rotulo} deve ser lista ou tupla de identificadores")
    validados: list[str] = []
    for item in ids:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"{rotulo} contém identificador inválido: {item!r}")
        validados.append(item.strip())
    return validados


def _validar_esperado(ids: object) -> list[str]:
    """Denominador válido: identificadores válidos, não vazio, sem duplicado."""
    validados = _validar_ids(ids, "esperado")
    if not validados:
        raise ValueError("esperado vazio não é denominador válido")
    if len(set(validados)) != len(validados):
        raise ValueError("esperado contém identificadores duplicados")
    return validados


def calcular_cobertura(
    tipo: str,
    esperado: list[str] | tuple[str, ...] | None,
    observado: list[str] | tuple[str, ...] | None,
) -> IndicadorCobertura:
    """Calcula o indicador de um tipo de registro do piloto.

    ``esperado=None`` significa denominador desconhecido (a fonte não
    informou o universo) e ``observado=None`` significa que ainda não
    houve observação; os dois geram ``unknown`` com razão ``None``.
    Conjunto esperado vazio é entrada inválida, não cobertura zero.
    O lado presente é validado por inteiro mesmo quando o outro é
    ``None``: denominador vazio, identificador em branco ou duplicado
    no esperado e observado inválido levantam erro também no caminho
    ``unknown``.
    """
    if not isinstance(tipo, str) or not tipo.strip():
        raise ValueError("tipo deve ser texto não vazio")
    tipo = tipo.strip()

    if esperado is None or observado is None:
        # Entrada inválida é recusada também no caminho unknown: o lado
        # presente é validado por inteiro antes de devolver o indicador,
        # para defeito de origem não se esconder atrás da ausência do
        # outro lado.
        esperado_validado = None if esperado is None else _validar_esperado(esperado)
        if observado is not None:
            _validar_ids(observado, "observado")
        motivo = (
            "denominador desconhecido, a fonte não informou o universo esperado"
            if esperado is None
            else "ainda sem observação deste tipo de registro"
        )
        return IndicadorCobertura(
            tipo=tipo,
            status=StatusCobertura.UNKNOWN,
            esperado=None if esperado_validado is None else len(esperado_validado),
            observado_unico=None,
            razao=None,
            faltantes=(),
            duplicados=(),
            inesperados=(),
            divulgacao=f"Cobertura de {tipo} desconhecida: {motivo}.",
        )

    esperado_ids = _validar_esperado(esperado)
    observado_ids = _validar_ids(observado, "observado")

    esperado_set = set(esperado_ids)
    contagem: dict[str, int] = {}
    for item in observado_ids:
        contagem[item] = contagem.get(item, 0) + 1
    observado_set = set(contagem)
    presentes = esperado_set & observado_set
    faltantes = tuple(sorted(esperado_set - observado_set))
    duplicados = tuple(sorted(i for i, n in contagem.items() if n > 1))
    inesperados = tuple(sorted(observado_set - esperado_set))
    razao = len(presentes) / len(esperado_set)

    if not faltantes and not duplicados and not inesperados:
        status = StatusCobertura.COMPLETE
        divulgacao = (
            f"Cobertura de {tipo} completa: {len(presentes)} de "
            f"{len(esperado_set)} registros esperados presentes, sem "
            "faltantes, duplicados ou inesperados."
        )
    else:
        status = StatusCobertura.PARTIAL
        partes = [
            (
                f"Cobertura de {tipo} parcial: {len(presentes)} de "
                f"{len(esperado_set)} registros esperados presentes"
            )
        ]
        if faltantes:
            partes.append(f"faltantes nomeados: {', '.join(faltantes)}")
        if duplicados:
            partes.append(f"duplicados nomeados: {', '.join(duplicados)}")
        if inesperados:
            partes.append(f"inesperados nomeados: {', '.join(inesperados)}")
        divulgacao = "; ".join(partes) + "."

    return IndicadorCobertura(
        tipo=tipo,
        status=status,
        esperado=len(esperado_set),
        observado_unico=len(presentes),
        razao=razao,
        faltantes=faltantes,
        duplicados=duplicados,
        inesperados=inesperados,
        divulgacao=divulgacao,
    )


@dataclass(frozen=True)
class ResumoPiloto:
    status_principal: StatusCobertura
    status_geral: StatusCobertura
    indicadores: tuple[IndicadorCobertura, ...]
    divulgacao: str


def resumir_piloto(
    principais: list[IndicadorCobertura] | tuple[IndicadorCobertura, ...],
    complementares: list[IndicadorCobertura] | tuple[IndicadorCobertura, ...] = (),
) -> ResumoPiloto:
    """Resume o piloto sem deixar complementar derrubar o principal.

    ``status_principal`` depende só dos tipos principais. O
    ``status_geral`` só é ``complete`` quando principais e
    complementares estão completos; complementar parcial ou
    desconhecido não apaga nem rebaixa o indicador principal, mas
    impede vender o piloto inteiro como completo e fica nomeado na
    divulgação.
    """
    if not principais:
        raise ValueError("resumo exige ao menos um tipo principal")
    todos = tuple(principais) + tuple(complementares)
    tipos = [i.tipo for i in todos]
    if len(set(tipos)) != len(tipos):
        raise ValueError("tipos de registro repetidos no resumo")

    def _combinar(indicadores: tuple[IndicadorCobertura, ...]) -> StatusCobertura:
        statuses = {i.status for i in indicadores}
        if statuses == {StatusCobertura.COMPLETE}:
            return StatusCobertura.COMPLETE
        if StatusCobertura.PARTIAL in statuses:
            return StatusCobertura.PARTIAL
        return StatusCobertura.UNKNOWN

    status_principal = _combinar(tuple(principais))
    status_geral = _combinar(todos)
    divulgacao = " ".join(i.divulgacao for i in todos)
    return ResumoPiloto(
        status_principal=status_principal,
        status_geral=status_geral,
        indicadores=todos,
        divulgacao=divulgacao,
    )
