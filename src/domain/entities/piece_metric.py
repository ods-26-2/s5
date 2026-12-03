from dataclasses import dataclass

from src.domain.entities.piece_detection import PIECE_RESULTS
from src.domain.exceptions import InvalidPieceMetricError
from src.domain.value_objects.time_window import TimeWindow


@dataclass(frozen=True)
class PieceMetric:
    """Detecções de peças analisadas pelo I8 em uma janela, por câmera (source_id, que
    identifica a estação), resultado e classe de defeito. defect_class só existe em
    NON_CONFORMING."""

    source_id: str
    result: str
    window: TimeWindow
    count: int
    defect_class: str | None = None

    def __post_init__(self) -> None:
        if not self.source_id.strip():
            raise InvalidPieceMetricError("source_id não pode ser vazio.")
        if self.result not in PIECE_RESULTS:
            raise InvalidPieceMetricError(f"result inválido: {self.result!r}.")
        if self.count < 0:
            raise InvalidPieceMetricError("count não pode ser negativo.")
