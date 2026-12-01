from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID

import pytest

from lansly.apps.telegram_bot import messages as m
from lansly.common.dto import CurrentUser
from lansly.preferences.dto import SourceCategoryFollowCountDTO as Count
from lansly.subscriptions.consts import TRIAL_DAYS

USER = CurrentUser(id=UUID(int=0))


def test_onboarding_welcome():
    # Проверяет упоминание обеих площадок и предложение выбрать биржу в
    # приветствии онбординга.
    text = m.onboarding_start_message()
    assert "kwork.ru" in text
    assert "fl.ru" in text
    assert "выберите биржу" in text


@pytest.mark.parametrize(
    ("source", "label"),
    [("fl", "FL"), ("kwork", "KWORK")],
)
def test_onboarding_direction(source, label):
    # Проверяет название выбранной площадки и номер первого шага в сообщении
    # выбора направления.
    text = m.onboarding_select_direction_message(source)
    assert label in text
    assert "Шаг 1 из 2" in text


def test_onboarding_category():
    # Проверяет название площадки, номер второго шага и HTML-экранирование
    # названия направления при выборе категории.
    text = m.onboarding_select_category_message("fl", "<Лого> & Web")
    assert "FL" in text
    assert "Шаг 2 из 2" in text
    assert "&lt;Лого&gt; &amp; Web" in text


def test_onboarding_complete():
    # Проверяет название площадки, HTML-экранирование категории и сообщение о
    # запуске мониторинга после онбординга.
    text = m.onboarding_complete_message("kwork", "<Лого>")
    assert "KWORK" in text
    assert "&lt;Лого&gt;" in text
    assert "Мониторинг запущен" in text


def test_menu_source_counts():
    # Проверяет отображение отдельных счётчиков подписок Kwork и FL.ru в
    # главном меню.
    text = m.menu_message([Count("kwork", 3), Count("fl", 2)], USER)
    assert "KWORK - 3" in text
    assert "FL - 2" in text


@pytest.mark.parametrize("counts", [[], [Count("fl", 0), Count("kwork", 0)]])
def test_menu_no_follows(counts):
    # Проверяет предложение выбрать категории при пустом списке счётчиков или
    # нулевых подписках на обеих площадках.
    assert "Выберите категории" in m.menu_message(counts, USER)


def test_menu_one_active_source():
    # Проверяет показ счётчика активной площадки и пометки «не настроено» у
    # площадки без подписок.
    text = m.menu_message([Count("kwork", 1), Count("fl", 0)], USER)
    assert "KWORK - 1" in text
    assert "FL - не настроено" in text


@pytest.mark.parametrize(
    ("source", "label"),
    [("fl", "FL"), ("kwork", "KWORK")],
)
def test_settings_messages(source, label):
    # Проверяет наличие сообщения выбора площадки и её названия в сообщениях
    # выбора направления и категории настроек.
    assert m.category_settings_select_marketplace_message()
    assert label in m.category_settings_select_direction_message(source)
    assert label in m.category_settings_select_category_message(source, "Web")


def test_settings_direction_escaping():
    # Проверяет HTML-экранирование названия направления в сообщении выбора
    # категории настроек.
    assert (
        "&lt;Web&gt; &amp; API"
        in m.category_settings_select_category_message("fl", "<Web> & API")
    )


def test_settings_disable_messages():
    # Проверяет упоминание отключения в запросе подтверждения и сообщении о
    # завершённом отключении мониторинга.
    assert (
        "отключить"
        in m.category_settings_disable_confirmation_message().lower()
    )
    assert "отключ" in m.category_settings_disabled_message().lower()


def test_expired_setup_message():
    # Проверяет, что сообщение об устаревшей настройке непустое и указывает на
    # истечение её срока.
    text = m.monitoring_setup_expired_message()
    assert text
    assert "устар" in text.lower() or "истек" in text.lower()


def test_pro_offer_with_active_trial():
    user = CurrentUser(
        id=USER.id,
        trial_started_at=datetime.now(UTC) - timedelta(hours=1),
    )

    text = m.pro_subscription_info_message(Decimal(349), 30, user)
    title, trial, monitoring, *_ = text.split("\n\n")

    assert title == "👑 <b>Lansly PRO</b>"
    assert trial.startswith("🎁 Пробный период до <b>")
    assert "оставшееся время добавится к подписке" in trial
    assert monitoring.startswith("🔔")
    assert text.count("🎁") == 1


def test_pro_offer_with_expired_trial():
    user = CurrentUser(
        id=USER.id,
        trial_started_at=datetime.now(UTC) - timedelta(days=TRIAL_DAYS + 1),
    )

    text = m.pro_subscription_info_message(Decimal(349), 30, user)
    _, trial, monitoring, *_ = text.split("\n\n")

    assert trial.startswith("⌛ <b>Пробный период завершён</b>")
    assert monitoring.startswith("🔔")
    assert "дней бесплатно" not in text
    assert "оставшееся время добавится" not in text


def test_pro_offer_without_trial():
    text = m.pro_subscription_info_message(Decimal(349), 30, USER)
    title, monitoring, *_ = text.split("\n\n")

    assert title == "👑 <b>Lansly PRO</b>"
    assert monitoring.startswith("🔔")
    assert "Пробный период" not in text
