from models import Article, ArticleStatus, User, UserRole


def can_view_draft(article: Article, viewer: User | None) -> bool:
    if article.status == ArticleStatus.published:
        return True
    if viewer is None:
        return False
    if viewer.role in (UserRole.moderator, UserRole.admin):
        return True
    return viewer.id == article.author_id


def can_manage_article(article: Article, user: User) -> bool:
    if user.role in (UserRole.moderator, UserRole.admin):
        return True
    return user.id == article.author_id


def can_moderate(user: User) -> bool:
    return user.role in (UserRole.moderator, UserRole.admin)
