"""Vigia de frescor da ingestão federal, corte parcial da issue #13.

Avalia, sem rede e sem banco, se a última coleta bem-sucedida
registrada pelo pipeline (``app.ingestion.pipeline``) ainda está
dentro de uma cadência esperada **configurada por quem chama**. A
cadência não é calendário oficial da fonte: a ficha de
``ibge-localidades`` no catálogo declara "sem calendário fixo, reflete
a base vigente", e este módulo não inventa periodicidade oficial nem
assume valor padrão. Sem cadência configurada, o estado é ``unknown``.

A evidência é o resumo de execução que o pipeline já grava em
``execucao.json`` (``PipelineResult.summary()``). Só conta como última
coleta bem-sucedida o resumo íntegro da mesma forma que o pipeline
produz: fonte aprovada no catálogo e com coletor, ``status``
``succeeded``, etapa final, carga gerável, não publicável, artefatos
brutos oficiais com SHA-256 e relatório de qualidade aprovado da
mesma coleta, com cobertura parcial ou desconhecida nomeada. Frescor
não publica nada: versões seguem ``draft`` e cobertura parcial nunca
vira dado publicado por estar fresca.

Estados possíveis:

- ``fresh``: idade da última coleta íntegra menor ou igual à
  cadência configurada. A fronteira exata conta como fresca.
- ``stale``: idade maior que a cadência configurada, com payload de
  alerta nomeando fonte, última coleta, idade e motivo.
- ``unknown``: sem evidência suficiente para afirmar frescor nem
  atraso. Ausência, arquivo ilegível, JSON malformado, resumo fora da
  forma do pipeline, fonte não aprovada, última execução registrada
  com falha, coleta datada no futuro e cadência ausente ou inválida
  caem aqui, sempre com alerta. Falha de evidência nunca vira
  sucesso nem frescor presumido.

Somente biblioteca padrão. A CLI imprime o estado estruturado em JSON
e sai com código 0 só em ``fresh``; ``stale`` e ``unknown`` saem com
código 1, para um agendador futuro enxergar sem ler o JSON. Nenhum
agendamento, canal de alerta externo ou fornecedor é criado aqui:
ligar isto a um agendador real é decisão própria, documentada em
``docs/03-dados/ingestao-federal.md``.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from app.catalog import get_entry, validate_catalog
from app.ingestion import ibge_localidades as loader
from app.ingestion.pipeline import APPROVED_STATUS, SCHEMA_VERSION, SUPPORTED_SOURCES

FRESH = "fresh"
STALE = "stale"
UNKNOWN = "unknown"

# Origem declarada da cadência em toda saída, para ninguém ler a
# cadência configurada como calendário oficial da fonte.
CADENCE_ORIGIN = "configured_by_caller_not_official_source_calendar"

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_EXPECTED_ARTIFACT_URLS = frozenset({loader.STATES_URL, loader.MUNICIPALITIES_URL})


@dataclass(frozen=True)
class FreshnessAssessment:
    """Estado de frescor estruturado, com alerta quando não é fresco."""

    state: str  # fresh, stale ou unknown
    reason: str
    message: str
    source_slug: str
    checked_at: datetime | None
    last_successful_collection_at: datetime | None = None
    age_seconds: float | None = None
    expected_cadence_seconds: float | None = None
    overdue_by_seconds: float | None = None
    coverage_status: str | None = None
    alert: dict[str, Any] | None = None

    @property
    def fresh(self) -> bool:
        return self.state == FRESH

    def to_dict(self) -> dict[str, Any]:
        """Forma serializável, sem corpo bruto e sem dado publicado."""
        return {
            "schema_version": SCHEMA_VERSION,
            "state": self.state,
            "reason": self.reason,
            "message": self.message,
            "source_slug": self.source_slug,
            "checked_at": _iso(self.checked_at),
            "last_successful_collection_at": _iso(
                self.last_successful_collection_at
            ),
            "age_seconds": self.age_seconds,
            "expected_cadence_seconds": self.expected_cadence_seconds,
            "cadence_origin": CADENCE_ORIGIN,
            "overdue_by_seconds": self.overdue_by_seconds,
            "coverage_status": self.coverage_status,
            # Frescor não publica: a carga da coleta segue draft e a
            # cobertura parcial nomeada segue parcial.
            "publishable": False,
            "alert": self.alert,
        }


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(UTC).isoformat()


def _alert(
    *,
    state: str,
    reason: str,
    message: str,
    source_slug: str,
    checked_at: datetime | None,
    last_successful_collection_at: datetime | None,
    age_seconds: float | None,
    expected_cadence_seconds: float | None,
    action_required: str,
) -> dict[str, Any]:
    """Payload de alerta nomeando fonte, última coleta, idade e motivo."""
    return {
        "severity": "warning" if state == STALE else "error",
        "kind": f"ingestion_freshness_{state}",
        "reason": reason,
        "source_slug": source_slug,
        "checked_at": _iso(checked_at),
        "last_successful_collection_at": _iso(last_successful_collection_at),
        "age_seconds": age_seconds,
        "expected_cadence_seconds": expected_cadence_seconds,
        "cadence_origin": CADENCE_ORIGIN,
        "message": message,
        "action_required": action_required,
        "publishable": False,
    }


def _unknown(
    *,
    reason: str,
    message: str,
    source_slug: str,
    checked_at: datetime | None,
    expected_cadence_seconds: float | None,
    last_successful_collection_at: datetime | None = None,
    age_seconds: float | None = None,
    coverage_status: str | None = None,
    action_required: str = (
        "conferir a evidência da última coleta e rodar o pipeline de "
        "novo em diretório novo; frescor desconhecido não é sucesso"
    ),
) -> FreshnessAssessment:
    return FreshnessAssessment(
        state=UNKNOWN,
        reason=reason,
        message=message,
        source_slug=source_slug,
        checked_at=checked_at,
        last_successful_collection_at=last_successful_collection_at,
        age_seconds=age_seconds,
        expected_cadence_seconds=expected_cadence_seconds,
        coverage_status=coverage_status,
        alert=_alert(
            state=UNKNOWN,
            reason=reason,
            message=message,
            source_slug=source_slug,
            checked_at=checked_at,
            last_successful_collection_at=last_successful_collection_at,
            age_seconds=age_seconds,
            expected_cadence_seconds=expected_cadence_seconds,
            action_required=action_required,
        ),
    )


def _parse_instant(value: Any) -> datetime | None:
    """Instante ISO com fuso, ou None quando a evidência não prova um."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(UTC)


