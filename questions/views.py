from django.template.loader import render_to_string
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.csrf import csrf_failure as default_csrf_failure

from core.pagination import paginate

from .forms import AnswerForm, AnswerLikeForm, CorrectAnswerForm, QuestionForm, QuestionLikeForm
from .models import Answer, AnswerLike, Question, QuestionLike, Tag
from .tasks import notify_new_answer, send_new_answer_email
from .centrifugo import get_connection_token

QUESTIONS_PER_PAGE = 20
ANSWERS_PER_PAGE = 30



def index(request):
    page_obj = paginate(Question.objects.newest(), request,  per_page=QUESTIONS_PER_PAGE)

    return render(request, "questions/index.html", {
        "questions": QuestionLike.objects.add_vote_state(
            page_obj.object_list,
            request.user,
        ),
        "page_obj": page_obj,
    })


def hot(request):
    page_obj = paginate(Question.objects.hot(), request,  per_page=QUESTIONS_PER_PAGE)

    return render(request, "questions/hot.html", {
        "questions": QuestionLike.objects.add_vote_state(
            page_obj.object_list,
            request.user,
        ),
        "page_obj": page_obj,
    })


def tag(request, tag_name):
    tag_obj = get_object_or_404(Tag, name=tag_name)

    page_obj = paginate(
        Question.objects.by_tag(tag_obj.name),
        request,
        per_page=QUESTIONS_PER_PAGE,
    )

    return render(request, "questions/tag.html", {
        "questions": QuestionLike.objects.add_vote_state(
            page_obj.object_list,
            request.user,
        ),
        "page_obj": page_obj,
        "tag_name": tag_obj.name,
    })


def question(request, question_id):
    question_obj = get_object_or_404(
        Question,
        pk=question_id,
    )

    if request.method == "POST" and not request.user.is_authenticated:
        return redirect_to_login(
            request.get_full_path(),
            login_url="core:login",
        )

    answer_form = AnswerForm(
        request.POST if request.method == "POST" else None,
        question=question_obj,
        author=request.user,
    )

    if request.method == "POST" and answer_form.is_valid():
        answer = answer_form.save()

        transaction.on_commit(
            lambda: notify_new_answer.delay(question_obj.pk, answer.pk)
        )

        transaction.on_commit(
            lambda: send_new_answer_email.delay(answer.pk)
        )

        page_number = Answer.objects.page_for_answer(
            answer,
            per_page=ANSWERS_PER_PAGE,
        )

        return redirect(
            f"{question_obj.get_absolute_url()}"
            f"?page={page_number}#answer-{answer.pk}"
        )

    page_obj = paginate(
        Answer.objects.for_question(question_obj),
        request,
        per_page=ANSWERS_PER_PAGE,
    )

    answers = AnswerLike.objects.add_vote_state(
        page_obj.object_list,
        request.user,
    )

    if request.method == "GET" and request.GET.get("answers_only") == "1":
        html = render_to_string(
            "questions/includes/answers_list.html",
            {
                "question": question_obj,
                "answers": answers,
                "page_obj": page_obj,
            },
            request=request,
        )

        new_answer_html = ""

        try:
            answer_id = int(request.GET.get("answer_id", ""))
        except ValueError:
            answer_id = None

        if (
            page_obj.number == 1
            and answer_id
            and not any(answer.pk == answer_id for answer in answers)
        ):
            new_answer = Answer.objects.for_question(
                question_obj
            ).filter(pk=answer_id).first()

            if new_answer is not None:
                AnswerLike.objects.add_vote_state(
                    [new_answer],
                    request.user,
                )

                new_answer_html = render_to_string(
                    "questions/includes/answer_card.html",
                    {
                        "question": question_obj,
                        "answer": new_answer,
                    },
                    request=request,
                )

        return JsonResponse({
            "html": html,
            "answers_count": question_obj.answers_count,
            "new_answer_html": new_answer_html,
        })

    QuestionLike.objects.add_vote_state(
        [question_obj],
        request.user,
    )

    return render(request, "questions/question.html", {
        "question": question_obj,
        "answers": answers,
        "page_obj": page_obj,
        "answer_form": answer_form,
        "centrifugo_token": get_connection_token(request.user),
        "centrifugo_ws_url": settings.CENTRIFUGO_WS_URL,
    })


