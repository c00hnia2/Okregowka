from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Team


class TeamResolver:
    """Wyszukuje drużyny po nazwie bez względu na wielkość liter i tworzy brakujące.

    Dzięki temu „LKS WIsła Wielka” w arkuszu i „LKS Wisła Wielka” w terminarzu
    trafiają do tej samej drużyny.
    """

    def __init__(self, db: Session) -> None:
        self._db = db
        self._by_key = {team.name.casefold(): team for team in db.scalars(select(Team))}
        self.created: list[str] = []

    def get_or_create(self, name: str) -> Team:
        name = name.strip()
        key = name.casefold()
        team = self._by_key.get(key)
        if team is None:
            team = Team(name=name)
            self._db.add(team)
            self._db.flush()
            self._by_key[key] = team
            self.created.append(name)
        return team