def _valid_artifacts(value: Any) -> dict[str, str] | None:
    """Mapa URL oficial para SHA-256, só com o conjunto íntegro esperado."""
    if not isinstance(value, list) or len(value) != len(_EXPECTED_ARTIFACT_URLS):
        return None
    hashes: dict[str, str] = {}
    for artifact in value:
        if not isinstance(artifact, Mapping):
            return None
        url = artifact.get("url")
        sha256 = artifact.get("sha256")
        byte_size = artifact.get("byte_size")
        if (
            url not in _EXPECTED_ARTIFACT_URLS
            or url in hashes
            or not isinstance(sha256, str)
            or not _SHA256_RE.match(sha256)
            or artifact.get("hash_algorithm") != "sha256"
            or not isinstance(byte_size, int)
            or isinstance(byte_size, bool)
            or byte_size <= 0
        ):
            return None
        hashes[url] = sha256
    if set(hashes) != _EXPECTED_ARTIFACT_URLS:
        return None
    return hashes


def _valid_quality(
    value: Any,
    *,
    source_slug: str,
    collected_at: datetime,
    hashes: dict[str, str],
) -> str | None:
    """Status de cobertura do relatório íntegro da mesma coleta, ou None."""
    if not isinstance(value, Mapping):
        return None
    if (
        value.get("schema_version") != SCHEMA_VERSION
        or value.get("source_slug") != source_slug
        or value.get("source_status") != APPROVED_STATUS
        or value.get("ok") is not True
        or value.get("errors") != []
        or _parse_instant(value.get("collected_at")) != collected_at
        or _valid_artifacts(value.get("artifacts")) != hashes
    ):
        return None
    coverage = value.get("coverage")
    if not isinstance(coverage, Mapping):
        return None
    status = coverage.get("status")
    # O pipeline nunca afirma complete a partir do próprio endpoint;
    # relatório dizendo complete diverge da forma produzida e não
    # conta como evidência íntegra.
    if status not in ("partial", "unknown"):
        return None
    return status


