from fastapi import APIRouter

from . import (
    auth,
    brain_dump,
    calendar_entries,
    calendar_entry_series,
    calendars,
    day_templates,
    days,
    factoids,
    google,
    me,
    push_notifications,
    push_subscriptions,
    routine_definitions,
    routines,
    tactics,
    task_definitions,
    tasks,
    time_block_definitions,
    triggers,
    twilio,
    usecase_config,
    user_check_ins,
)

# Everything on `router` needs a signed-in device; app.py enforces that once for all of it.
router = APIRouter()
public_router = APIRouter()

public_router.include_router(auth.public_router, prefix="/auth", tags=["auth"])
public_router.include_router(google.webhook_router, prefix="/google", tags=["google"])
public_router.include_router(twilio.router, prefix="/twilio", tags=["twilio"])

router.include_router(auth.router, prefix="/auth", tags=["auth"])
router.include_router(
    google.router,
    prefix="/google",
    tags=[
        "google",
        "auth",
    ],
)
router.include_router(
    me.router,
    prefix="/me",
    tags=[
        "auth",
        "user",
    ],
)
router.include_router(
    user_check_ins.router,
    prefix="/me/check-ins",
    tags=["check-ins", "user"],
)
router.include_router(
    brain_dump.router,
    prefix="/brain-dump",
    tags=["brain-dump"],
)
router.include_router(
    factoids.router,
    prefix="/factoids",
    tags=["factoids"],
)
router.include_router(
    calendar_entries.router,
    prefix="/calendar-entries",
    tags=["calendar-entries"],
)
router.include_router(
    calendar_entry_series.router,
    prefix="/calendar-entry-series",
    tags=["calendar-entry-series"],
)
router.include_router(
    push_notifications.router,
    prefix="/push-notifications",
    tags=["push-notifications"],
)
router.include_router(
    push_subscriptions.router,
    prefix="/push",
    tags=["push", "notifications"],
)
router.include_router(
    tasks.router,
    prefix="/tasks",
    tags=["tasks"],
)
router.include_router(
    days.router,
    prefix="/days",
    tags=[
        "day",
        "scheduling",
        "planning",
    ],
)
router.include_router(
    day_templates.router,
    prefix="/day-templates",
    tags=["day-templates"],
)
router.include_router(
    task_definitions.router,
    prefix="/task-definitions",
    tags=["task-definitions"],
)
router.include_router(
    routine_definitions.router,
    prefix="/routine-definitions",
    tags=["routine-definitions"],
)
router.include_router(
    routines.router,
    prefix="/routines",
    tags=["routines"],
)
router.include_router(
    time_block_definitions.router,
    prefix="/time-block-definitions",
    tags=["time-block-definitions"],
)
router.include_router(
    triggers.router,
    prefix="/triggers",
    tags=["triggers"],
)
router.include_router(
    tactics.router,
    prefix="/tactics",
    tags=["tactics"],
)
router.include_router(
    calendars.router,
    prefix="/calendars",
    tags=["calendars"],
)
router.include_router(
    usecase_config.router,
    tags=["usecase-configs"],
)
