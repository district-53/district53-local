from datetime import UTC, datetime
from zoneinfo import ZoneInfo
from unittest.mock import MagicMock, patch
from services import tournament_service


def test_ensure_utc_adds_utc_to_naive_datetime():
    naive_dt = datetime(2026, 5, 10, 12, 0)
    result = tournament_service.ensure_utc(naive_dt)
    assert result.tzinfo == UTC


def test_ensure_utc_keeps_existing_timezone():
    kyiv_dt = datetime(2026, 5, 10, 12, 0, tzinfo=ZoneInfo("Europe/Kyiv"))
    result = tournament_service.ensure_utc(kyiv_dt)
    assert result == kyiv_dt
    assert result.tzinfo == ZoneInfo("Europe/Kyiv")



@patch("services.tournament_service.db")
@patch("services.tournament_service.notification_service.create")
@patch("services.tournament_service.tournament_repo.list_tournaments")
@patch("services.tournament_service.now")
def test_mark_expired_tournaments_no_changes(mock_now, mock_list_tournaments, mock_notify, mock_db):
    mock_now.return_value = datetime(2026, 5, 10, 12, 0, tzinfo=UTC)

    future_t = MagicMock(status="open", starts_at=datetime(2027, 5, 10, 12, 0, tzinfo=UTC))
    finished_t = MagicMock(status="finished", starts_at=datetime(2024, 5, 10, 12, 0, tzinfo=UTC))

    mock_list_tournaments.return_value = [future_t, finished_t]

    tournament_service.mark_expired_tournaments()

    assert future_t.status == "open"
    assert finished_t.status == "finished"
    assert mock_notify.call_count == 0
    assert mock_db.session.commit.call_count == 0



@patch("services.tournament_service.db")
@patch("services.tournament_service.notification_service.create")
@patch("services.tournament_service.tournament_repo.list_participant_ids")
@patch("services.tournament_service.tournament_repo.list_tournaments")
@patch("services.tournament_service.now")
def test_mark_expired_tournaments_cancels_expired(mock_now, mock_list_tournaments, mock_list_participants, mock_notify, mock_db):
    fixed_now = datetime(2026, 5, 10, 12, 0, tzinfo=UTC)
    mock_now.return_value = fixed_now

    expired_tournament = MagicMock(id=7, name="Tournament 1", status="open", starts_at=datetime(2024, 5, 10, 12, 0, tzinfo=UTC), created_by=1)
    mock_list_tournaments.return_value = [expired_tournament]
    mock_list_participants.return_value = [10, 20]

    tournament_service.mark_expired_tournaments()

    assert expired_tournament.status == "cancelled"
    assert mock_notify.call_count == 3
    assert mock_db.session.commit.call_count == 1