def evaluate_freshness(
    evidence: Mapping[str, Any] | None,
    *,
    source_slug: str = "ibge-localidades",
    expected_cadence: timedelta | None = None,
    now: datetime | None = None,
) -> FreshnessAssessment:
    """Avalia o frescor a partir do resumo da última execução registrada.

    ``evidence`` é o objeto de ``execucao.json`` do pipeline, ou None
    quando não há registro. ``expected_cadence`` é a cadência esperada
    configurada por quem chama, nunca calendário oficial da fonte e
    sem valor padrão assumido. ``now`` é injetável para teste e exige
    fuso horário. Nenhum problema de evidência levanta exceção nem
    vira ``fresh``: tudo que não prova coleta íntegra dentro da
    cadência é ``stale`` ou ``unknown`` com alerta.
    """
    checked_at = now if now is not None else datetime.now(UTC)
    cadence_seconds: float | None = None
    if isinstance(expected_cadence, timedelta):
        cadence_seconds = expected_cadence.total_seconds()

    if checked_at.tzinfo is None:
        return _unknown(
            reason="invalid_check_time",
            message=(
                "instante da conferência sem fuso horário; frescor da "
                f"fonte {source_slug} não pode ser afirmado"
            ),
            source_slug=source_slug,
            checked_at=None,
            expected_cadence_seconds=cadence_seconds,
        )
    checked_at = checked_at.astimezone(UTC)

    if expected_cadence is None:
        return _unknown(
            reason="cadence_not_configured",
            message=(
                "nenhuma cadência esperada foi configurada para a "
                f"fonte {source_slug}; a fonte não declara calendário "
                "oficial e nenhum padrão é assumido, frescor unknown"
            ),
            source_slug=source_slug,
            checked_at=checked_at,
            expected_cadence_seconds=None,
            action_required=(
                "configurar a cadência esperada da operação e conferir "
                "de novo; sem cadência não há frescor afirmável"
            ),
        )
    if (
        not isinstance(expected_cadence, timedelta)
        or not math.isfinite(cadence_seconds)
        or cadence_seconds <= 0
    ):
        return _unknown(
            reason="cadence_invalid",
            message=(
                "cadência esperada inválida para a fonte "
                f"{source_slug}; frescor não pode ser afirmado"
            ),
            source_slug=source_slug,
            checked_at=checked_at,
            expected_cadence_seconds=None,
            action_required="configurar cadência esperada positiva e conferir de novo",
        )

    # Gate do catálogo: fonte fora do catálogo, não aprovada ou sem
    # coletor nunca tem frescor afirmado, mesmo com evidência bonita.
    try:
        validate_catalog()
        entry = get_entry(source_slug)
    except (KeyError, ValueError) as exc:
        return _unknown(
            reason="source_not_in_catalog",
            message=(
                f"fonte {source_slug} fora do catálogo ou catálogo "
                f"inválido ({exc}); frescor não afirmado"
            ),
            source_slug=source_slug,
            checked_at=checked_at,
            expected_cadence_seconds=cadence_seconds,
        )
    if entry.status != APPROVED_STATUS or entry.official_url is None:
        return _unknown(
            reason="source_not_approved",
            message=(
                f"fonte {source_slug} com status {entry.status} não é "
                "aprovada para ingestão; frescor de coleta não aprovada "
                "não é afirmado nem contado"
            ),
            source_slug=source_slug,
            checked_at=checked_at,
            expected_cadence_seconds=cadence_seconds,
        )
    if source_slug not in SUPPORTED_SOURCES:
        return _unknown(
            reason="source_without_collector",
            message=(
                f"fonte {source_slug} aprovada mas sem coletor "
                "implementado; nenhuma coleta íntegra pode ser provada"
            ),
            source_slug=source_slug,
            checked_at=checked_at,
            expected_cadence_seconds=cadence_seconds,
        )

    if evidence is None:
        return _unknown(
            reason="no_evidence",
            message=(
                f"nenhum registro de coleta da fonte {source_slug} foi "
                "fornecido; última coleta bem-sucedida desconhecida"
            ),
            source_slug=source_slug,
            checked_at=checked_at,
            expected_cadence_seconds=cadence_seconds,
        )
    if not isinstance(evidence, Mapping):
        return _unknown(
            reason="evidence_malformed",
            message=(
                f"registro de coleta da fonte {source_slug} fora da "
                "forma do resumo do pipeline; frescor unknown"
            ),
            source_slug=source_slug,
            checked_at=checked_at,
            expected_cadence_seconds=cadence_seconds,
        )

    def malformed(detail: str) -> FreshnessAssessment:
        return _unknown(
            reason="evidence_malformed",
            message=(
                f"registro de coleta da fonte {source_slug} malformado "
                f"({detail}); frescor unknown, nunca sucesso presumido"
            ),
            source_slug=source_slug,
            checked_at=checked_at,
            expected_cadence_seconds=cadence_seconds,
        )

    if evidence.get("schema_version") != SCHEMA_VERSION:
        return malformed("schema_version divergente do pipeline")
    if evidence.get("source_slug") != source_slug:
        return malformed("source_slug divergente da fonte conferida")
    run_id = evidence.get("run_id")
    if not isinstance(run_id, str) or not run_id.strip():
        return malformed("run_id ausente")
    collected_at = _parse_instant(evidence.get("collected_at"))
    if collected_at is None:
        return malformed("collected_at ausente, inválido ou sem fuso")
    if evidence.get("publishable") is not False:
        return malformed(
            "resumo publicável diverge do pipeline, versões nascem draft"
        )
    errors = evidence.get("errors")
    if not isinstance(errors, list) or not all(
        isinstance(error, str) for error in errors
    ):
        return malformed("errors fora da forma de lista de textos")

    status = evidence.get("status")
    if status == "failed":
        # Último registro é falha: não prova coleta bem-sucedida nem
        # atraso dela. Frescor segue unknown nomeando a falha.
        stage = evidence.get("stage")
        return _unknown(
            reason="last_recorded_run_failed",
            message=(
                f"último registro da fonte {source_slug} é execução "
                f"com falha na etapa {stage!r} em {_iso(collected_at)}; "
                "nenhuma coleta bem-sucedida é provada por ele"
            ),
            source_slug=source_slug,
            checked_at=checked_at,
            expected_cadence_seconds=cadence_seconds,
        )
    if status != "succeeded":
        return malformed(f"status {status!r} fora da forma do pipeline")
    if evidence.get("stage") != "load_plan" or evidence.get("loadable") is not True:
        return malformed("sucesso sem etapa final de carga ou sem carga gerável")
    if errors:
        return malformed("sucesso com erro escondido")
    if evidence.get("alert") is not None:
        return malformed("sucesso com alerta anexado diverge do pipeline")
    hashes = _valid_artifacts(evidence.get("artifacts"))
    if hashes is None:
        return malformed("artefatos brutos oficiais ausentes ou sem SHA-256 íntegro")
    coverage_status = _valid_quality(
        evidence.get("quality_report"),
        source_slug=source_slug,
        collected_at=collected_at,
        hashes=hashes,
    )
    if coverage_status is None:
        return malformed(
            "relatório de qualidade ausente, reprovado ou de outra coleta"
        )

    age_seconds = (checked_at - collected_at).total_seconds()
    if age_seconds < 0:
        return _unknown(
            reason="collected_at_in_future",
            message=(
                f"coleta íntegra da fonte {source_slug} datada no "
                f"futuro ({_iso(collected_at)} depois da conferência "
                f"{_iso(checked_at)}); relógio ou evidência não confiável, "
                "frescor unknown"
            ),
            source_slug=source_slug,
            checked_at=checked_at,
            expected_cadence_seconds=cadence_seconds,
            last_successful_collection_at=collected_at,
            age_seconds=age_seconds,
            coverage_status=coverage_status,
        )

    if age_seconds <= cadence_seconds:
        return FreshnessAssessment(
            state=FRESH,
            reason="within_expected_cadence",
            message=(
                f"última coleta íntegra da fonte {source_slug} em "
                f"{_iso(collected_at)}, idade de {age_seconds:.0f}s "
                f"dentro da cadência configurada de "
                f"{cadence_seconds:.0f}s; cobertura {coverage_status} "
                "nomeada segue como está e nada é publicado por frescor"
            ),
            source_slug=source_slug,
            checked_at=checked_at,
            last_successful_collection_at=collected_at,
            age_seconds=age_seconds,
            expected_cadence_seconds=cadence_seconds,
            coverage_status=coverage_status,
            alert=None,
        )

    overdue = age_seconds - cadence_seconds
    message = (
        f"última coleta íntegra da fonte {source_slug} em "
        f"{_iso(collected_at)}, idade de {age_seconds:.0f}s acima da "
        f"cadência configurada de {cadence_seconds:.0f}s "
        f"(atraso de {overdue:.0f}s); cobertura {coverage_status} "
        "nomeada, dado não é marcado como publicado"
    )
    return FreshnessAssessment(
        state=STALE,
        reason="cadence_exceeded",
        message=message,
        source_slug=source_slug,
        checked_at=checked_at,
        last_successful_collection_at=collected_at,
        age_seconds=age_seconds,
        expected_cadence_seconds=cadence_seconds,
        overdue_by_seconds=overdue,
        coverage_status=coverage_status,
        alert=_alert(
            state=STALE,
            reason="cadence_exceeded",
            message=message,
            source_slug=source_slug,
            checked_at=checked_at,
            last_successful_collection_at=collected_at,
            age_seconds=age_seconds,
            expected_cadence_seconds=cadence_seconds,
            action_required=(
                "rodar o pipeline de novo em diretório novo e ler o "
                "relatório de qualidade antes de aplicar qualquer carga"
            ),
        ),
    )


