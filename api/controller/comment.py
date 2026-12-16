from fastapi import BackgroundTasks, Query

from api.di import (
    CommentServiceDep,
    CurrentUser,
    EventsDep,
    ModeratorUser,
    OptionalUser,
    PositiveIntPath,
)
from models import Comment, CommentStatus
from schemas.comment import (
    CommentCreate,
    CommentModerate,
    CommentRead,
    CommentUpdate,
)
from schemas.common import Page


async def create_comment(
    article_id: PositiveIntPath,
    data: CommentCreate,
    user: CurrentUser,
    service: CommentServiceDep,
    background_tasks: BackgroundTasks,
    events: EventsDep,
) -> Comment:
    comment = await service.create(user, article_id, data)
    background_tasks.add_task(
        events.publish,
        "comment.created",
        {
            "comment_id": comment.id,
            "article_id": article_id,
            "author_id": user.id,
        },
    )
    return comment


async def list_comments(
    article_id: PositiveIntPath,
    viewer: OptionalUser,
    service: CommentServiceDep,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> Page[CommentRead]:
    return await service.list_for_article(
        article_id,
        viewer,
        page,
        size,
    )


async def list_moderation(
    _moderator: ModeratorUser,
    service: CommentServiceDep,
    status_filter: CommentStatus | None = Query(None, alias="status"),
    article_id: int | None = Query(None, gt=0),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> Page[CommentRead]:
    return await service.list_moderation(
        _moderator,
        article_id,
        status_filter,
        page,
        size,
    )


async def read_comment(
    comment_id: PositiveIntPath,
    viewer: OptionalUser,
    service: CommentServiceDep,
) -> Comment:
    return await service.get_comment(comment_id, viewer)


async def update_comment(
    comment_id: PositiveIntPath,
    data: CommentUpdate,
    user: CurrentUser,
    service: CommentServiceDep,
) -> Comment:
    return await service.update(user, comment_id, data)


async def delete_comment(
    comment_id: PositiveIntPath,
    user: CurrentUser,
    service: CommentServiceDep,
) -> None:
    await service.delete(user, comment_id)


async def moderate_comment(
    comment_id: PositiveIntPath,
    data: CommentModerate,
    moderator: ModeratorUser,
    service: CommentServiceDep,
    background_tasks: BackgroundTasks,
    events: EventsDep,
) -> Comment:
    comment = await service.moderate(moderator, comment_id, data)
    background_tasks.add_task(
        events.publish,
        "comment.moderated",
        {
            "comment_id": comment.id,
            "article_id": comment.article_id,
            "status": comment.status.value,
        },
    )
    return comment
