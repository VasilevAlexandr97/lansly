import html
import re

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from lansly.common.dto import CurrentUser
from lansly.preferences.consts import MAX_LENGTH_FREELANCER_PROFILE
from lansly.preferences.dto import SourceCategoryFollowCountDTO
from lansly.preferences.models import UserPriceFilter
from lansly.projects.consts import (
    MARKETPLACE_LABELS,
    MAX_PRO_GENERATIONS,
    Marketplace,
)
from lansly.projects.dto import ProjectLinks
from lansly.projects.models import Project
from lansly.subscriptions.consts import TRIAL_DAYS
from lansly.subscriptions.dto import SubscriptionInfoDTO


def truncate_project_description(text: str, length: int = 3000) -> str:
    return text[:length] + "..." if len(text) > length else text


def make_hashtag(title: str) -> str:
    cleaned = re.sub(r"[^\w\s]", "", title, flags=re.UNICODE)
    hashtag = cleaned.strip().replace(" ", "_").lower()
    # Убираем дублирующиеся подчёркивания
    hashtag = re.sub(r"_+", "_", hashtag)
    hashtag = hashtag.strip("_")
    return f"#{hashtag}"


def trial_period_message(user: CurrentUser, *, active_note: str = "") -> str:
    if user.is_pro or user.is_admin or user.trial_started_at is None:
        return ""
    now = datetime.now(UTC)
    started_at = user.trial_started_at
    if now < started_at:
        return ""
    ends_at = started_at + timedelta(days=TRIAL_DAYS)
    if now >= ends_at:
        return (
            "⌛ <b>Пробный период завершён</b>\n"
            "Подключите PRO, чтобы получать уведомления. "
            "Категории и фильтры сохранены."
        )
    ends_at_msk = ends_at.astimezone(ZoneInfo("Europe/Moscow"))
    text = f"🎁 Пробный период до <b>{ends_at_msk:%d.%m.%Y %H:%M} МСК</b>"
    return f"{text}\n{active_note}" if active_note else text


def trial_expired_notification_message() -> str:
    return (
        "⌛ <b>Пробный период завершён</b>\n\n"
        "Доступ к уведомлениям о новых заказах приостановлен. "
        "Категории и фильтры сохранены."
    )


def kwork_project_message(project: Project, links: ProjectLinks) -> str:
    title = html.escape(project.title)
    category_title = html.escape(project.category.title)
    description = html.escape(
        truncate_project_description(project.description),
    )
    project_url = html.escape(links.project_url, quote=True)

    customer_block = ""
    if project.customer:
        username = html.escape(project.customer.username)
        customer_url = html.escape(links.customer_url or "", quote=True)
        customer_block = (
            f"👤 Заказчик\n"
            f"• Проектов: {project.customer.user_projects_count}\n"
            f"• Нанято: {project.customer.user_hired_percent}%\n"
            f"• Профиль: <a href='{customer_url}'>{username}</a>\n\n"
        )
    return (
        f"🔔 Новый проект на <b>{MARKETPLACE_LABELS[Marketplace.KWORK]}</b>\n\n"
        f"📂 {category_title}\n\n"
        f"📌 <a href='{project_url}'><b>{title}</b></a>\n\n"
        f"💰 Бюджет\n"
        f"• Желаемый: {project.price} ₽\n"
        f"• Допустимый: {project.possible_price_limit} ₽\n\n"
        f"{customer_block}"
        f"📝 {description}\n\n"
        f"{make_hashtag(project.category.title)}\n\n"
        f"🔗 <a href='{project_url}'>Ссылка на проект</a>"
    )


