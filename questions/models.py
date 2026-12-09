from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector, SearchQuery, SearchRank
from django.contrib.auth import get_user_model
from datetime import timedelta
from django.utils import timezone
from django.db import transaction
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.conf import settings
from django.db import models
from django.urls import reverse

class TagManager(models.Manager):
    def popular(self):
        since = timezone.now() - timedelta(days=90)

        return (
            self.get_queryset()
            .filter(questions__created_at__gte=since)
            .annotate(questions_count=models.Count("questions"))
            .order_by("-questions_count", "name")[:10]
        )
class Tag(models.Model):
    name = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Название",
    )
    objects = TagManager()

    class Meta:
        verbose_name = "Тег"
        verbose_name_plural = "Теги"


    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse(
            "questions:tag",
            kwargs={"tag_name": self.name},
        )



class QuestionManager(models.Manager):
    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .select_related("author", "author__profile")
            .prefetch_related("tags")
        )


    def newest(self):
        return self.get_queryset().order_by(
            "-created_at", "-id"
        )

    def hot(self):
        return self.get_queryset().order_by(
            "-rating", "-created_at", "-id"
        )

    def by_tag(self, tag_name):
        return (
            self.get_queryset()
            .filter(tags__name=tag_name)
            .order_by("-rating", "-created_at", "-id")
        )
    def search(self, text):
        vector = SearchVector("title", "text", config="simple")
        query = SearchQuery(text, config="simple")

        return (
            self.get_queryset()
            .annotate(search_vector=vector)
            .filter(search_vector=query)
            .annotate(rank=SearchRank(vector, query))
            .order_by("-rank", "-id")
        )


class Question(models.Model):
    title = models.CharField(
        max_length=200,
        verbose_name="Заголовок",
    )
    text = models.TextField(
        verbose_name="Текст вопроса",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="questions",
        verbose_name="Автор",
    )
    tags = models.ManyToManyField(
        Tag,
        related_name="questions",
        blank=True,
        verbose_name="Теги",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name="Дата создания",
    )
    rating = models.IntegerField(
        default=0,
        verbose_name="Рейтинг",
    )
    answers_count = models.PositiveIntegerField(
        default=0,
        verbose_name="Количество ответов",
    )

    objects = QuestionManager()

    class Meta:
        verbose_name = "Вопрос"
        verbose_name_plural = "Вопросы"
        indexes = [
            models.Index(
                fields=["-rating", "-created_at"],
                name="question_hot_idx",
            ),
            GinIndex(
                SearchVector("title", "text", config="simple"),
                name="question_search_idx",
            ),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse(
            "questions:question",
            kwargs={"question_id": self.pk},
        )
    @classmethod
    def update_answers_count(cls, question_id, delta, using=None):
        cls.objects.using(using).filter(
            pk=question_id
        ).update(
            answers_count=models.F("answers_count") + delta
        )


class AnswerManager(models.Manager):
    def for_question(self, question):
        return (
            self.get_queryset()
            .filter(question=question)
            .select_related("author", "author__profile")
            .order_by("-rating", "-created_at", "-id")
        )

    def page_for_answer(self, answer, per_page):
        position = (
            self.for_question(answer.question_id)
            .filter(
                models.Q(rating__gt=answer.rating)
                | models.Q(
                    rating=answer.rating,
                    created_at__gt=answer.created_at,
                )
                | models.Q(
                    rating=answer.rating,
                    created_at=answer.created_at,
                    pk__gte=answer.pk,
                )
            )
            .count()
        )

        return (position - 1) // per_page + 1
    @transaction.atomic
    def set_correct(self, answer, is_correct):
        Question._base_manager.select_for_update().get(
            pk=answer.question_id
        )

        answer = self.get(
            pk=answer.pk,
            question_id=answer.question_id,
        )

        if is_correct:
            self.filter(
                question_id=answer.question_id,
                is_correct=True,
            ).exclude(
                pk=answer.pk
            ).update(
                is_correct=False
            )

        answer.is_correct = is_correct
        answer.save(update_fields=["is_correct"])

        return answer

class Answer(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="answers",
        verbose_name="Вопрос",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="answers",
        verbose_name="Автор",
    )
    text = models.TextField(
        verbose_name="Текст ответа",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name="Дата создания",
    )
    rating = models.IntegerField(
        default=0,
        verbose_name="Рейтинг",
    )
    is_correct = models.BooleanField(
        default=False,
        verbose_name="Правильный ответ",
    )
    objects = AnswerManager()
    class Meta:
        verbose_name = "Ответ"
        verbose_name_plural = "Ответы"

        constraints = [
            models.UniqueConstraint(
                fields=["question"],
                condition=models.Q(is_correct=True),
                name="unique_correct_answer_per_question",
            ),
        ]

    def __str__(self):
        return f"Ответ №{self.pk} к вопросу №{self.question_id}"


@receiver(post_save, sender=Answer)
def increase_answers_count(sender, instance, created, raw, using, **kwargs):
    if created and not raw:
        Question.update_answers_count(
            instance.question_id,
            delta=1,
            using=using,
        )


@receiver(post_delete, sender=Answer)
def decrease_answers_count(sender, instance, using, **kwargs):
    Question.update_answers_count(
        instance.question_id,
        delta=-1,
        using=using,
    )

class VoteManager(models.Manager):
    def __init__(self, target_field):
        super().__init__()
        self.target_field = target_field

    def add_vote_state(self, objects, user):
        objects = list(objects)

        for obj in objects:
            obj.user_vote = None

        if not user.is_authenticated or not objects:
            return objects

        object_ids = [obj.pk for obj in objects]

        votes = dict(
            self.filter(
                user=user,
                **{f"{self.target_field}_id__in": object_ids},
            ).values_list(
                f"{self.target_field}_id",
                "value",
            )
        )

        for obj in objects:
            obj.user_vote = votes.get(obj.pk)

        return objects
    @transaction.atomic
    def set_vote(self, target, user, value):
        if value not in (-1, 0, 1):
            raise ValueError("Invalid vote value.")

        target_model = type(target)

        target = (
            target_model._base_manager
            .select_for_update()
            .get(pk=target.pk)
        )

        lookup = {
            "user": user,
            f"{self.target_field}_id": target.pk,
        }

        vote = self.filter(**lookup).first()
        old_value = vote.value if vote is not None else 0

        if value == 0:
            if vote is not None:
                vote.delete()

        elif vote is None:
            self.create(**lookup, value=value)

        elif old_value != value:
            vote.value = value
            vote.save(update_fields=["value"])

        delta = value - old_value

        if delta:
            target_model._base_manager.filter(
                pk=target.pk
            ).update(
                rating=models.F("rating") + delta
            )

        return target.rating + delta
class QuestionLike(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="question_likes",
        verbose_name="Пользователь",
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="likes",
        verbose_name="Вопрос",
    )
    value = models.SmallIntegerField(
        choices=[
            (1, "Лайк"),
            (-1, "Дизлайк"),
        ],
        verbose_name="Оценка",
    )

    objects = VoteManager("question")
    class Meta:
        verbose_name = "Оценка вопроса"
        verbose_name_plural = "Оценки вопросов"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "question"],
                name="unique_question_like",
            ),
            models.CheckConstraint(
                condition=models.Q(value__in=[-1, 1]),
                name="valid_question_like_value",
            ),
        ]

    def __str__(self):
        return f"{self.user_id}: {self.question_id} ({self.value})"


