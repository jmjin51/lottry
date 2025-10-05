"""
创建默认聊天室管理命令
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.chat.models import ChatRoom
from apps.chat.services import ChatRoomService

User = get_user_model()


class Command(BaseCommand):
    """创建默认聊天室命令"""
    help = '创建默认聊天室'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--admin-username',
            type=str,
            default='admin',
            help='管理员用户名'
        )
    
    def handle(self, *args, **options):
        admin_username = options['admin_username']
        
        try:
            # 获取管理员用户
            admin_user = User.objects.get(username=admin_username)
            
            # 创建默认聊天室
            default_rooms = [
                {
                    'name': '大厅',
                    'description': '欢迎来到大厅，这里是大家交流的地方',
                    'room_type': 'public',
                    'max_members': 1000,
                    'allow_guest': True
                },
                {
                    'name': '系统通知',
                    'description': '系统重要通知和公告',
                    'room_type': 'system',
                    'max_members': 1000,
                    'allow_guest': False
                },
                {
                    'name': '客服支持',
                    'description': '客服在线支持，有问题可以在这里咨询',
                    'room_type': 'support',
                    'max_members': 100,
                    'allow_guest': False
                }
            ]
            
            created_count = 0
            for room_data in default_rooms:
                # 检查是否已存在
                if not ChatRoom.objects.filter(name=room_data['name']).exists():
                    ChatRoomService.create_chatroom(
                        created_by=admin_user,
                        **room_data
                    )
                    created_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f"创建聊天室: {room_data['name']}")
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING(f"聊天室已存在: {room_data['name']}")
                    )
            
            self.stdout.write(
                self.style.SUCCESS(f"成功创建 {created_count} 个默认聊天室")
            )
            
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f"管理员用户 {admin_username} 不存在")
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"创建默认聊天室失败: {e}")
            )
