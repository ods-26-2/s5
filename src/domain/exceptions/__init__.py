class ODSBaseException(Exception):
    """Exceção base para todo o sistema ODS."""


class DomainError(ODSBaseException):
    """Erros de violação de regras de negócio do domínio."""


class InvalidTimeWindowError(DomainError):
    """Lançado quando start_time é maior ou igual a end_time."""


class InvalidEnvelopeError(DomainError):
    """Lançado quando o envelope comum (Especificação 1.0, seção 3) viola suas regras:
    message_type fora do enum, identificadores vazios ou schema_version fora de MAJOR.MINOR."""


class InvalidZoneTransitionError(DomainError):
    """Lançado quando uma transição de zona de S1 tem sentido inválido, ids vazios ou
    EXIT sem dwell_s."""


class InvalidZoneOccupancyError(DomainError):
    """Lançado quando uma amostra de ocupação de S1 tem zone_id vazio ou contagem negativa."""


class InvalidQualifiedEventError(DomainError):
    """Lançado quando um evento qualificado de S2 tem status ou phase fora do enum,
    ids vazios ou duração negativa."""


class InvalidEventMetricError(DomainError):
    """Lançado quando uma métrica por tipo de evento tem event_type vazio ou contagens
    incoerentes."""


class InvalidPieceDetectionError(DomainError):
    """Lançado quando uma detecção de peça do I8 tem result fora do enum, defect_class
    em resultado que não é NON_CONFORMING, ids vazios ou números fora do contrato."""


class InvalidPieceMetricError(DomainError):
    """Lançado quando uma métrica de peças tem source_id vazio, result fora do enum ou
    contagem negativa."""


class InvalidSessionError(DomainError):
    """Lançado quando um início de sessão (ods.session.started) ou um estado de replay
    (ods.p6.replay.state) tem modo, estado ou valores fora do contrato."""


class InvalidPositionError(DomainError):
    """Lançado quando uma posição de S1 tem ids vazios, coordenadas não finitas ou
    position_m sem space_id."""


class InvalidArtifactError(DomainError):
    """Lançado quando o conteúdo de um artefato (ZONES, CALIBRATION) viola o formato da
    seção 8 da Especificação 1.0."""


class InvalidGranularityError(DomainError):
    """Lançado quando a granularidade não é uma de 1m, 15m, 1h e 1d."""


class InvalidOccupancyMetricError(DomainError):
    """Lançado quando uma métrica de ocupação recebe zone_id vazio ou valores negativos."""


class ApplicationError(ODSBaseException):
    """Erros na camada de casos de uso."""


class MalformedEventEnvelopeError(ApplicationError):
    """Lançado quando a mensagem não contém os campos obrigatórios do envelope, do perfil
    ou do payload, ou quando um campo tem tipo ou formato inválido."""


class UnsupportedSchemaError(ApplicationError):
    """Lançado quando chega uma mensagem de um schema que o S5 não consome."""


class ContractViolationError(ApplicationError):
    """Lançado quando uma mensagem não segue o JSON Schema do seu contrato, ou quando não
    há contrato para o schema que ela declara."""

    def __init__(self, schema: str | None, problems: list[str]) -> None:
        super().__init__(f"{schema}: {'; '.join(problems)}")
        self.schema = schema
        self.problems = problems


class QueryRejectedError(ApplicationError):
    """Lançado quando uma consulta é recusada; code vai no error da reply (regra 6)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class ArtifactUnavailableError(ApplicationError):
    """Lançado quando o conteúdo de um artefato não pode ser obtido pela URI do descritor,
    ou não confere com o hash_sha256 dele."""


class UnsupportedSchemaVersionError(ApplicationError):
    """Lançado quando o MAJOR de schema_version é diferente do que o S5 conhece (regra 8)."""