from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CommentForm, EditProfileForm, PostForm
from .models import Category, Comment, Post

User = get_user_model()

PAGE_SIZE = 10


# Test 1 - test_unpublished (если есть фильтр снятия публикации)
def get_published_posts():
    """Опубликованные посты с прошедшей датой и живой категорией."""
# Test 5 - test_future_posts (отложенные посты не видны на главной)
    return Post.objects.filter(
        is_published=True,
        pub_date__lte=timezone.now(),
        category__is_published=True,
    )
# Test 1, 5


def paginate(request, queryset, per_page=PAGE_SIZE):
    """Разбивает queryset на страницы по `per_page` элементов."""
    paginator = Paginator(queryset, per_page)
    return paginator.get_page(request.GET.get('page'))

# Test 6 - test_pagination (пагинация по 10, от новых к старым)
def index(request):
    """Главная страница: по 10 последних постов на страницу."""
    posts = (
        get_published_posts()
        .select_related('category', 'location', 'author')
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date')
    )
    return render(
        request,
        'blog/index.html',
        {'page_obj': paginate(request, posts)},
    )
# Test 6

# Test 15 - test_post (правила доступа к посту)
def post_detail(request, id):
    """Страница отдельной публикации.

    404, если пост скрыт / дата в будущем / категория скрыта,
    кроме случая, когда зритель — автор поста.
    """
    post = get_object_or_404(
        Post.objects
        .select_related('category', 'location', 'author')
        .annotate(comment_count=Count('comments')),
        id=id,
    )
    is_owner = request.user == post.author
    is_published = (
        post.is_published
        and post.pub_date <= timezone.now()
        and post.category is not None
        and post.category.is_published
    )
    if not (is_owner or is_published):
        raise Http404('Пост не найден')
# Test 15

    comments = post.comments.select_related('author')
    form = CommentForm()
    return render(
        request,
        'blog/detail.html',
        {'post': post, 'comments': comments, 'form': form},
    )


def category_posts(request, category_slug):
    """Страница категории с пагинацией."""
# Test 4 - test_unpublished_category (снятая публикация)
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True,
    )
# Test 4
# Test 2 - test_only_own_pubs_in_category (выборка по категории)
# Test 5 - test_future_posts (отложенные посты не видны на главной)
    posts = (
        category.posts.filter(
            is_published=True,
            pub_date__lte=timezone.now(),
        )
# Test 2, 5
        .select_related('location', 'author')
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date')
    )
    return render(
        request,
        'blog/category.html',
        {'category': category, 'page_obj': paginate(request, posts)},
    )


def profile(request, username):
    """Публичная страница пользователя.

    Хозяин видит все свои посты (включая отложенные и скрытые),
    остальные — только опубликованные и прошедшие по дате.
    """
# Test 3 - test_only_own_pubs_in_profile (выборка по пользователю)
# Test 10 - test_profile (профиль или 404)
    author = get_object_or_404(User, username=username)
# Test 10
    is_owner = request.user == author
# Test 1 - test_unpublished (если нет фильтра снятия публикации)
    if is_owner:
        posts = (
            author.posts
            # Test 3
            .select_related('category', 'location')
            .annotate(comment_count=Count('comments'))
            .order_by('-pub_date')
        )
# Test 1
    else:
        posts = (
            author.posts.filter(
                is_published=True,
                pub_date__lte=timezone.now(),
                category__is_published=True,
            )
            .select_related('category', 'location')
            .annotate(comment_count=Count('comments'))
            .order_by('-pub_date')
        )

    return render(
        request,
        'blog/profile.html',
        {
            'profile': author,
            'page_obj': paginate(request, posts),
            'is_owner': is_owner,
        },
    )

# Test 10 - test_profile (редактирование профиля через форму)
@login_required
def edit_profile(request):
    """Редактирование собственного профиля."""
    user = request.user
    form = EditProfileForm(
        request.POST or None,
        instance=user,
    )
    if form.is_valid():
        form.save()
        return redirect('blog:profile', username=user.username)
    return render(
        request,
        'blog/user.html',
        {'form': form, 'user_obj': user},
    )
# Test 10

# Test 15 - test_post (создание, редактирование, удаление постов)
@login_required
def post_create(request):
    """Создание нового поста."""
    form = PostForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect(
            'blog:profile', username=request.user.username,
        )
    return render(request, 'blog/create.html', {'form': form})


@login_required
def post_edit(request, post_id):
    """Редактирование поста. Доступно только автору."""
    post = get_object_or_404(Post, id=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', id=post_id)

    form = PostForm(
        request.POST or None,
        request.FILES or None,
        instance=post,
    )
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', id=post_id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def post_delete(request, post_id):
    """Удаление поста с подтверждающей страницей."""
    post = get_object_or_404(Post, id=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', id=post_id)

    form = PostForm(instance=post)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:index')
    return render(request, 'blog/create.html', {'post': post})
# Test 15

# Test 11 - test_comment_created_at (сохранение комментария)
# Test 12 - test_comment (создание, редактирование, удаление комментариев)
# Test 13 - test_404_on_comment_deleted_post (404 на комментарий под удалённым постом)
@login_required
def add_comment(request, post_id):
    """Добавление комментария к посту."""
    post = get_object_or_404(Post, id=post_id)
# Test 13
    form = CommentForm(request.POST or None)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
    return redirect('blog:post_detail', id=post_id)
# Test 11


@login_required
def edit_comment(request, post_id, comment_id):
    """Редактирование собственного комментария."""
    comment = get_object_or_404(
        Comment, id=comment_id, post_id=post_id,
    )
    if comment.author != request.user:
        return redirect('blog:post_detail', id=post_id)

    form = CommentForm(request.POST or None, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', id=post_id)
    return render(
        request,
        'blog/comment.html',
        {'form': form, 'comment': comment},
    )


@login_required
def delete_comment(request, post_id, comment_id):
    """Удаление собственного комментария с подтверждением."""
    comment = get_object_or_404(
        Comment, id=comment_id, post_id=post_id,
    )
    if comment.author != request.user:
        return redirect('blog:post_detail', id=post_id)

    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
# Test 12

# Test 9 - test_custom_err_handlers (шаблоны для пользователей, view)
def registration(request):
    """Регистрация нового пользователя."""
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect('login')
    return render(request, 'registration/registration_form.html', {'form': form})
# Test 9
