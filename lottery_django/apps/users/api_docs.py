"""
用户API文档
"""
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework import status


# API文档装饰器定义
def user_check_in_doc():
    """用户签入API文档"""
    return swagger_auto_schema(
        operation_summary="用户签入(登录和注册)",
        operation_description="支持用户登录和注册的统一接口",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'tab': openapi.Schema(type=openapi.TYPE_STRING, enum=['login', 'register'], description='操作类型'),
                'username': openapi.Schema(type=openapi.TYPE_STRING, description='用户名'),
                'email': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_EMAIL, description='邮箱'),
                'mobile': openapi.Schema(type=openapi.TYPE_STRING, description='手机号'),
                'password': openapi.Schema(type=openapi.TYPE_STRING, description='密码'),
                'keep': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='是否保持登录状态'),
                'captcha': openapi.Schema(type=openapi.TYPE_STRING, description='验证码'),
                'captchaId': openapi.Schema(type=openapi.TYPE_STRING, description='验证码ID'),
                'registerType': openapi.Schema(type=openapi.TYPE_STRING, enum=['email', 'mobile'], description='注册类型'),
            },
            required=['tab', 'username', 'password']
        ),
        responses={
            200: openapi.Response(
                description="操作成功",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'code': openapi.Schema(type=openapi.TYPE_INTEGER, description='状态码'),
                        'msg': openapi.Schema(type=openapi.TYPE_STRING, description='消息'),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'userInfo': openapi.Schema(type=openapi.TYPE_OBJECT, description='用户信息'),
                                'routePath': openapi.Schema(type=openapi.TYPE_STRING, description='路由路径'),
                                'tokens': openapi.Schema(type=openapi.TYPE_OBJECT, description='认证令牌'),
                            }
                        )
                    }
                )
            ),
            400: openapi.Response(description="请求参数错误"),
        },
        tags=['用户认证']
    )


def user_login_doc():
    """用户登录API文档"""
    return swagger_auto_schema(
        operation_summary="用户登录",
        operation_description="用户登录接口，支持用户名、邮箱、手机号登录",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'username': openapi.Schema(type=openapi.TYPE_STRING, description='用户名/邮箱/手机号'),
                'password': openapi.Schema(type=openapi.TYPE_STRING, description='密码'),
                'keep': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='是否保持登录状态'),
                'captcha': openapi.Schema(type=openapi.TYPE_STRING, description='验证码'),
                'captchaId': openapi.Schema(type=openapi.TYPE_STRING, description='验证码ID'),
                'machine_type': openapi.Schema(type=openapi.TYPE_STRING, description='设备类型'),
            },
            required=['username', 'password']
        ),
        responses={
            200: openapi.Response(description="登录成功"),
            400: openapi.Response(description="登录失败"),
        },
        tags=['用户认证']
    )


def user_register_doc():
    """用户注册API文档"""
    return swagger_auto_schema(
        operation_summary="用户注册",
        operation_description="用户注册接口",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'username': openapi.Schema(type=openapi.TYPE_STRING, description='用户名'),
                'password': openapi.Schema(type=openapi.TYPE_STRING, description='密码'),
                'email': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_EMAIL, description='邮箱'),
                'mobile': openapi.Schema(type=openapi.TYPE_STRING, description='手机号'),
                'captcha': openapi.Schema(type=openapi.TYPE_STRING, description='验证码'),
                'registerType': openapi.Schema(type=openapi.TYPE_STRING, enum=['email', 'mobile'], description='注册类型'),
            },
            required=['username', 'password']
        ),
        responses={
            201: openapi.Response(description="注册成功"),
            400: openapi.Response(description="注册失败"),
        },
        tags=['用户认证']
    )


def user_info_doc():
    """用户信息API文档"""
    return swagger_auto_schema(
        operation_summary="获取用户信息",
        operation_description="获取当前登录用户的详细信息",
        responses={
            200: openapi.Response(
                description="获取成功",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'code': openapi.Schema(type=openapi.TYPE_INTEGER, description='状态码'),
                        'msg': openapi.Schema(type=openapi.TYPE_STRING, description='消息'),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'id': openapi.Schema(type=openapi.TYPE_INTEGER, description='用户ID'),
                                'username': openapi.Schema(type=openapi.TYPE_STRING, description='用户名'),
                                'nickname': openapi.Schema(type=openapi.TYPE_STRING, description='昵称'),
                                'email': openapi.Schema(type=openapi.TYPE_STRING, description='邮箱'),
                                'mobile': openapi.Schema(type=openapi.TYPE_STRING, description='手机号'),
                                'avatar': openapi.Schema(type=openapi.TYPE_STRING, description='头像'),
                                'money': openapi.Schema(type=openapi.TYPE_NUMBER, description='余额'),
                                'score': openapi.Schema(type=openapi.TYPE_INTEGER, description='积分'),
                                'status': openapi.Schema(type=openapi.TYPE_STRING, description='状态'),
                            }
                        )
                    }
                )
            ),
            401: openapi.Response(description="未认证"),
        },
        tags=['用户信息']
    )


def send_captcha_doc():
    """发送验证码API文档"""
    return swagger_auto_schema(
        operation_summary="发送验证码",
        operation_description="发送邮箱或短信验证码",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'email': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_EMAIL, description='邮箱'),
                'mobile': openapi.Schema(type=openapi.TYPE_STRING, description='手机号'),
                'type': openapi.Schema(type=openapi.TYPE_STRING, enum=['register', 'login', 'reset_password'], description='验证码类型'),
                'debug': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='调试模式（返回验证码）'),
            }
        ),
        responses={
            200: openapi.Response(description="发送成功"),
            400: openapi.Response(description="发送失败"),
        },
        tags=['验证码']
    )


def account_type_doc():
    """验证方式API文档"""
    return swagger_auto_schema(
        operation_summary="可用的验证方式",
        operation_description="获取系统支持的注册验证方式",
        responses={
            200: openapi.Response(
                description="获取成功",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'code': openapi.Schema(type=openapi.TYPE_INTEGER, description='状态码'),
                        'msg': openapi.Schema(type=openapi.TYPE_STRING, description='消息'),
                        'data': openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                properties={
                                    'name': openapi.Schema(type=openapi.TYPE_STRING, description='方式名称'),
                                    'tip': openapi.Schema(type=openapi.TYPE_STRING, description='提示信息'),
                                    'value': openapi.Schema(type=openapi.TYPE_STRING, description='方式值'),
                                }
                            )
                        )
                    }
                )
            )
        },
        tags=['系统配置']
    )
