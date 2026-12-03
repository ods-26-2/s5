from datetime import datetime, timedelta

from src.domain.entities.piece_detection import PieceDetection
from src.domain.entities.piece_metric import PieceMetric
from src.domain.services.piece_counter import PieceCounter
from src.domain.value_objects.time_window import TimeWindow

T0 = datetime(2026, 12, 2, 14, 0)


def _detection(seconds: float, result="CONFORMING", defect_class=None, source_id="cam-linha1", detection_id="d-1"):
    return PieceDetection(
        source_id=source_id, session_id="s-1", observed_at=T0 + timedelta(seconds=seconds),
        frame_index=int(seconds * 30), detection_id=detection_id, result=result, defect_class=defect_class,
    )


def _window(start_min: int, end_min: int) -> TimeWindow:
    return TimeWindow(start_time=T0 + timedelta(minutes=start_min), end_time=T0 + timedelta(minutes=end_min))


def test_conta_cada_mensagem_por_camera_resultado_e_defeito():
    counter = PieceCounter()
    for seconds in (1, 2, 3):
        counter.observe(_detection(seconds))
    counter.observe(_detection(4, "NON_CONFORMING", "AMASSADO"))
    counter.observe(_detection(5, "NON_CONFORMING", "FURADO"))
    counter.observe(_detection(6, "NON_CONFORMING", "FURADO"))
    counter.observe(_detection(7, source_id="cam-linha2"))

    window = _window(0, 1)
    assert counter.aggregate(window) == [
        PieceMetric("cam-linha1", "CONFORMING", window, 3),
        PieceMetric("cam-linha1", "NON_CONFORMING", window, 1, "AMASSADO"),
        PieceMetric("cam-linha1", "NON_CONFORMING", window, 2, "FURADO"),
        PieceMetric("cam-linha2", "CONFORMING", window, 1),
    ]


def test_janela_maior_soma_os_minutos_e_fim_e_exclusivo():
    counter = PieceCounter()
    counter.observe(_detection(30))
    counter.observe(_detection(14 * 60 + 59.999))
    counter.observe(_detection(15 * 60))

    assert [m.count for m in counter.aggregate(_window(0, 15))] == [2]
    assert [m.count for m in counter.aggregate(_window(15, 30))] == [1]
    assert counter.aggregate(_window(30, 45)) == []


def test_memoria_cresce_por_minuto_e_nao_por_mensagem():
    counter = PieceCounter()
    for frame in range(30 * 60):
        counter.observe(_detection(frame / 30))

    assert len(counter) == 1
    assert [m.count for m in counter.aggregate(_window(0, 1))] == [1800]


def test_prune_descarta_minutos_antigos():
    counter = PieceCounter()
    counter.observe(_detection(10))
    counter.observe(_detection(70))

    counter.prune(before=T0 + timedelta(minutes=1))

    assert counter.aggregate(_window(0, 1)) == []
    assert [m.count for m in counter.aggregate(_window(1, 2))] == [1]
