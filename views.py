from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Sum
from django.utils import timezone
from datetime import timedelta

from .forms import ExpenseForm, BudgetForm
from .models import Expense, Budget


# LOGIN
def login_view(request):

    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            login(request, user)

            return redirect("dashboard")

        else:

            messages.error(
                request,
                "Invalid username or password"
            )

    return render(
        request,
        "expenses/login.html"
    )


# SIGNUP
def signup_view(request):

    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")

        if User.objects.filter(
            username=username
        ).exists():

            messages.error(
                request,
                "Username already exists"
            )

        else:

            User.objects.create_user(
                username=username,
                password=password
            )

            messages.success(
                request,
                "Account created successfully"
            )

            return redirect("login")

    return render(
        request,
        "expenses/signup.html"
    )


# LOGOUT
def logout_view(request):

    logout(request)

    return redirect("login")


# DASHBOARD
def dashboard(request):

    # --------------------------------
    # GET USER EXPENSES
    # --------------------------------

    expenses = Expense.objects.filter(
        user=request.user
    ).order_by("-date")


    # --------------------------------
    # SEARCH
    # --------------------------------

    search_query = request.GET.get(
        "search",
        ""
    ).strip()

    if search_query:

        expenses = expenses.filter(
            description__icontains=search_query
        )


    # --------------------------------
    # CATEGORY FILTER
    # --------------------------------

    category_filter = request.GET.get(
        "category",
        ""
    ).strip()

    if category_filter:

        expenses = expenses.filter(
            category__iexact=category_filter
        )


    # --------------------------------
    # DATE FILTER
    # --------------------------------

    today = timezone.localdate()

    filter_type = request.GET.get(
        "filter",
        "all"
    )


    if filter_type == "today":

        expenses = expenses.filter(
            date=today
        )


    elif filter_type == "week":

        start_date = today - timedelta(
            days=today.weekday()
        )

        expenses = expenses.filter(
            date__range=[
                start_date,
                today
            ]
        )


    elif filter_type == "month":

        expenses = expenses.filter(
            date__year=today.year,
            date__month=today.month
        )


    # --------------------------------
    # TOTAL EXPENSE
    # --------------------------------

    total_expense = expenses.aggregate(
        total=Sum("amount")
    )["total"] or 0


    # --------------------------------
    # CATEGORY DATA
    # --------------------------------

    category_data = {}

    for expense in expenses:

        category = expense.category

        if category in category_data:

            category_data[category] += float(
                expense.amount
            )

        else:

            category_data[category] = float(
                expense.amount
            )


    # --------------------------------
    # TODAY EXPENSE
    # --------------------------------

    today_expense = Expense.objects.filter(
        user=request.user,
        date=today
    ).aggregate(
        total=Sum("amount")
    )["total"] or 0


    # --------------------------------
    # MONTH EXPENSE
    # --------------------------------

    month_expense = Expense.objects.filter(
        user=request.user,
        date__year=today.year,
        date__month=today.month
    ).aggregate(
        total=Sum("amount")
    )["total"] or 0


    # --------------------------------
    # BUDGET
    # --------------------------------

    budget = Budget.objects.filter(
        user=request.user
    ).first()


    if budget:

        budget_amount = float(
            budget.amount
        )

    else:

        budget_amount = 0


    monthly_spent = float(
        month_expense
    )


    remaining_budget = (
        budget_amount - monthly_spent
    )


    # --------------------------------
    # BUDGET PERCENTAGE
    # --------------------------------

    if budget_amount > 0:

        budget_percentage = (
            monthly_spent /
            budget_amount
        ) * 100

    else:

        budget_percentage = 0


    # --------------------------------
    # BUDGET STATUS
    # --------------------------------

    if budget_percentage >= 100:

        budget_status = (
            "🚨 Budget Exceeded!"
        )

    elif budget_percentage >= 80:

        budget_status = (
            "⚠️ Warning: You are close "
            "to your budget!"
        )

    else:

        budget_status = (
            "✅ You are within your budget."
        )


    # --------------------------------
    # SMART SPENDING INSIGHT
    # --------------------------------

    if category_data:

        highest_category = max(
            category_data,
            key=category_data.get
        )

        highest_amount = (
            category_data[
                highest_category
            ]
        )

        smart_suggestion = (
            f"You spend the most on "
            f"{highest_category}: "
            f"₹{highest_amount:.2f}"
        )

    else:

        smart_suggestion = (
            "Add expenses to get "
            "smart spending insights."
        )


    # --------------------------------
    # DASHBOARD DATA
    # --------------------------------

    context = {

        "expenses": expenses,

        "total_expense": total_expense,

        "today_expense": today_expense,

        "month_expense": month_expense,

        "category_data": category_data,

        "budget_amount": budget_amount,

        "remaining_budget": remaining_budget,

        "budget_percentage": budget_percentage,

        "budget_status": budget_status,

        "smart_suggestion": smart_suggestion,

        "search_query": search_query,

        "category_filter": category_filter,

        "filter_type": filter_type,
    }


    return render(
        request,
        "expenses/dashboard.html",
        context
    )


