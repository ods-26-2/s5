from datetime import datetime, timedelta

import pytest

from src.domain.entities.piece_detection import PieceDetection
from src.domain.entities.piece_metric import PieceMetric
from src.domain.exceptions import InvalidPieceDetectionError, InvalidPieceMetricError
from src.domain.value_objects.time_window import TimeWindow

NOW = datetime(2026, 12, 2, 14, 18, 31, 796000)


def _detection(**changes) -> PieceDetection:
    fields = dict(
        source_id="cam-linha1", session_id="s-1", observed_at=NOW, frame_index=10,
        detection_id="d-1", result="NON_CONFORMING", defect_class="FURADO",
    )
    fields.update(changes)
    return PieceDetection(**fields)


def test_deteccao_nao_conforme_guarda_a_classe_de_defeito():
    assert _detection().defect_class == "FURADO"


@pytest.mark.parametrize("result", ["CONFORMING", "ANOMALY", "UNCERTAIN"])
def test_deteccao_sem_defeito_nos_demais_resultados(result):
    assert _detection(result=result, defect_class=None).defect_class is None


@pytest.mark.parametrize("result", ["CONFORMING", "ANOMALY", "UNCERTAIN"])
def test_defect_class_fora_de_non_conforming_e_recusada(result):
    with pytest.raises(InvalidPieceDetectionError):
        _detection(result=result, defect_class="AMASSADO")


@pytest.mark.parametrize(
    "changes",
    [
        {"result": "OK"},
        {"source_id": " "},
        {"detection_id": ""},
        {"frame_index": -1},
        {"defect_class": " "},
    ],
)
def test_deteccao_fora_do_contrato_e_recusada(changes):
    with pytest.raises(InvalidPieceDetectionError):
        _detection(**changes)


def test_metrica_de_pecas_recusa_contagem_negativa_e_resultado_desconhecido():
    window = TimeWindow(start_time=NOW, end_time=NOW + timedelta(minutes=1))
    with pytest.raises(InvalidPieceMetricError):
        PieceMetric(source_id="cam-linha1", result="CONFORMING", window=window, count=-1)
    with pytest.raises(InvalidPieceMetricError):
        PieceMetric(source_id="cam-linha1", result="BOM", window=window, count=1)
