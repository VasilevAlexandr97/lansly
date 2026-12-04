from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    username: str | None = None
    is_pro: bool = False
    is_admin: bool = False
    trial_started_at: datetime | None = None