# ADD EXPENSE
def add_expense(request):

    if request.method == "POST":

        form = ExpenseForm(
            request.POST
        )

        if form.is_valid():

            expense = form.save(
                commit=False
            )

            expense.user = request.user

            description = (
                expense.description.lower()
            )


            # FOOD
            if any(word in description for word in [
                "pizza",
                "burger",
                "food",
                "restaurant",
                "swiggy",
                "zomato",
                "hotel"
            ]):

                expense.category = "Food"


            # TRAVEL
            elif any(word in description for word in [
                "uber",
                "ola",
                "bus",
                "train",
                "flight",
                "travel",
                "auto"
            ]):

                expense.category = "Travel"


            # SHOPPING
            elif any(word in description for word in [
                "amazon",
                "shopping",
                "clothes",
                "dress",
                "mall"
            ]):

                expense.category = "Shopping"


            # ENTERTAINMENT
            elif any(word in description for word in [
                "movie",
                "netflix",
                "game",
                "cinema",
                "entertainment"
            ]):

                expense.category = "Entertainment"


            # BILLS
            elif any(word in description for word in [
                "electricity",
                "recharge",
                "internet",
                "bill",
                "water"
            ]):

                expense.category = "Bills"


            # OTHER
            else:

                expense.category = "Other"


            expense.save()

            return redirect(
                "dashboard"
            )


    else:

        form = ExpenseForm()


    return render(
        request,
        "expenses/add_expense.html",
        {
            "form": form
        }
    )


# EDIT EXPENSE
def edit_expense(request, id):

    expense = Expense.objects.get(
        id=id,
        user=request.user
    )


    if request.method == "POST":

        form = ExpenseForm(
            request.POST,
            instance=expense
        )


        if form.is_valid():

            updated_expense = form.save(
                commit=False
            )

            updated_expense.user = (
                request.user
            )

            updated_expense.save()

            return redirect(
                "dashboard"
            )


    else:

        form = ExpenseForm(
            instance=expense
        )


    return render(
        request,
        "expenses/edit_expense.html",
        {
            "form": form
        }
    )


# DELETE EXPENSE
def delete_expense(request, id):

    expense = Expense.objects.get(
        id=id,
        user=request.user
    )


    if request.method == "POST":

        expense.delete()

        return redirect(
            "dashboard"
        )


    return render(
        request,
        "expenses/delete_expense.html",
        {
            "expense": expense
        }
    )


# SET BUDGET
def set_budget(request):

    if request.method == "POST":

        form = BudgetForm(
            request.POST
        )


        if form.is_valid():

            budget = form.save(
                commit=False
            )

            budget.user = request.user

            today = timezone.localdate()

            budget.month = today.month

            budget.year = today.year


            Budget.objects.update_or_create(

                user=request.user,

                defaults={
                    "amount": budget.amount,
                    "month": budget.month,
                    "year": budget.year,
                }
            )


            return redirect(
                "dashboard"
            )


    else:

        form = BudgetForm()


    return render(
        request,
        "expenses/set_budget.html",
        {
            "form": form
        }
    )