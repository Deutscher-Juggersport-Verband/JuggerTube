- Webapp zur Verwaltung und Darstellung von Juggervideos
- User-Accounts für Admins, die im eingeloggten Zustand Entitäten in der Datenbank über ein Webinterface bearbeiten bzw. neue Entitäten hinzufügen können
- Entitäten:
    - Turniere
        name
        city
        start_date
        end_date
        jtr_link
        is_deleted
        created_at
        updated_at
        videos
    - Teams
        name
        city
        is deleted
        created at
        updated at
    - Videos
        name
        category: VideoCategoriesEnum
        video_link
        upload_date
        comment
        date_of_recording
        game_system: GameSystemTypesEnum
        weapon_type: WeaponTypesEnum
        topic
        guests
        status: VideoStatusEnum
        uploader_id: User
        channel_id: Channel
        tournament: Tournament
        team_one_id: Team
        team_two_id: Team
        is_deleted
        created_at
        updated_at
    - User
        username
        password_hash
        password_reset_hash
        email
        name
        picture
        is_deleted
        role: UserRoleEnum
        created_at
        updated_at
    - Channels
        name
        channel link
        is deleted
        created at
        updated at
        videos


ToDo: festlegen welche Daten required und welche optional sind
Notizen: if ((video.category == VideoCategoriesEnum.REPORTS
                     and not video.topic)
                        or (video.category == VideoCategoriesEnum.SPARBUILDING
                            and not video.weapon_type)
                        or (video.category == VideoCategoriesEnum.MATCH
                            and not video.game_system
                            and not video.tournament_id
                            and not video.team_one_id
                            and not video.team_two_id
                            )
                    ):
                logging.warning(f"Missing required data for category {video.category}")
                return Response(response='missing required data', status=400)

Enums:
class GameSystemTypesEnum(Enum):
    """Enum class for the game system types"""

    NRW = 'nrw'
    STONES = 'stones'
    SETS = 'sets'

class UserRoleEnum(Enum):

    USER = 'user'
    MODERATOR = 'moderator'
    ADMIN = 'admin'

class VideoCategoriesEnum(Enum):
    """Enum class for the videos categories"""

    AWARDS = 'awards'
    HIGHLIGHTS = 'highlights'
    MATCH = 'match'
    OTHER = 'other'
    PODCAST = 'podcast'
    REPORTS = 'reports'
    SONG = 'song'
    SPARBUILDING = 'sparbuilding'
    TRAINING = 'training'

class VideoStatusEnum(Enum):

    PENDING = 'pending'
    APPROVED = 'approved'
    DECLINED = 'declined'

class WeaponTypesEnum(Enum):
    """Enum class for the weapon types"""

    LONGSWORD = 'longsword'
    QTIP = 'qtip'
    CHAIN = 'chain'
    SHIELD = 'shield'
    STAFF = 'staff'
    QWIK = 'qwik'


- öffentliche APIs über die mehrere Entitäten auf einmal zur Datenbank hinzugefügt werden können.
- mehrere Seiten
    - Startseite mit Such-, Sortier- und Filterfunktion
    - Videodetailseite
    - Formular zum Bearbeiten und hinzufügen von Entitäten
    - User Register und Login Seite
    - User-Konto Bearbeitungsseite
    - adminseite zur Bearbeitung von Nutzerrechten


Wichtig zu planen: wie ist Useraccounts-Logik?
- neuer Account erstellen
- Passwort erstellen
- Bestätigungsmail
- Passwort zurücksetzen
- Failed Login Attempts