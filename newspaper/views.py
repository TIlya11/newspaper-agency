from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import ProtectedError
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import reverse_lazy
from django.utils.http import urlencode
from django.views import generic
from django.views.decorators.http import require_POST

from newspaper.forms import (
    NewspaperForm,
    NewspaperSearchForm,
    RedactorCreationForm,
    RedactorExperienceUpdateForm,
    RedactorSearchForm,
    TopicSearchForm,
)
from newspaper.models import Newspaper, Redactor, Topic


class SearchMixin:
    """
    Adds case-insensitive search to a ListView.

    The query is read from the GET parameter named `search_field`
    and matched against `search_field` of the model (icontains).
    """

    search_form_class = None
    search_field = None

    def get_search_value(self):
        form = self.search_form_class(self.request.GET)
        if form.is_valid():
            return form.cleaned_data[self.search_field]
        return ""

    def get_queryset(self):
        queryset = super().get_queryset()
        value = self.get_search_value()
        if value:
            queryset = queryset.filter(
                **{f"{self.search_field}__icontains": value}
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        value = self.get_search_value()
        context["search_form"] = self.search_form_class(
            initial={self.search_field: value}
        )
        context["query_string"] = (
            urlencode({self.search_field: value}) if value else ""
        )
        return context


class RedactorOwnerOrStaffMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        redactor = self.get_object()
        return self.request.user == redactor or self.request.user.is_staff


@login_required
def index(request):
    num_redactors = Redactor.objects.count()
    num_newspapers = Newspaper.objects.count()
    num_topics = Topic.objects.count()

    num_visits = request.session.get("num_visits", 0) + 1
    request.session["num_visits"] = num_visits

    context = {
        "num_redactors": num_redactors,
        "num_newspapers": num_newspapers,
        "num_topics": num_topics,
        "num_visits": num_visits,
    }

    return render(request, "newspaper/index.html", context=context)


class TopicListView(LoginRequiredMixin, SearchMixin, generic.ListView):
    model = Topic
    search_form_class = TopicSearchForm
    search_field = "name"
    context_object_name = "topic_list"
    template_name = "newspaper/topic_list.html"
    paginate_by = 5


class TopicCreateView(LoginRequiredMixin, generic.CreateView):
    model = Topic
    fields = "__all__"
    success_url = reverse_lazy("newspaper:topic-list")


class TopicUpdateView(LoginRequiredMixin, generic.UpdateView):
    model = Topic
    fields = "__all__"
    success_url = reverse_lazy("newspaper:topic-list")


class TopicDeleteView(LoginRequiredMixin, generic.DeleteView):
    model = Topic
    success_url = reverse_lazy("newspaper:topic-list")

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                "Cannot delete this topic because it has assigned newspapers.",
            )
            return HttpResponseRedirect(self.get_success_url())


class NewspaperListView(LoginRequiredMixin, SearchMixin, generic.ListView):
    model = Newspaper
    paginate_by = 5
    queryset = Newspaper.objects.select_related("topic").order_by(
        "-published_date", "title", "id"
    )
    search_form_class = NewspaperSearchForm
    search_field = "title"


class NewspaperDetailView(LoginRequiredMixin, generic.DetailView):
    model = Newspaper


class NewspaperCreateView(LoginRequiredMixin, generic.CreateView):
    model = Newspaper
    form_class = NewspaperForm
    success_url = reverse_lazy("newspaper:newspaper-list")


class NewspaperUpdateView(LoginRequiredMixin, generic.UpdateView):
    model = Newspaper
    form_class = NewspaperForm
    success_url = reverse_lazy("newspaper:newspaper-list")


class NewspaperDeleteView(LoginRequiredMixin, generic.DeleteView):
    model = Newspaper
    success_url = reverse_lazy("newspaper:newspaper-list")


class RedactorListView(LoginRequiredMixin, SearchMixin, generic.ListView):
    model = Redactor
    paginate_by = 5
    queryset = Redactor.objects.order_by("username")
    search_form_class = RedactorSearchForm
    search_field = "username"


class RedactorDetailView(LoginRequiredMixin, generic.DetailView):
    model = Redactor
    queryset = Redactor.objects.all().prefetch_related("newspapers__topic")


class RedactorCreateView(LoginRequiredMixin, generic.CreateView):
    model = Redactor
    form_class = RedactorCreationForm


class RedactorExperienceUpdateView(
    RedactorOwnerOrStaffMixin,
    generic.UpdateView
):
    model = Redactor
    form_class = RedactorExperienceUpdateForm
    success_url = reverse_lazy("newspaper:redactor-list")


class RedactorDeleteView(RedactorOwnerOrStaffMixin, generic.DeleteView):
    model = Redactor
    success_url = reverse_lazy("newspaper:redactor-list")


@login_required
@require_POST
def toggle_assign_to_newspaper(request, pk):
    redactor = request.user
    newspaper = get_object_or_404(Newspaper, pk=pk)
    if newspaper in redactor.newspapers.all():
        redactor.newspapers.remove(newspaper)
    else:
        redactor.newspapers.add(newspaper)
    return HttpResponseRedirect(
        reverse_lazy("newspaper:newspaper-detail", args=[pk])
    )
