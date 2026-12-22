import contextlib
import logging

from aiogram import Bot, F, Router, types
from aiogram.enums import ChatType
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from dishka.integrations.aiogram import FromDishka, inject

from lansly.apps.telegram_bot.keyboards import (
    HiddenCustomerAction,
    HiddenCustomerCB,
    HiddenCustomersMenuCB,
    PresetPriceFilterCB,
    UnhideCustomerMenuCB,
    build_edit_profile_kbd,
    build_hidden_customers_menu_kbd,
    build_price_filter_menu_kbd,
    build_profile_menu_kbd,
    build_start_add_stop_words_kbd,
    build_start_delete_stop_words_kbd,
    build_start_set_price_filter_kbd,
    build_stop_words_menu_kbd,
    update_hidden_customer_kbd,
)
from lansly.apps.telegram_bot.messages import (
    customer_hidden_message,
    customer_unhidden_message,
    empty_stop_words_delete_message,
    hidden_customers_menu_message,
    price_filter_format_error_message,
    price_filter_menu_message,
    profile_info_message,
    profile_length_error_message,
    profile_not_set_message,
    start_add_stop_words_message,
    start_delete_stop_words_message,
    start_edit_profile_message,
    start_set_price_filter_message,
    stop_words_limit_exceeded_message,
    stop_words_menu_message,
)
from lansly.apps.telegram_bot.states import (
    FreelancerProfileState,
    PriceFilterState,
    StopWordsState,
)
from lansly.preferences.exceptions import (
    FreelancerProfileLengthError,
    PriceFilterRangeError,
)
from lansly.preferences.services import (
    UserFreelancerProfileService,
    UserHiddenCustomerService,
    UserPriceFilterService,
    UserStopWordsService,
)

logger = logging.getLogger(__name__)

router = Router()
router.message.filter(F.chat.type == ChatType.PRIVATE)
router.callback_query.filter(
    F.message.chat.type == ChatType.PRIVATE,
)


@router.callback_query(F.data == "profile")
@router.callback_query(F.data == "cancel_edit_profile")
@inject
async def profile_menu(
    call: types.CallbackQuery,
    service: FromDishka[UserFreelancerProfileService],
    state: FSMContext,
):
    profile = await service.get_profile()
    if profile and profile.about:
        text = profile_info_message(profile.about)
    else:
        text = profile_not_set_message()
    keyboard = build_profile_menu_kbd()
    await call.message.edit_text(text, reply_markup=keyboard)
    await state.clear()


@router.callback_query(F.data == "edit_profile")
@inject
async def start_edit_profile(
    call: types.CallbackQuery,
    state: FSMContext,
):
    text = start_edit_profile_message()
    keyboard = build_edit_profile_kbd()
    await state.set_data({"last_message_id": call.message.message_id})
    await state.set_state(FreelancerProfileState.edit)
    await call.message.edit_text(text, reply_markup=keyboard)


@router.message(FreelancerProfileState.edit, F.text)
@inject
async def edit_profile(
    message: types.Message,
    service: FromDishka[UserFreelancerProfileService],
    bot: FromDishka[Bot],
    state: FSMContext,
):
    if not message.text:
        return
    state_data = await state.get_data()
    last_message_id = state_data.get("last_message_id")
    profile_text = message.text
    try:
        profile = await service.edit_or_create_profile(profile_text)
        if profile and profile.about:
            text = profile_info_message(profile.about)
        else:
            text = profile_not_set_message()
    except FreelancerProfileLengthError:
        text = profile_length_error_message()
    keyboard = build_profile_menu_kbd()
    await message.answer(text, reply_markup=keyboard)
    try:
        if last_message_id:
            await bot.delete_message(message.from_user.id, last_message_id)
    except TelegramBadRequest:
        pass
    await state.clear()


@router.callback_query(F.data == "stop_words_menu")
@router.callback_query(F.data == "cancel_add_stop_words")
@router.callback_query(F.data == "cancel_delete_stop_words")
@inject
async def stop_words_menu(
    call: types.CallbackQuery,
    service: FromDishka[UserStopWordsService],
    state: FSMContext,
):
    result = await service.get_stop_words()
    text = stop_words_menu_message(words=result.words, limit=result.limit)
    keyboard = build_stop_words_menu_kbd()
    await call.message.edit_text(text, reply_markup=keyboard)
    await state.clear()


