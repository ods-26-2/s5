from dataclasses import dataclass
from datetime import datetime

from src.domain.exceptions import InvalidPieceDetectionError

CONFORMING = "CONFORMING"
NON_CONFORMING = "NON_CONFORMING"
ANOMALY = "ANOMALY"
UNCERTAIN = "UNCERTAIN"
PIECE_RESULTS = (CONFORMING, NON_CONFORMING, ANOMALY, UNCERTAIN)


@dataclass(frozen=True)
class PieceDetection:
    """Uma publicação de ods.i8.piece_analysis: a análise de uma detecção do I1 em um
    quadro, identificada por (source_id, session_id, frame_index, detection_id).

    Não há piece_id: a mesma peça passa por vários quadros e gera várias mensagens, então
    o S5 conta detecções, não peças distintas. defect_class só existe em NON_CONFORMING;
    observed_at é o captured_at do envelope."""

    source_id: str
    session_id: str
    observed_at: datetime
    frame_index: int
    detection_id: str
    result: str
    defect_class: str | None = None

    def __post_init__(self) -> None:
        for name in ("source_id", "session_id", "detection_id"):
            if not getattr(self, name).strip():
                raise InvalidPieceDetectionError(f"{name} não pode ser vazio.")
        if self.result not in PIECE_RESULTS:
            raise InvalidPieceDetectionError(f"result inválido: {self.result!r}.")
        if self.defect_class is not None:
            if self.result != NON_CONFORMING:
                raise InvalidPieceDetectionError(
                    f"defect_class só vale em NON_CONFORMING, não em {self.result}."
                )
            if not self.defect_class.strip():
                raise InvalidPieceDetectionError("defect_class não pode ser vazio.")
        if self.frame_index < 0:
            raise InvalidPieceDetectionError("frame_index não pode ser negativo.")
