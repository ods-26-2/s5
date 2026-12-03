from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta

from src.domain.entities.piece_detection import PieceDetection
from src.domain.entities.piece_metric import PieceMetric
from src.domain.value_objects.time_window import TimeWindow

BUCKET = timedelta(minutes=1)


@dataclass(frozen=True, order=True)
class PieceKey:
    """Minuto UTC em que a detecção foi capturada, câmera, resultado e defeito."""

    bucket_start: datetime
    source_id: str
    result: str
    defect_class: str


class PieceCounter:
    """Conta as detecções de ods.i8.piece_analysis por minuto, câmera, resultado e defeito.

    O I8 publica uma mensagem por detecção em cada quadro, dezenas por segundo por câmera.
    Guardar cada uma até a janela de 1d fechar ocuparia a memória com milhões de itens;
    por minuto, um dia cabe em alguns milhares de contadores. Toda granularidade do S5 é
    múltiplo de 1m e alinhada ao minuto, então somar os minutos dá a contagem exata de
    qualquer janela.
    """

    def __init__(self) -> None:
        self._counts: Counter[PieceKey] = Counter()

    def observe(self, detection: PieceDetection) -> None:
        bucket_start = detection.observed_at.replace(second=0, microsecond=0)
        key = PieceKey(bucket_start, detection.source_id, detection.result, detection.defect_class or "")
        self._counts[key] += 1

    def aggregate(self, window: TimeWindow) -> list[PieceMetric]:
        """Uma métrica por (câmera, resultado, defeito) com detecções em [início, fim)."""
        totals: Counter[tuple[str, str, str]] = Counter()
        for key, count in self._counts.items():
            if window.start_time <= key.bucket_start < window.end_time:
                totals[(key.source_id, key.result, key.defect_class)] += count
        return [
            PieceMetric(
                source_id=source_id,
                result=result,
                window=window,
                count=count,
                defect_class=defect_class or None,
            )
            for (source_id, result, defect_class), count in sorted(totals.items())
        ]

    def prune(self, before: datetime) -> None:
        """Descarta os minutos que começam antes de `before`."""
        for key in [k for k in self._counts if k.bucket_start < before]:
            del self._counts[key]

    def clear(self) -> None:
        self._counts.clear()

    def __len__(self) -> int:
        return len(self._counts)
