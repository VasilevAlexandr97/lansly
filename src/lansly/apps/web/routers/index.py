from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter
from fastapi.requests import Request
from fastapi.templating import Jinja2Templates

from lansly.preferences.consts import MAX_STOP_WORDS
from lansly.projects.consts import MAX_FREE_GENERATIONS, MAX_PRO_GENERATIONS
from lansly.subscriptions.consts import TRIAL_DAYS

router = APIRouter()


@router.get("/")
@inject
async def index(request: Request, templates: FromDishka[Jinja2Templates]):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "trial_days": TRIAL_DAYS,
            "pro_price_rub": 349,
            "pro_duration_days": 30,
            "free_generations": MAX_FREE_GENERATIONS,
            "pro_generations": MAX_PRO_GENERATIONS,
            "max_stop_words": MAX_STOP_WORDS,
        },
    )
