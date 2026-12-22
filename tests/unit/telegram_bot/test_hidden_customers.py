from uuid import uuid7

import pytest

from aiogram.methods import AnswerCallbackQuery, EditMessageText

from lansly.apps.telegram_bot.keyboards import (
    HiddenCustomersMenuCB,
    MainMenuCB,
    UnhideCustomerMenuCB,
    build_main_menu_kbd,
)
from lansly.apps.telegram_bot.messages import customer_unhidden_message

pytestmark = pytest.mark.asyncio


async def test_empty_hidden_customers_from_main_menu(bot_client, bot):
    button = next(
        b
        for row in build_main_menu_kbd().inline_keyboard
        for b in row
        if b.text == "🚫 Скрытые заказчики"
    )
    assert button.callback_data == HiddenCustomersMenuCB(page=1).pack()
    await bot_client.click(button.callback_data)
    edit = bot.get_last_method(EditMessageText)
    assert "пока нет скрытых заказчиков" in edit.text
    ((back,),) = edit.reply_markup.inline_keyboard
    assert MainMenuCB.unpack(back.callback_data).delete_message


async def test_unhide_last_on_second_page(bot_client, bot, hidden_customers):
    ids = [uuid7() for _ in range(11)]
    for customer_id in ids:
        await hidden_customers.hide_customer(customer_id)

    await bot_client.click(HiddenCustomersMenuCB().pack())
    first = bot.get_last_method(EditMessageText)
    assert "Всего скрыто: 11" in first.text
    rows = first.reply_markup.inline_keyboard
    assert [b.text for b in rows[-2]] == ["1/2", "➡️"]
    assert (
        UnhideCustomerMenuCB.unpack(rows[0][0].callback_data).customer_id
        == ids[-1]
    )

    await bot_client.click(rows[-2][-1].callback_data)
    second = bot.get_last_method(EditMessageText)
    ((restore,), navigation, _) = second.reply_markup.inline_keyboard
    assert [b.text for b in navigation] == ["⬅️", "2/2"]
    assert (
        UnhideCustomerMenuCB.unpack(restore.callback_data).customer_id
        == ids[0]
    )

    await bot_client.click(restore.callback_data)
    updated = bot.get_last_method(EditMessageText)
    assert "Всего скрыто: 10" in updated.text
    assert updated.reply_markup.inline_keyboard == [*rows[:-2], rows[-1]]
    assert (
        bot.get_last_method(AnswerCallbackQuery).text
        == customer_unhidden_message()
    )


async def test_unhide_only_customer_and_repeat(
    bot_client, bot, hidden_customers,
):
    customer_id = uuid7()
    await hidden_customers.hide_customer(customer_id)
    data = UnhideCustomerMenuCB(customer_id=customer_id, page=1).pack()
    for _ in range(2):
        await bot_client.click(data)
        edit = bot.get_last_method(EditMessageText)
        assert "пока нет скрытых заказчиков" in edit.text
        assert len(edit.reply_markup.inline_keyboard) == 1