class AnswerLike(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="answer_likes",
        verbose_name="Пользователь",
    )
    answer = models.ForeignKey(
        Answer,
        on_delete=models.CASCADE,
        related_name="likes",
        verbose_name="Ответ",
    )
    value = models.SmallIntegerField(
        choices=[
            (1, "Лайк"),
            (-1, "Дизлайк"),
        ],
        verbose_name="Оценка",
    )
    objects = VoteManager("answer")
    class Meta:
        verbose_name = "Оценка ответа"
        verbose_name_plural = "Оценки ответов"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "answer"],
                name="unique_answer_like",
            ),
            models.CheckConstraint(
                condition=models.Q(value__in=[-1, 1]),
                name="valid_answer_like_value",
            ),
        ]

    def __str__(self):
        return f"{self.user_id}: {self.answer_id} ({self.value})"

def best_members():
    since = timezone.now() - timedelta(days=7)
    ratings = {}

    for model in (Question, Answer):
        authors = (
            model.objects.filter(created_at__gte=since)
            .values("author_id")
            .annotate(best_rating=models.Max("rating"))
            .order_by("-best_rating", "author_id")[:10]
        )

        for author in authors:
            user_id = author["author_id"]
            rating = author["best_rating"]

            if user_id not in ratings or rating > ratings[user_id]:
                ratings[user_id] = rating

    top_members = sorted(
        ratings.items(),
        key=lambda item: (-item[1], item[0]),
    )[:10]

    users = get_user_model().objects.in_bulk(
        [user_id for user_id, rating in top_members]
    )

    return [
        {
            "id": user_id,
            "name": users[user_id].first_name or users[user_id].username,
            "rating": rating,
        }
        for user_id, rating in top_members
        if user_id in users
    ]