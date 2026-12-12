from datetime import UTC, datetime
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

import pytest
from errors import NotFound, ValidationError
from services import tournament_service


def test_ensure_utc_adds_utc_to_naive_datetime():
    naive_dt = datetime(2026, 5, 10, 12, 0)  # noqa: DTZ001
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



@patch("services.tournament_service.user_repo.get_user")
@patch("services.tournament_service.house_repo.get_house")
@patch("services.tournament_service.tournament_repo.list_participant_ids")
@patch("services.tournament_service.tournament_repo.list_tournaments")
@patch("services.tournament_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock(league="bronze")))
@patch("services.tournament_service.mark_expired_tournaments")
def test_get_tournaments_knight_can_join(mock_mark_expired, mock_list_tournaments, mock_list_participants, mock_get_house, mock_get_user):
    tournament = MagicMock(id=1, status="open", host_house_id=5, winner_id=None, league="bronze", item_id=None)
    mock_list_tournaments.return_value = [tournament]
    mock_list_participants.return_value = [10, 20]
    mock_get_house.return_value = {"id": 5, "name": "Stark"}
    mock_get_user.return_value = None

    knight = MagicMock(id=40, role="knight", house_id=3, is_exiled=False)

    result = tournament_service.get_tournaments(knight)

    assert mock_mark_expired.call_count == 1
    assert len(result) == 1
    assert result[0]["free_places"] == 2
    assert result[0]["max_places"] == tournament_service.MAX_PARTICIPANTS
    assert result[0]["is_joined"] is False
    assert result[0]["can_join"] is True
    assert result[0]["host_house"] == {"id": 5, "name": "Stark"}



@patch("services.tournament_service.user_repo.get_user", new=MagicMock(return_value=None))
@patch("services.tournament_service.house_repo.get_house", new=MagicMock(return_value=None))
@patch("services.tournament_service.tournament_repo.list_participant_ids")
@patch("services.tournament_service.tournament_repo.list_tournaments")
@patch("services.tournament_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock(league="bronze")))
@patch("services.tournament_service.mark_expired_tournaments")
def test_get_tournaments_already_joined(mock_mark_expired_tournaments, mock_list_tournaments, mock_list_participants):
    tournament = MagicMock(id=1, status="open", host_house_id=5, winner_id=None, league="bronze", item_id=None)
    mock_list_tournaments.return_value = [tournament]
    mock_list_participants.return_value = [99]

    knight = MagicMock(id=99, role="knight", house_id=3, is_exiled=False)

    result = tournament_service.get_tournaments(knight)

    assert result[0]["is_joined"] is True
    assert result[0]["can_join"] is False




@pytest.mark.parametrize("user", [None, MagicMock(id=1, role="noble", house_id=3, is_exiled=False), MagicMock(id=1, role="knight", house_id=None, is_exiled=False), MagicMock(id=1, role="knight", house_id=3, is_exiled=True)])
@patch("services.tournament_service.user_repo.get_user")
@patch("services.tournament_service.house_repo.get_house")
@patch("services.tournament_service.tournament_repo.list_participant_ids")
@patch("services.tournament_service.tournament_repo.list_tournaments")
@patch("services.tournament_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock(league="bronze")))
@patch("services.tournament_service.mark_expired_tournaments")
def test_get_tournaments_cannot_join_exiled_users(mock_mark_expired, mock_list_tournaments, mock_list_participants, mock_get_house, mock_get_user, user):
    tournament = MagicMock(id=1, status="open", host_house_id=5, winner_id=None, league="bronze", item_id=None)
    mock_list_tournaments.return_value = [tournament]
    mock_list_participants.return_value = []

    result = tournament_service.get_tournaments(user)

    assert result[0]["is_joined"] is False
    assert result[0]["can_join"] is False


@patch("services.tournament_service.tournament_repo.get_tournament", new=MagicMock(return_value=None))
@patch("services.tournament_service.mark_expired_tournaments")
def test_get_tournament_page_not_found(mock_mark_expired):
    with pytest.raises(NotFound, match="Tournament not found"):
        tournament_service.get_tournament_page(tournament_id=1)

    assert mock_mark_expired.call_count == 1






@pytest.mark.parametrize("user, knight_record", [(None, None), (MagicMock(id=1, role="noble", is_exiled=False), MagicMock()), (MagicMock(id=1, role="knight", is_exiled=True), MagicMock()), (MagicMock(id=1, role="knight", is_exiled=False), None)])
@patch("services.tournament_service.tournament_repo.list_participant_ids", new=MagicMock(return_value=[]))
@patch("services.tournament_service.knight_repo.get_knight")
@patch("services.tournament_service.tournament_repo.get_tournament")
@patch("services.tournament_service.user_repo.get_user")
def test_join_tournament_invalid_knight(mock_get_user, mock_get_tournament, mock_get_knight, user, knight_record):
    mock_get_user.return_value = user
    mock_get_knight.return_value = knight_record
    mock_get_tournament.return_value = MagicMock(id=10, status="open")

    with pytest.raises(ValidationError, match="Only an active knight can join a tournament"):
        tournament_service.join_tournament(user_id=1, tournament_id=10)


@patch("services.tournament_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock(league="bronze")))
@patch("services.tournament_service.tournament_repo.get_tournament", new=MagicMock(return_value=None))
@patch("services.tournament_service.user_repo.get_user")
def test_join_tournament_not_found(mock_get_user):
    mock_get_user.return_value = MagicMock(id=1, role="knight", is_exiled=False)

    with pytest.raises(ValidationError, match="Tournament not found"):
        tournament_service.join_tournament(user_id=1, tournament_id=10)


@patch("services.tournament_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock(league="bronze")))
@patch("services.tournament_service.tournament_repo.list_participant_ids", new=MagicMock(return_value=[]))
@patch("services.tournament_service.tournament_repo.get_tournament")
@patch("services.tournament_service.user_repo.get_user")
def test_join_tournament_not_open(mock_get_user, mock_get_tournament):
    mock_get_user.return_value = MagicMock(id=1, role="knight", is_exiled=False)
    mock_get_tournament.return_value = MagicMock(id=10, status="running")

    with pytest.raises(ValidationError, match="This tournament is no longer open for registration"):
        tournament_service.join_tournament(user_id=1, tournament_id=10)


@patch("services.tournament_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock(league="bronze")))
@patch("services.tournament_service.tournament_repo.list_participant_ids")
@patch("services.tournament_service.tournament_repo.get_tournament")
@patch("services.tournament_service.user_repo.get_user")
def test_join_tournament_already_joined(mock_get_user, mock_get_tournament, mock_list_participants):
    mock_get_user.return_value = MagicMock(id=1, role="knight", is_exiled=False)
    mock_get_tournament.return_value = MagicMock(id=10, status="open")
    mock_list_participants.return_value = [1, 2]

    with pytest.raises(ValidationError, match="You have already joined this tournament"):
        tournament_service.join_tournament(user_id=1, tournament_id=10)


@patch("services.tournament_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock(league="bronze")))
@patch("services.tournament_service.tournament_repo.list_participant_ids")
@patch("services.tournament_service.tournament_repo.get_tournament")
@patch("services.tournament_service.user_repo.get_user")
def test_join_tournament_full(mock_get_user, mock_get_tournament, mock_list_participants):
    mock_get_user.return_value = MagicMock(id=5, role="knight", is_exiled=False)
    mock_get_tournament.return_value = MagicMock(id=10, status="open")
    mock_list_participants.return_value = [1, 2, 3, 4]

    with pytest.raises(ValidationError, match="No free places left in this tournament"):
        tournament_service.join_tournament(user_id=5, tournament_id=10)


@patch("services.tournament_service.db")
@patch("services.tournament_service.run_tournament")
@patch("services.tournament_service.notification_service.create")
@patch("services.tournament_service.tournament_repo.add_tournament_entry")
@patch("services.tournament_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock(league="bronze")))
@patch("services.tournament_service.tournament_repo.list_participant_ids")
@patch("services.tournament_service.tournament_repo.get_tournament")
@patch("services.tournament_service.user_repo.get_user")
def test_join_tournament_success_without_starting(mock_get_user, mock_get_tournament, mock_list_participants, mock_add_entry, mock_notify, mock_run, mock_db):
    mock_get_user.return_value = MagicMock(id=3, username="Lancelot", role="knight", is_exiled=False, house_id=5)
    mock_get_tournament.return_value = MagicMock(id=10, name="Spring Joust", status="open", created_by=99, league="bronze")
    mock_list_participants.return_value = [1, 2]

    tournament_service.join_tournament(user_id=3, tournament_id=10)

    assert mock_add_entry.call_count == 1
    assert mock_notify.call_count == 1
    assert mock_run.call_count == 0
    assert mock_db.session.commit.call_count == 1


@patch("services.tournament_service.db")
@patch("services.tournament_service.run_tournament")
@patch("services.tournament_service.notification_service.create", new=MagicMock())
@patch("services.tournament_service.tournament_repo.add_tournament_entry", new=MagicMock())
@patch("services.tournament_service.knight_repo.get_knight", new=MagicMock(return_value=MagicMock(league="bronze")))
@patch("services.tournament_service.tournament_repo.list_participant_ids")
@patch("services.tournament_service.tournament_repo.get_tournament")
@patch("services.tournament_service.user_repo.get_user")
def test_join_tournament_starts_when_full(mock_get_user, mock_get_tournament, mock_list_participants, mock_run, mock_db):
    tournament = MagicMock(id=10, name="Spring Joust", status="open", created_by=99, league="bronze")
    mock_get_user.return_value = MagicMock(id=4, username="Gawain", role="knight", is_exiled=False, house_id=5)
    mock_get_tournament.return_value = tournament
    mock_list_participants.return_value = [1, 2, 3]

    tournament_service.join_tournament(user_id=4, tournament_id=10)

    assert mock_run.call_count == 1
    mock_run.assert_called_once_with(tournament, [1, 2, 3, 4])
    assert mock_db.session.commit.call_count == 1








@pytest.mark.parametrize("creator", [None, MagicMock(id=1, role="knight")])
@patch("services.tournament_service.user_repo.get_user")
def test_create_tournament_invalid_creator(mock_get_user, creator):
    mock_get_user.return_value = creator

    with pytest.raises(ValidationError, match="Only a noble can create a tournament"):
        tournament_service.create_tournament(creator_id=1, name="Cup", discipline="archery", league="bronze",starts_at="2027-01-01T12:00")


@pytest.mark.parametrize("bad_name", ["", "   ", None])
@patch("services.tournament_service.user_repo.get_user")
def test_create_tournament_empty_name(mock_get_user, bad_name):
    mock_get_user.return_value = MagicMock(id=1, role="noble")

    with pytest.raises(ValidationError, match="Tournament name cannot be empty"):
        tournament_service.create_tournament(creator_id=1, name=bad_name, discipline="archery", league="bronze",starts_at="2027-01-01T12:00")


@patch("services.tournament_service.user_repo.get_user")
def test_create_tournament_invalid_discipline(mock_get_user):
    mock_get_user.return_value = MagicMock(id=1, role="noble")

    with pytest.raises(ValidationError, match="Invalid discipline"):
        tournament_service.create_tournament(creator_id=1, name="Royal Cup", discipline="hello", league="bronze", starts_at="2027-01-01T12:00")


@patch("services.tournament_service.db")
@patch("services.tournament_service.notification_service.create")
@patch("services.tournament_service.user_repo.list_all_user_ids")
@patch("services.tournament_service.house_repo.get_house")
@patch("services.tournament_service.tournament_repo.create_tournament")
@patch("services.tournament_service.validate_date")
@patch("services.tournament_service.user_repo.get_user")
def test_create_tournament_success(mock_get_user, mock_validate_date, mock_create_t, mock_get_house, mock_list_users, mock_notify, mock_db):
    valid_discipline = "archery"
    parsed_date = datetime(2027, 1, 1, 10, 0, tzinfo=UTC)

    mock_get_user.return_value = MagicMock(id=1, username="Lord Eddard", role="noble", house_id=5)
    mock_validate_date.return_value = parsed_date
    created_tournament = MagicMock(id=42, name="Winter Cup")
    mock_create_t.return_value = created_tournament
    mock_get_house.return_value = MagicMock(name="Stark")
    mock_list_users.return_value = [1, 2, 3]

    result = tournament_service.create_tournament(creator_id=1, name="Tournament 1", discipline=valid_discipline, league="bronze", starts_at="2027-01-01T12:00", gold_reward=5)
    assert result == created_tournament
    mock_create_t.assert_called_once_with(
        name="Tournament 1",
        discipline=valid_discipline,
        league="bronze",
        host_house_id=5,
        created_by=1,
        starts_at=parsed_date,
        gold_reward=5,
        item_id=None,
    )
    assert mock_notify.call_count == 2
    assert mock_db.session.commit.call_count == 1



@pytest.mark.parametrize("bad_date", ["not-a-date", "2026-99-99", "", None])
def test_validate_date_invalid_format(bad_date):
    with pytest.raises(ValidationError, match="Incorrect date format"):
        tournament_service.validate_date(bad_date)


@patch("services.tournament_service.datetime")
def test_validate_date_in_the_past(mock_datetime):
    mock_datetime.fromisoformat.side_effect = datetime.fromisoformat
    mock_datetime.now.return_value = datetime(2025, 12, 6, 12, 0, tzinfo=UTC)

    with pytest.raises(ValidationError, match="Tournament must start in the future"):
        tournament_service.validate_date("2025-12-06T10:00:00")


@patch("services.tournament_service.datetime")
def test_validate_date_success(mock_datetime):
    mock_datetime.fromisoformat.side_effect = datetime.fromisoformat
    mock_datetime.now.return_value = datetime(2027, 12, 6, 12, 0, tzinfo=UTC)

    result = tournament_service.validate_date("2027-12-07T18:00:00")

    assert result == datetime(2027, 12, 7, 16, 0, tzinfo=UTC)
    assert result.tzinfo == UTC




@patch("services.tournament_service.notification_service.create")
@patch("services.tournament_service.user_repo.list_all_user_ids")
@patch("services.tournament_service.balance_service.add_gold")
@patch("services.tournament_service.user_repo.get_user")
@patch("services.tournament_service.battle_service.fight")
@patch("services.tournament_service.battle_repo.create_battle")
@patch("services.tournament_service.random.shuffle")
def test_run_tournament_full_bracket(mock_shuffle, mock_create_battle, mock_fight, mock_get_user, mock_add_gold, mock_list_users, mock_notify):
    tournament = MagicMock(id=10, name="Royal Cup", discipline="joust", status="open", winner_id=None, gold_reward=20, item_id=None)

    battle_1 = MagicMock(winner_id=2)
    battle_2 = MagicMock(winner_id=3)
    battle_3 = MagicMock(winner_id=3)
    mock_create_battle.side_effect = [battle_1, battle_2, battle_3]

    mock_get_user.return_value = MagicMock(id=3, username="Arthur")
    mock_list_users.return_value = [1, 2, 3, 4]

    tournament_service.run_tournament(tournament, [1, 2, 3, 4])

    assert mock_shuffle.call_count == 1
    assert mock_create_battle.call_count == 3
    assert mock_fight.call_count == 3

    mock_create_battle.assert_called_with(challenger_id=2, opponent_id=3, discipline="joust", tournament_id=10)

    assert tournament.winner_id == 3
    assert tournament.status == "finished"
    mock_add_gold.assert_called_once_with(3, 20)
    assert mock_notify.call_count == 5



def test_join_message_wrong_league():
    user = MagicMock(id=1, role="knight", is_exiled=False, house_id=5)
    tournament = MagicMock(status="open", league="silver")
    knight = MagicMock(league="bronze")

    reason = tournament_service.join_message(user, tournament, knight, participant_ids=[])

    assert reason == "Only silver league knights can join this tournament"


@pytest.mark.parametrize("league, gold_reward, message", [
    ("diamond", 5, "Invalid league"),
    ("bronze", 50, "Gold reward for bronze league must be between 0 and 10"),
    ("bronze", 0, "A tournament must have at least a gold reward or an item prize"),
])
@patch("services.tournament_service.user_repo.get_user", new=MagicMock(return_value=MagicMock(id=1, role="noble")))
def test_create_tournament_league_rules(league, gold_reward, message):
    with pytest.raises(ValidationError, match=message):
        tournament_service.create_tournament(
            creator_id=1, name="Cup", discipline="archery", league=league,
            starts_at="2027-01-01T12:00", gold_reward=gold_reward,
        )


@patch("services.tournament_service.notification_service.create")
@patch("services.tournament_service.balance_service.add_gold")
def test_grant_prize_gold(mock_add_gold, mock_notify):
    tournament = MagicMock(id=10, name="Royal Cup", gold_reward=20, item_id=None)

    tournament_service.grant_prize(tournament, winner_id=3)

    mock_add_gold.assert_called_once_with(3, 20)
    assert mock_notify.call_count == 1


@pytest.mark.parametrize("compensated, expected_text", [
    (False, "You received Longsword for winning Royal Cup!"),
    (True, "You already own Longsword, so you received 15 gold coins for winning Royal Cup!"),
])
@patch("services.tournament_service.notification_service.create")
@patch("services.tournament_service.inventory_service.award_item")
@patch("services.tournament_service.balance_service.add_gold")
def test_grant_prize_item(mock_add_gold, mock_award_item, mock_notify, compensated, expected_text):
    tournament = MagicMock(id=10, gold_reward=0, item_id=7)
    tournament.name = "Royal Cup"
    item = MagicMock(price=15)
    item.name = "Longsword"
    mock_award_item.return_value = (item, compensated)

    tournament_service.grant_prize(tournament, winner_id=3)

    mock_add_gold.assert_not_called()
    mock_award_item.assert_called_once_with(3, 7)
    assert mock_notify.call_args.kwargs["text"] == expected_text