@router.callback_query(F.data == "add_stop_words")
@inject
async def start_add_stop_words(
    call: types.CallbackQuery,
    service: FromDishka[UserStopWordsService],
    state: FSMContext,
):
    result = await service.count_stop_words()
    if result.count >= result.limit:
        text = stop_words_limit_exceeded_message(result.limit)
        await call.answer(text, show_alert=True)
    else:
        text = start_add_stop_words_message()
        keyboard = build_start_add_stop_words_kbd()
        await state.set_data({"last_message_id": call.message.message_id})
        await state.set_state(StopWordsState.add)
        await call.message.edit_text(text, reply_markup=keyboard)


@router.message(StopWordsState.add, F.text)
@inject
async def add_stop_words(
    message: types.Message,
    service: FromDishka[UserStopWordsService],
    state: FSMContext,
    bot: FromDishka[Bot],
):
    state_data = await state.get_data()
    last_message_id = state_data.get("last_message_id")
    stop_words = message.text.split(",")
    result = await service.add_stop_words(stop_words)
    text = stop_words_menu_message(words=result.words, limit=result.limit)
    keyboard = build_stop_words_menu_kbd()
    if last_message_id is not None:
        with contextlib.suppress(TelegramBadRequest):
            await bot.delete_message(message.from_user.id, last_message_id)
    await message.answer(text, reply_markup=keyboard)
    await state.clear()


@router.callback_query(F.data == "delete_stop_words")
@inject
async def start_delete_stop_words(
    call: types.CallbackQuery,
    service: FromDishka[UserStopWordsService],
    state: FSMContext,
):
    result = await service.get_stop_words()
    if not result.words:
        text = empty_stop_words_delete_message()
        await call.answer(text, show_alert=True)
    else:
        text = start_delete_stop_words_message(result.words)
        keyboard = build_start_delete_stop_words_kbd()
        await state.set_data({"last_message_id": call.message.message_id})
        await state.set_state(StopWordsState.delete)
        await call.message.edit_text(text, reply_markup=keyboard)


@router.message(StopWordsState.delete, F.text)
@inject
async def delete_stop_words(
    message: types.Message,
    service: FromDishka[UserStopWordsService],
    bot: FromDishka[Bot],
    state: FSMContext,
):
    state_data = await state.get_data()
    last_message_id = state_data.get("last_message_id")
    stop_words = message.text.split(",")
    result = await service.delete_stop_words(stop_words)
    text = stop_words_menu_message(words=result.words, limit=result.limit)
    keyboard = build_stop_words_menu_kbd()
    if last_message_id is not None:
        with contextlib.suppress(TelegramBadRequest):
            await bot.delete_message(message.from_user.id, last_message_id)
    await message.answer(text, reply_markup=keyboard)
    await state.clear()


@router.callback_query(F.data == "price_filter_menu")
@router.callback_query(F.data == "cancel_set_price_filter")
@inject
async def price_filter_menu(
    call: types.CallbackQuery,
    service: FromDishka[UserPriceFilterService],
    state: FSMContext,
):
    price_filter = await service.get_price_filter()
    text = price_filter_menu_message(price_filter)
    keyboard = build_price_filter_menu_kbd(with_clear=price_filter is not None)
    await call.message.edit_text(
        text=text,
        reply_markup=keyboard,
    )
    await call.answer()
    await state.clear()


@router.callback_query(F.data == "set_price_filter")
@inject
async def start_set_price_filter(
    call: types.CallbackQuery,
    state: FSMContext,
):
    text = start_set_price_filter_message()
    keyboard = build_start_set_price_filter_kbd()
    await state.set_data({"last_message_id": call.message.message_id})
    await state.set_state(PriceFilterState.set)
    await call.message.edit_text(text=text, reply_markup=keyboard)


@router.callback_query(PresetPriceFilterCB.filter())
@inject
async def set_preset_price_filter(
    call: types.CallbackQuery,
    service: FromDishka[UserPriceFilterService],
    callback_data: PresetPriceFilterCB,
    state: FSMContext,
):
    price_filter = await service.set_price_filter(
        min_price=callback_data.min_price,
        max_price=callback_data.max_price,
    )
    text = price_filter_menu_message(price_filter)
    keyboard = build_price_filter_menu_kbd(with_clear=True)
    await call.message.edit_text(text, reply_markup=keyboard)
    await state.clear()