def load_evidence(path: Path | None) -> tuple[Mapping[str, Any] | None, str | None]:
    """Lê o ``execucao.json`` do pipeline, ou o diretório que o contém.

    Devolve ``(evidência, None)`` ou ``(None, motivo)`` quando o
    arquivo não existe, não lê ou não é JSON objeto. Arquivo ilegível
    é evidência ausente nomeada, nunca exceção para o chamador nem
    frescor presumido.
    """
    if path is None:
        return None, None
    target = path / "execucao.json" if path.is_dir() else path
    try:
        raw = target.read_text(encoding="utf-8")
    except OSError as exc:
        return None, f"evidência ilegível em {target}: {type(exc).__name__}: {exc}"
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        return None, f"evidência em {target} não é JSON válido: {exc}"
    if not isinstance(parsed, dict):
        return None, f"evidência em {target} não é o objeto do resumo do pipeline"
    return parsed, None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Vigia de frescor da ingestão federal sobre o execucao.json "
            "do pipeline. A cadência é configurada por quem chama, não "
            "é calendário oficial da fonte e não tem padrão assumido. "
            "Saída JSON estruturada; código 0 só quando fresh, 1 em "
            "stale ou unknown, com payload de alerta no JSON."
        )
    )
    parser.add_argument("--source", default="ibge-localidades",
                        help="slug da fonte no catálogo")
    parser.add_argument(
        "--evidence",
        type=Path,
        help="execucao.json da última execução, ou diretório da coleta",
    )
    parser.add_argument(
        "--cadence-hours",
        type=float,
        help="cadência esperada configurada, em horas, sem padrão",
    )
    parser.add_argument(
        "--now",
        help="instante da conferência em ISO com fuso, para teste e replay",
    )
    args = parser.parse_args(argv)

    now = _parse_instant(args.now) if args.now else None
    if args.now and now is None:
        parser.error("--now exige instante ISO com fuso horário")
    cadence = (
        timedelta(hours=args.cadence_hours)
        if args.cadence_hours is not None
        else None
    )
    evidence, load_error = load_evidence(args.evidence)
    if load_error is not None:
        assessment = _unknown(
            reason="evidence_unreadable",
            message=(
                f"{load_error}; última coleta bem-sucedida da fonte "
                f"{args.source} não é provada, frescor unknown"
            ),
            source_slug=args.source,
            checked_at=(now or datetime.now(UTC)).astimezone(UTC),
            expected_cadence_seconds=(
                cadence.total_seconds()
                if cadence is not None and cadence.total_seconds() > 0
                else None
            ),
        )
    else:
        assessment = evaluate_freshness(
            evidence,
            source_slug=args.source,
            expected_cadence=cadence,
            now=now,
        )
    print(json.dumps(assessment.to_dict(), ensure_ascii=False, indent=2))
    if not assessment.fresh:
        print(f"alerta: {assessment.message}", file=sys.stderr)
    return 0 if assessment.fresh else 1


if __name__ == "__main__":
    raise SystemExit(main())
