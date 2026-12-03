"""ods.i8.piece_analysis: da ingestão ao buffer e ao fechamento de janelas."""

from datetime import datetime

import pytest

from src.application.messaging.outgoing_envelope_factory import OutgoingEnvelopeFactory
from src.application.state.metrics_buffer import MetricsBuffer
from src.application.use_cases.close_metric_windows_use_case import CloseMetricWindowsUseCase
from src.application.use_cases.ingest_envelope_use_case import IngestEnvelopeUseCase
from src.domain.entities.piece_detection import PieceDetection
from src.domain.exceptions import MalformedEventEnvelopeError
from src.domain.services.aggregation_strategy import ZoneOccupancyAggregationStrategy
from src.domain.services.event_metrics_aggregation import EventMetricsAggregation
from src.domain.services.message_deduplicator import MessageDeduplicator
from src.domain.value_objects.time_window import TimeWindow
from tests.fixtures.spec_examples import (
    REPLAY_SESSION_ID,
    in_session,
    piece_analysis,
    replay_session_started,
)

from .fakes import FakeTimeSeriesRepository
from .test_close_metric_windows_use_case import RecordingPublisher

MINUTE = TimeWindow(start_time=datetime(2026, 9, 23, 14, 29), end_time=datetime(2026, 9, 23, 14, 30))


def _ingest() -> IngestEnvelopeUseCase:
    return IngestEnvelopeUseCase(MessageDeduplicator())


def test_deve_converter_piece_analysis_em_deteccao():
    ingested = _ingest().execute(piece_analysis())

    assert ingested.message == PieceDetection(
        source_id="cam-linha1",
        session_id=ingested.envelope.session_id,
        observed_at=datetime(2026, 9, 23, 14, 29, 59, 796000),
        frame_index=5120,
        detection_id="d-3",
        result="NON_CONFORMING",
        defect_class="AMASSADO",
    )
    assert ingested.envelope.artifact_version == "defects-a1-1.0.0"


def test_deteccao_conforme_vem_sem_defect_class():
    ingested = _ingest().execute(piece_analysis(result="CONFORMING", defect_class=None))

    assert ingested.message.result == "CONFORMING"
    assert ingested.message.defect_class is None


@pytest.mark.parametrize("field", ["captured_at", "source_id", "session_id", "sequence", "artifact_version"])
def test_piece_analysis_exige_o_perfil_ev_sinal(field):
    message = piece_analysis()
    del message[field]
    with pytest.raises(MalformedEventEnvelopeError):
        _ingest().execute(message)


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(result="OK"),
        lambda p: p.update(result="CONFORMING"),  # ainda com defect_class
        lambda p: p.update(frame_index="12"),
        lambda p: p.pop("detection_id"),
    ],
)
def test_piece_analysis_fora_do_contrato_e_recusada(change):
    message = piece_analysis()
    change(message["payload"])
    with pytest.raises(MalformedEventEnvelopeError):
        _ingest().execute(message)


def test_buffer_conta_deteccoes_e_nova_sessao_zera_a_contagem():
    buffer, ingest = MetricsBuffer(), _ingest()
    buffer.add(ingest.execute(piece_analysis("4a5b6c7d-0000-4000-8000-000000000001")))
    buffer.add(ingest.execute(piece_analysis("4a5b6c7d-0000-4000-8000-000000000002")))

    assert [m.count for m in buffer.pieces.aggregate(MINUTE)] == [2]

    buffer.add(ingest.execute(replay_session_started()))
    assert buffer.pieces.aggregate(MINUTE) == []

    late = in_session(piece_analysis(), REPLAY_SESSION_ID, "4a5b6c7d-0000-4000-8000-000000000003")
    assert buffer.add(ingest.execute(late))
    assert buffer.session.session_id == REPLAY_SESSION_ID


def test_fechamento_grava_as_contagens_de_pecas_sem_publicar_nada_novo():
    buffer, ingest = MetricsBuffer(), _ingest()
    detections = [
        piece_analysis("4a5b6c7d-0000-4000-8000-000000000011"),
        piece_analysis("4a5b6c7d-0000-4000-8000-000000000012", defect_class="FURADO"),
        piece_analysis("4a5b6c7d-0000-4000-8000-000000000013", result="CONFORMING", defect_class=None),
        piece_analysis("4a5b6c7d-0000-4000-8000-000000000014", result="CONFORMING", defect_class=None),
    ]
    for message in detections:
        buffer.add(ingest.execute(message))
    repository, publisher = FakeTimeSeriesRepository(), RecordingPublisher()
    use_case = CloseMetricWindowsUseCase(
        buffer, ZoneOccupancyAggregationStrategy(), EventMetricsAggregation(),
        repository, publisher, OutgoingEnvelopeFactory(), granularities=("1m", "15m"),
    )

    use_case.execute(datetime(2026, 9, 23, 14, 29, 30))
    use_case.execute(datetime(2026, 9, 23, 14, 30, 3))

    saved = [(m.result, m.defect_class, m.count, g) for m, g in repository.saved_piece_metrics]
    assert saved == [
        ("CONFORMING", None, 2, "1m"),
        ("NON_CONFORMING", "AMASSADO", 1, "1m"),
        ("NON_CONFORMING", "FURADO", 1, "1m"),
        ("CONFORMING", None, 2, "15m"),
        ("NON_CONFORMING", "AMASSADO", 1, "15m"),
        ("NON_CONFORMING", "FURADO", 1, "15m"),
    ]
    assert repository.saved_piece_metrics[3][0].window == TimeWindow(
        start_time=datetime(2026, 9, 23, 14, 15), end_time=datetime(2026, 9, 23, 14, 30)
    )
    assert publisher.published == []