@router.message(PriceFilterState.set)
@inject
async def set_price_filter(
    message: types.Message,
    service: FromDishka[UserPriceFilterService],
    bot: FromDishka[Bot],
    state: FSMContext,
):
    if message.text is None:
        return
    set_last_msg = False
    raw = message.text.strip()
    parts = raw.split("-", 1)
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        text = price_filter_format_error_message()
        keyboard = build_start_set_price_filter_kbd()
        set_last_msg = True
    else:
        min_price = int(parts[0])
        max_price = int(parts[1])
        try:
            price_filter = await service.set_price_filter(
                min_price=min_price,
                max_price=max_price,
            )
            text = price_filter_menu_message(price_filter)
            keyboard = build_price_filter_menu_kbd(with_clear=True)
        except PriceFilterRangeError:
            text = price_filter_format_error_message()
            keyboard = build_start_set_price_filter_kbd()
            set_last_msg = True
    state_data = await state.get_data()
    # TODO: вынести в отдельную функцию, удаление предыдущего сообщения
    last_message_id = state_data.get("last_message_id")
    if last_message_id is not None:
        with contextlib.suppress(TelegramBadRequest):
            await bot.delete_message(message.from_user.id, last_message_id)
    r = await message.answer(text, reply_markup=keyboard)
    if set_last_msg:
        await state.set_data({"last_message_id": r.message_id})
    else:
        await state.clear()


@router.callback_query(F.data == "clear_price_filter")
@inject
async def clear_price_filter(
    call: types.CallbackQuery,
    service: FromDishka[UserPriceFilterService],
):
    await service.clear_price_filter()
    text = price_filter_menu_message()
    keyboard = build_price_filter_menu_kbd(with_clear=False)
    await call.message.edit_text(text, reply_markup=keyboard)


@router.callback_query(
    HiddenCustomerCB.filter(F.action == HiddenCustomerAction.HIDE),
)
@inject
async def hide_customer(
    call: types.CallbackQuery,
    service: FromDishka[UserHiddenCustomerService],
    callback_data: HiddenCustomerCB,
):
    if (
        not isinstance(call.message, types.Message)
        or call.message.reply_markup is None
    ):
        await call.answer()
        return

    customer_id = callback_data.customer_id
    await service.hide_customer(customer_id)
    text = customer_hidden_message()
    keyboard = update_hidden_customer_kbd(
        keyboard=call.message.reply_markup,
        customer_id=callback_data.customer_id,
        is_hidden=True,
    )
    await call.message.edit_reply_markup(reply_markup=keyboard)
    await call.answer(text)


@router.callback_query(
    HiddenCustomerCB.filter(F.action == HiddenCustomerAction.UNHIDE),
)
@inject
async def unhide_customer(
    call: types.CallbackQuery,
    service: FromDishka[UserHiddenCustomerService],
    callback_data: HiddenCustomerCB,
):
    if (
        not isinstance(call.message, types.Message)
        or call.message.reply_markup is None
    ):
        await call.answer()
        return

    customer_id = callback_data.customer_id
    await service.unhide_customer(customer_id)
    text = customer_unhidden_message()
    keyboard = update_hidden_customer_kbd(
        keyboard=call.message.reply_markup,
        customer_id=callback_data.customer_id,
        is_hidden=False,
    )
    await call.message.edit_reply_markup(reply_markup=keyboard)
    await call.answer(text)


async def _show_hidden_customers(
    message: types.Message,
    service: UserHiddenCustomerService,
    page: int,
) -> None:
    result = await service.get_hidden_customers(page=page)
    text = hidden_customers_menu_message(result.total)
    keyboard = build_hidden_customers_menu_kbd(result)
    try:
        await message.edit_text(text, reply_markup=keyboard)
    except TelegramBadRequest as exc:
        if "message is not modified" not in exc.message.lower():
            raise


@router.callback_query(HiddenCustomersMenuCB.filter())
@inject
async def hidden_customers_menu(
    call: types.CallbackQuery,
    service: FromDishka[UserHiddenCustomerService],
    callback_data: HiddenCustomersMenuCB,
) -> None:
    if isinstance(call.message, types.Message):
        await _show_hidden_customers(call.message, service, callback_data.page)
    await call.answer()


@router.callback_query(UnhideCustomerMenuCB.filter())
@inject
async def unhide_customer_from_menu(
    call: types.CallbackQuery,
    service: FromDishka[UserHiddenCustomerService],
    callback_data: UnhideCustomerMenuCB,
) -> None:
    if not isinstance(call.message, types.Message):
        await call.answer()
        return

    await service.unhide_customer(callback_data.customer_id)
    await _show_hidden_customers(call.message, service, callback_data.page)
    await call.answer(customer_unhidden_message())