@login_required(login_url="core:login")
def ask(request):
    form = QuestionForm(
        request.POST if request.method == "POST" else None,
        author=request.user,
    )

    if request.method == "POST" and form.is_valid():
        question = form.save()
        return redirect(question.get_absolute_url())

    return render(request, "questions/ask.html", {
        "form": form,
    })


def vote_question(request, question_id):
    if request.method != "POST":
        return JsonResponse(
            {"error": "Only POST requests are allowed."},
            status=405,
            headers={"Allow": "POST"},
        )

    if not request.user.is_authenticated:
        return JsonResponse(
            {"error": "Log in to vote."},
            status=401,
        )

    try:
        question_obj = Question.objects.get(pk=question_id)
    except Question.DoesNotExist:
        return JsonResponse(
            {"error": "Question not found."},
            status=404,
        )

    form = QuestionLikeForm(
        request.POST,
        user=request.user,
        question=question_obj,
    )

    if not form.is_valid():
        return JsonResponse(
            {"errors": form.errors.get_json_data()},
            status=400,
        )

    try:
        rating = form.save()
    except IntegrityError:
        return JsonResponse(
            {"error": "Failed to save vote. Try again."},
            status=409,
        )

    return JsonResponse({
        "rating": rating,
        "user_vote": form.cleaned_data["value"],
    })


def vote_answer(request, answer_id):
    if request.method != "POST":
        return JsonResponse(
            {"error": "Only POST requests are allowed."},
            status=405,
            headers={"Allow": "POST"},
        )

    if not request.user.is_authenticated:
        return JsonResponse(
            {"error": "Log in to vote."},
            status=401,
        )

    try:
        answer_obj = Answer.objects.get(pk=answer_id)
    except Answer.DoesNotExist:
        return JsonResponse(
            {"error": "Answer not found."},
            status=404,
        )

    form = AnswerLikeForm(
        request.POST,
        user=request.user,
        answer=answer_obj,
    )

    if not form.is_valid():
        return JsonResponse(
            {"errors": form.errors.get_json_data()},
            status=400,
        )

    try:
        rating = form.save()
    except IntegrityError:
        return JsonResponse(
            {"error": "Failed to save vote. Try again."},
            status=409,
        )

    return JsonResponse({
        "rating": rating,
        "user_vote": form.cleaned_data["value"],
    })


def set_correct_answer(request, answer_id):
    if request.method != "POST":
        return JsonResponse(
            {"error": "Only POST requests are allowed."},
            status=405,
            headers={"Allow": "POST"},
        )

    if not request.user.is_authenticated:
        return JsonResponse(
            {"error": "Log in to mark correct answers."},
            status=401,
        )

    try:
        answer_obj = Answer.objects.select_related(
            "question"
        ).get(pk=answer_id)
    except Answer.DoesNotExist:
        return JsonResponse(
            {"error": "Answer not found."},
            status=404,
        )

    if answer_obj.question.author_id != request.user.pk:
        return JsonResponse(
            {
                "error": (
                    "Only the question author "
                    "can mark correct answers."
                )
            },
            status=403,
        )

    form = CorrectAnswerForm(
        request.POST,
        user=request.user,
        answer=answer_obj,
    )

    if not form.is_valid():
        return JsonResponse(
            {"errors": form.errors.get_json_data()},
            status=400,
        )

    answer = form.save()

    return JsonResponse({
        "answer_id": answer.pk,
        "is_correct": answer.is_correct,
    })

def search(request):
    query = request.GET.get("q", "").strip()

    if not query:
        return JsonResponse({"results": []})

    questions = Question.objects.search(query)[:10]

    return JsonResponse({
        "results": [
            {
                "id": question.pk,
                "title": question.title,
                "url": question.get_absolute_url(),
            }
            for question in questions
        ],
    })
def csrf_failure(request, reason=""):
    ajax_views = {
        "questions:vote_question",
        "questions:vote_answer",
        "questions:set_correct_answer",
    }

    resolver_match = getattr(
        request,
        "resolver_match",
        None,
    )

    if resolver_match and resolver_match.view_name in ajax_views:
        return JsonResponse(
            {
                "error": (
                    "CSRF verification failed. "
                    "Refresh the page and try again."
                )
            },
            status=403,
        )

    return default_csrf_failure(
        request,
        reason=reason,
    )
