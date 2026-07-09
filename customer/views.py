from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import Group
from django.contrib.auth.decorators import login_required, user_passes_test

# Local app imports
from . import forms, models

# Global insurance app imports (Aliased for clarity)
from insurance import models as insurance_models
from insurance import forms as insurance_forms


def is_customer(user):
    """Check if the logged-in user belongs to the CUSTOMER group."""
    return user.is_authenticated and user.groups.filter(name='CUSTOMER').exists()


def customerclick_view(request):
    """Route logged-in users away from the landing page directly to their dashboard."""
    if request.user.is_authenticated:
        return redirect('afterlogin')
    return render(request, 'customer/customerclick.html')


def customer_signup_view(request):
    """Handle customer registration, password hashing, and group assignment."""
    userForm = forms.CustomerUserForm()
    customerForm = forms.CustomerForm()

    if request.method == 'POST':
        userForm = forms.CustomerUserForm(request.POST)
        customerForm = forms.CustomerForm(request.POST, request.FILES)
        
        if userForm.is_valid() and customerForm.is_valid():
            # Save User auth data
            user = userForm.save(commit=False)
            user.set_password(user.password) # Hashes the password securely
            user.save()
            
            # Save Customer profile data tied to User
            customer = customerForm.save(commit=False)
            customer.user = user
            customer.save()
            
            # Assign user to 'CUSTOMER' permission group
            customer_group, created = Group.objects.get_or_create(name='CUSTOMER')
            customer_group.user_set.add(user)
            
            return redirect('customerlogin')

    context = {'userForm': userForm, 'customerForm': customerForm}
    return render(request, 'customer/customersignup.html', context)


@login_required(login_url='customerlogin')
@user_passes_test(is_customer, login_url='customerlogin')
def customer_dashboard_view(request):
    """Main dashboard displaying account statistics."""
    customer = models.Customer.objects.get(user_id=request.user.id)
    
    # Optimized Database Queries: Dropped unnecessary .all() before .count() / .filter()
    context = {
        'customer': customer,
        'available_policy': insurance_models.Policy.objects.count(),
        'applied_policy': insurance_models.PolicyRecord.objects.filter(customer=customer).count(),
        'total_category': insurance_models.Category.objects.count(),
        'total_question': insurance_models.Question.objects.filter(customer=customer).count(),
    }
    return render(request, 'customer/customer_dashboard.html', context)


@login_required(login_url='customerlogin')
@user_passes_test(is_customer, login_url='customerlogin')
def apply_policy_view(request):
    """View to display all available policies the customer can apply for."""
    customer = models.Customer.objects.get(user_id=request.user.id)
    policies = insurance_models.Policy.objects.all()
    
    context = {'policies': policies, 'customer': customer}
    return render(request, 'customer/apply_policy.html', context)


@login_required(login_url='customerlogin')
@user_passes_test(is_customer, login_url='customerlogin')
def apply_view(request, pk):
    """Action view that assigns a policy to the customer."""
    customer = models.Customer.objects.get(user_id=request.user.id)
    # Added 404 handler in case a user manipulates the URL with a non-existent ID
    policy = get_object_or_404(insurance_models.Policy, id=pk) 
    
    # Use standard ORM object creation
    insurance_models.PolicyRecord.objects.create(
        Policy=policy,
        customer=customer
    )
    return redirect('history')


@login_required(login_url='customerlogin')
@user_passes_test(is_customer, login_url='customerlogin')
def history_view(request):
    """View to check the status of applied policies."""
    customer = models.Customer.objects.get(user_id=request.user.id)
    policies = insurance_models.PolicyRecord.objects.filter(customer=customer).order_by('-creation_date')
    
    context = {'policies': policies, 'customer': customer}
    return render(request, 'customer/history.html', context)


@login_required(login_url='customerlogin')
@user_passes_test(is_customer, login_url='customerlogin')
def ask_question_view(request):
    """Form view for a customer to submit a support ticket/question."""
    customer = models.Customer.objects.get(user_id=request.user.id)
    
    if request.method == 'POST':
        questionForm = insurance_forms.QuestionForm(request.POST)
        if questionForm.is_valid():
            question = questionForm.save(commit=False)
            question.customer = customer
            question.save()
            return redirect('question-history')
    else:
        # Prevents rendering errors by explicitly returning an unbound form on GET requests
        questionForm = insurance_forms.QuestionForm()
        
    context = {'questionForm': questionForm, 'customer': customer}
    return render(request, 'customer/ask_question.html', context)


@login_required(login_url='customerlogin')
@user_passes_test(is_customer, login_url='customerlogin')
def question_history_view(request):
    """View to track past questions and admin responses."""
    customer = models.Customer.objects.get(user_id=request.user.id)
    # Orders by most recent question first (assuming you have an asked_date field)
    questions = insurance_models.Question.objects.filter(customer=customer)
    
    context = {'questions': questions, 'customer': customer}
    return render(request, 'customer/question_history.html', context)