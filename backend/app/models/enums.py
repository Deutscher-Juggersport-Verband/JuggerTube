import enum


class GameSystemTypesEnum(enum.Enum):
    NRW = "nrw"
    STONES = "stones"
    SETS = "sets"


class UserRoleEnum(enum.Enum):
    USER = "user"
    MODERATOR = "moderator"
    ADMIN = "admin"


class VideoCategoriesEnum(enum.Enum):
    ANALYSIS = "analysis"
    AWARDS = "awards"
    HIGHLIGHTS = "highlights"
    MATCH = "match"
    OTHER = "other"
    PODCAST = "podcast"
    REPORTS = "reports"
    SONG = "song"
    SPARBUILDING = "sparbuilding"
    TRAINING = "training"


class VideoStatusEnum(enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    DECLINED = "declined"


class WeaponTypesEnum(enum.Enum):
    LONGSWORD = "longsword"
    QTIP = "qtip"
    CHAIN = "chain"
    SHIELD = "shield"
    STAFF = "staff"
    QWIK = "qwik"
