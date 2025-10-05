"""
自定义登录视图
"""
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.cache import never_cache
from django.utils.decorators import method_decorator
from django.views import View
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.conf import settings


@csrf_protect
@never_cache
def custom_login(request):
    """
    自定义登录页面
    """
    if request.user.is_authenticated:
        return redirect(settings.LOGIN_REDIRECT_URL)
    
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                messages.success(request, f'欢迎回来，{user.username}！')
                
                # 重定向到目标页面
                next_url = request.POST.get('next') or settings.LOGIN_REDIRECT_URL
                return HttpResponseRedirect(next_url)
            else:
                messages.error(request, '用户名或密码错误，请重试。')
        else:
            messages.error(request, '请检查输入的信息。')
    else:
        form = AuthenticationForm()
    
    context = {
        'form': form,
        'next': request.GET.get('next', ''),
    }
    
    return render(request, 'admin/login.html', context)


@csrf_protect
@never_cache
def custom_logout(request):
    """
    自定义登出页面
    """
    if request.user.is_authenticated:
        username = request.user.username
        logout(request)
        messages.success(request, f'再见，{username}！您已成功登出。')
    
    return redirect(settings.LOGOUT_REDIRECT_URL)


class CustomLoginView(View):
    """
    自定义登录视图类
    """
    
    @method_decorator(csrf_protect)
    @method_decorator(never_cache)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def get(self, request):
        if request.user.is_authenticated:
            return redirect(settings.LOGIN_REDIRECT_URL)
        
        form = AuthenticationForm()
        context = {
            'form': form,
            'next': request.GET.get('next', ''),
        }
        return render(request, 'admin/login.html', context)
    
    def post(self, request):
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                messages.success(request, f'欢迎回来，{user.username}！')
                
                # 重定向到目标页面
                next_url = request.POST.get('next') or settings.LOGIN_REDIRECT_URL
                return HttpResponseRedirect(next_url)
            else:
                messages.error(request, '用户名或密码错误，请重试。')
        else:
            messages.error(request, '请检查输入的信息。')
        
        context = {
            'form': form,
            'next': request.POST.get('next', ''),
        }
        return render(request, 'admin/login.html', context)


def login_success(request):
    """
    登录成功页面
    """
    return render(request, 'admin/login_success.html', {
        'user': request.user,
        'redirect_url': settings.LOGIN_REDIRECT_URL
    })


def login_required_message(request):
    """
    需要登录提示页面
    """
    return render(request, 'admin/login_required.html', {
        'login_url': settings.LOGIN_URL,
        'next': request.GET.get('next', '')
    })