def flru_project_message(project: Project, links: ProjectLinks) -> str:
    title = html.escape(project.title)
    category_title = html.escape(project.category.title)
    description = html.escape(
        truncate_project_description(project.description),
    )
    project_url = html.escape(links.project_url, quote=True)
    budget = (
        f"{project.price} ₽"
        if project.has_exact_budget
        else "по договорённости"
    )

    return (
        f"🔔 Новый проект на <b>{MARKETPLACE_LABELS[Marketplace.FL]}</b>\n\n"
        f"📂 {category_title}\n\n"
        f"📌 <a href='{project_url}'><b>{title}</b></a>\n\n"
        f"💰 Бюджет: {budget}\n\n"
        f"📝 {description}\n\n"
        f"{make_hashtag(project.category.title)}\n\n"
        f"🔗 <a href='{project_url}'>Ссылка на проект</a>"
    )


def onboarding_start_message() -> str:
    return (
        "👋 Привет! Я <b>Lansly</b> — инструмент, который помогает фрилансерам"
        " находить больше заказов и быстрее на них откликаться.\n\n"
        "🔔 Отслеживаю новые проекты на <b>kwork.ru</b> и <b>fl.ru</b> "
        "и сразу присылаю подходящие в Telegram.\n"
        "✨ Помогаю подготовить персональный отклик с помощью ИИ.\n\n"
        "Чтобы запустить мониторинг, выберите биржу, "
        "а затем нужную категорию.\n\n"
        "<b>Где будем искать заказы?</b>"
    )


def onboarding_select_direction_message(marketplace: Marketplace) -> str:
    return (
        f"<b>{MARKETPLACE_LABELS[marketplace]} · Шаг 1 из 2</b>\n\n"
        "Выберите направление, в котором ищете заказы."
    )


def onboarding_select_category_message(
    marketplace: Marketplace,
    direction: str,
) -> str:
    return (
        f"<b>{MARKETPLACE_LABELS[marketplace]} › "
        f"{html.escape(direction)} · Шаг 2 из 2</b>\n\n"
        "Выберите категорию — по ней будут приходить новые заказы.\n\n"
    )


def onboarding_complete_message(
    marketplace: Marketplace,
    category: str,
) -> str:
    return (
        "✅ Мониторинг запущен\n\n"
        f"Буду присылать новые проекты с {MARKETPLACE_LABELS[marketplace]} "
        f"в категории «{html.escape(category)}».\n\n"
        "🏠 Главное меню Lansly"
    )


def menu_message(
    follow_counts: list[SourceCategoryFollowCountDTO],
    user: CurrentUser,
) -> str:
    if any(item.followed_count > 0 for item in follow_counts):
        sources = "\n".join(
            f"• {MARKETPLACE_LABELS[item.source]} - "
            + (
                str(item.followed_count)
                if item.followed_count > 0
                else "не настроено"
            )
            for item in follow_counts
        )
        monitoring_text = f"<b>📂 Категории для мониторинга:</b>\n{sources}"
    else:
        monitoring_text = (
            "📂 Выберите категории, чтобы получать новые проекты."
        )
    blocks = (
        "🏠 <b>Главное меню Lansly</b>",
        trial_period_message(user),
        (
            "⚡ <b>Lansly</b> отслеживает новые проекты "
            "на kwork.ru и fl.ru с учётом ваших настроек."
        ),
        monitoring_text,
    )
    return "\n\n".join(filter(None, blocks))


def category_settings_select_marketplace_message() -> str:
    return (
        "📂 <b>Источники и категории</b>\n\n"
        "Выберите биржу, чтобы настроить категории для мониторинга."
    )


def category_settings_select_direction_message(
    marketplace: Marketplace,
) -> str:
    return f"<b>{MARKETPLACE_LABELS[marketplace]}</b>\n\nВыберите направление:"


def category_settings_select_category_message(
    marketplace: Marketplace,
    direction: str,
) -> str:
    return (
        f"<b>{MARKETPLACE_LABELS[marketplace]} "
        f"› {html.escape(direction)}</b>\n\n"
        "Выберите категории для мониторинга. "
        "Изменения сохраняются автоматически."
    )


