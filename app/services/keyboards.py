try:
    from aiogram.types import KeyboardButton, ReplyKeyboardMarkup
except ModuleNotFoundError:
    from dataclasses import dataclass

    @dataclass
    class KeyboardButton:
        text: str

    @dataclass
    class ReplyKeyboardMarkup:
        keyboard: list[list[KeyboardButton]]
        resize_keyboard: bool
        input_field_placeholder: str


MAIN_KEYBOARD_ROWS = [
    ["/status", "/today", "/report"],
    ["/top", "/history", "/undo"],
]


def main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=label) for label in row]
            for row in MAIN_KEYBOARD_ROWS
        ],
        resize_keyboard=True,
        input_field_placeholder="\u041d\u0430\u043f\u0438\u0448\u0438 \u0440\u0430\u0441\u0445\u043e\u0434 \u0438\u043b\u0438 \u0432\u044b\u0431\u0435\u0440\u0438 \u043a\u043d\u043e\u043f\u043a\u0443",
    )