def category_settings_disable_confirmation_message() -> str:
    return (
        "⚠️ <b>Отключить мониторинг?</b>\n\n"
        "Все выбранные категории будут отключены. "
        "Уведомления о новых заказах больше не будут приходить.\n\n"
        "Вы сможете снова настроить мониторинг в любое время."
    )


def category_settings_disabled_message() -> str:
    return (
        "🔕 <b>Мониторинг отключён</b>\n\n"
        "Все категории отключены. "
        "Уведомления о новых заказах больше не будут приходить.\n\n"
        "Чтобы возобновить мониторинг, выберите источник и категорию."
    )


def monitoring_setup_expired_message() -> str:
    return "⌛ Сессия настройки устарела. Начните настройку заново."


def profile_not_set_message() -> str:
    return (
        "👤 <b>Профиль фрилансера</b>\n\n"
        "Профиль ещё не заполнен.\n\n"
        "ℹ️ Профиль используется для генерации "
        "персонализированных откликов на проекты.\n"
        "Чем подробнее вы опишете себя и свои навыки — "
        "тем качественнее будут отклики.\n\n"
        "Нажмите «✏️ Редактировать», чтобы заполнить профиль."
    )


def profile_info_message(about: str) -> str:
    return (
        "👤 <b>Профиль фрилансера</b>\n\n"
        f"{about}\n\n"
        "ℹ️ Этот профиль используется для генерации откликов.\n"
        "Вы можете отредактировать его в любой момент."
    )


def start_edit_profile_message() -> str:
    return (
        "<b>Отправьте одним сообщением информацию о себе:</b>\n\n"
        "• Кто вы и чем занимаетесь\n"
        "• Ваш стек технологий / навыки\n"
        "• Опыт работы\n"
        "• Ссылки на портфолио\n"
        "• Релевантные проекты и специализацию\n\n"
        "<b>Чем подробнее профиль — тем качественнее будут отклики.</b>\n\n"
        "<b>Пример:</b>\n\n"
        "Я frontend-разработчик с опытом 5+ лет.\n"
        "Работаю с HTML, CSS, JavaScript, TypeScript, React, Next.js.\n"
        "Разрабатываю лендинги, интернет-магазины и CRM-системы.\n\n"
        "Есть опыт интеграции API, Telegram-ботов и админ-панелей.\n\n"
        "Портфолио:\n"
        "https://example.com\n"
        "https://github.com/example\n\n"
        f"⚠️ Максимум — {MAX_LENGTH_FREELANCER_PROFILE} символов."
    )


def profile_length_error_message() -> str:
    return (
        "❌ Текст профиля слишком длинный.\n\n"
        f"Максимальная длина — {MAX_LENGTH_FREELANCER_PROFILE} символов.\n\n"
        "Сократите описание и попробуйте снова."
    )


def stop_words_menu_message(words: list[str], limit: int) -> str:
    stop_words_list = "\n".join(
        f"{i}. {word}" for i, word in enumerate(words, start=1)
    )
    return (
        "🛑 <b>Стоп-слова</b>\n\n"
        "Стоп-слова — это фильтр для уведомлений.\n\n"
        "Если в названии или описании нового проекта "
        "встретится такое слово — вы <b>не получите</b> "
        "уведомление об этом проекте.\n\n"
        f"📝 Ваши стоп-слова ({len(words)}/{limit})\n\n"
        f"{stop_words_list}"
    )


def start_add_stop_words_message() -> str:
    return (
        "✏️ <b>Добавление стоп-слов</b>\n\n"
        "Введите одно или несколько слов через запятую.\n\n"
        "Проекты, содержащие эти слова в названии или описании, "
        "не будут приходить вам в уведомления.\n\n"
        "<b>Пример:</b>\n"
        "работа, тест, копирайтинг, telegram\n\n"
        'Чтобы отменить — нажмите кнопку "✖️ Отмена"'
    )


def start_delete_stop_words_message(words: list[str]) -> str:
    stop_words_list = "\n".join(
        f"{i}. {word}" for i, word in enumerate(words, start=1)
    )
    return (
        "🗑 <b>Удаление стоп-слов</b>\n\n"
        "Введите одно или несколько слов через запятую, "
        "которые хотите удалить из стоп-листа.\n\n"
        "<b>Текущие стоп-слова:</b>\n"
        f"{stop_words_list}\n\n"
        "<b>Пример:</b>\n"
        "тест, копирайтинг\n\n"
        'Чтобы отменить — нажмите кнопку "✖️ Отмена"'
    )


def empty_stop_words_delete_message() -> str:
    return "У вас пока нет стоп-слов, поэтому удалять нечего."


def stop_words_limit_exceeded_message(limit: int) -> str:
    return f"❌ Достигнут лимит в {limit} стоп-слов."


def price_filter_menu_message(
    price_filter: UserPriceFilter | None = None,
) -> str:
    text = (
        "💰 <b>Фильтр цен</b>\n\n"
        "Фильтр цен позволяет убирать из уведомлений проекты "
        "с бюджетом вне указанного диапазона.\n\n"
    )
    if price_filter:
        text += (
            f"✅ Текущий фильтр: от {price_filter.min_price}₽ "
            f"до {price_filter.max_price}₽"
        )
    else:
        text += "❌ Фильтр не установлен — приходят проекты с любой ценой."
    return text


def start_set_price_filter_message() -> str:
    return (
        "✏️ <b>Установка фильтра цен</b>\n\n"
        "Выберите готовый пресет "
        "или введите свой диапазон в формате: min-max\n\n"
        "Например: 1000-50000\n\n"
        'Чтобы отменить — нажмите кнопку "✖️ Отмена"'
    )


def price_filter_format_error_message() -> str:
    return (
        "❌ Неверный формат. Введите два числа через дефис: min-max\n\n"
        "Пример: 1000-50000\n\n"
    )


def hidden_customers_menu_message(total: int) -> str:
    title = "🚫 <b>Скрытые заказчики</b>\n\n"
    if not total:
        return (
            f"{title}У вас пока нет скрытых заказчиков.\n\n"
            "Чтобы скрыть заказчика, нажмите «🚫 Скрыть заказчика» "
            "в уведомлении о проекте."
        )
    return (
        f"{title}Всего скрыто: {total}\n\n"
        "Вы не получаете уведомления о проектах этих заказчиков. "
        "Чтобы возобновить уведомления, нажмите «Вернуть» рядом с именем."
    )


def customer_hidden_message() -> str:
    return "🚫 Вы больше не будете получать проекты этого заказчика."


def customer_unhidden_message() -> str:
    return "✅ Вы снова будете получать проекты этого заказчика."


def generating_proposal_message() -> str:
    return "🔄 Генерирую"


def generating_proposal_failed_message() -> str:
    return "😔 Не удалось сгенерировать отклик"


def already_generating_proposal_message() -> str:
    return "⏳ Уже генерирую"


def generation_limit_exceeded_message(limit: int, is_pro: bool) -> str:
    if is_pro:
        return (
            "❌ Лимит генераций на этот период исчерпан.\n\n"
            f"По тарифу PRO доступно {limit} генераций. "
            "Новый лимит появится после продления подписки."
        )
    return (
        "❌ Бесплатный лимит генераций исчерпан.\n\n"
        f"Бесплатно можно сгенерировать только {limit} откликов. "
        f"Оформите PRO подписку — {MAX_PRO_GENERATIONS} генераций в месяц."
    )


def pro_subscription_info_message(
    price: Decimal,
    duration_days: int,
    user: CurrentUser,
) -> str:
    blocks = (
        "👑 <b>Lansly PRO</b>",
        trial_period_message(
            user,
            active_note=(
                "При подключении PRO оставшееся время добавится к подписке."
            ),
        ),
        (
            "🔔 <b>Новые заказы прямо в Telegram.</b> Выбери категории "
            "на Kwork и FL.ru, настрой фильтры — бот пришлёт подходящие "
            "проекты."
        ),
        (
            f"🤖 <b>{MAX_PRO_GENERATIONS} генераций откликов "
            "на оплаченный период.</b> Нашёл интересный заказ? "
            "ИИ поможет набросать текст отклика."
        ),
        (
            f"💳 <b>{price:.0f} ₽ за {duration_days} дней.</b> "
            "Подписка продлевается автоматически. Отключить продление "
            "можно в разделе «Управление подпиской». "
            "Доступ сохранится до конца оплаченного периода."
        ),
    )
    return "\n\n".join(filter(None, blocks))


def payment_message(
    payment_id: str,
    email: str,
    amount: Decimal,
    link: str,
) -> str:
    return (
        f"🛒 Платеж: <b>{payment_id}</b>\n\n"
        f"💰 Cумма: {amount:.0f}₽\n\n"
        f"✅ Используется email: {email}\n\n"
        f"💳 Перейди по ссылке для оплаты: {link}\n\n"
        "Либо жми оплатить 👇"
    )


def payment_email_message() -> str:
    return "✍️ Введи свой email (он нужен для чека):"


def payment_email_validation_error_message() -> str:
    return "❌ Такой email не подходит. Попробуй ещё раз:"


def subscription_exists_message():
    return "👑 У вас уже оформлена PRO подписка."


def not_active_subscription_message() -> str:
    return (
        "👑 <b>Подписка PRO сейчас неактивна</b>\n\n"
        "Твои категории и фильтры сохранились. Подключи PRO, "
        "чтобы снова получать подходящие заказы в Telegram."
    )


def subscription_info_message(info: SubscriptionInfoDTO):
    status = "✅ Активна"
    if info.is_cancelled:
        status = "⏳ Отменена"
    expires_at = info.expires_at.strftime("%d.%m.%Y")
    text = (
        "👑 Управление подпиской\n\n"
        f"Тариф: {info.plan_name}\n"
        f"Статус: {status}\n"
        f"Оплачен до: {expires_at}\n"
        f"Осталось дней: {info.days_left}\n\n"
    )

    if info.is_cancelled:
        text += "Подписка отменена. PRO-доступ сохранится до конца периода."
    return text


def subscription_cancelled_message(expires_at: datetime) -> str:
    return (
        "✅ Подписка отменена.\n\n"
        f"PRO-доступ сохранится до {expires_at.strftime('%d.%m.%Y')}.\n"
        "Никаких списаний больше не будет.\n\n"
        "Спасибо, что были с нами!"
    )


def subscription_already_cancelled_message() -> str:
    return "❌ Подписка уже была отменена ранее."


def antiflood_message() -> str:
    return "✋ Слишком частые запросы"


def try_again_later_message() -> str:
    return "⚠️ Попробуйте позже"


def about_project_message() -> str:
    # TODO: хардкод ссылок
    return (
        "ℹ️ <b>Lansly</b>\n\n"
        "📊 Отслеживаю новые проекты на Kwork и "
        "помогаю генерировать отклики через нейросеть.\n\n"
        "🔗 <b>Полезные ссылки:</b>\n\n"
        "🌐 Сайт — <a href='https://lansly.ru'>lansly.ru</a>\n\n"
        "🆘 Поддержка — @askanonagent\n\n"
        "📢 Канал с проектами — https://t.me/freelance_pr_feed\n\n"
        "💬 Остались вопросы? Пиши в саппорт!"
    )


def error_message() -> str:
    # TODO: хардкод админа
    return (
        "😔 Произошла непредвиденная ошибка.\n\n"
        "Попробуйте еще раз немного позже. "
        "Если ошибка повторяется, сообщите администратору "
        "@askanonagent"
    )


def error_callback_message() -> str:
    return "😔 Произошла непредвиденная ошибка."
