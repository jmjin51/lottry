# Supabase 데이터 마이그레이션 가이드

## 1. 현재 프로젝트 데이터베이스 구조

### 주요 테이블들:
- `users_user` - 사용자 정보
- `user_group` - 사용자 그룹/등급
- `stores` - 店铺管理
- `group_buyings` - 合买系统
- `betting_bet` - 投注记录
- `sports_league` - 联赛信息
- `sports_team` - 球队信息
- `sports_match` - 比赛信息

## 2. Supabase 마이그레이션 단계

### Step 1: Supabase 프로젝트 설정
1. Supabase 대시보드에서 새 프로젝트 생성
2. Project Reference ID 확인
3. Access Token 생성

### Step 2: 데이터베이스 스키마 생성
```sql
-- 사용자 테이블
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(150) UNIQUE NOT NULL,
    email VARCHAR(254),
    nickname VARCHAR(100),
    avatar TEXT,
    gender VARCHAR(10),
    birthday DATE,
    mobile VARCHAR(11),
    motto VARCHAR(255),
    member_id VARCHAR(50) UNIQUE,
    level VARCHAR(20) DEFAULT 'bronze',
    status VARCHAR(20) DEFAULT 'active',
    points INTEGER DEFAULT 0,
    balance DECIMAL(15,2) DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 사용자 그룹 테이블
CREATE TABLE user_groups (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) UNIQUE NOT NULL,
    level VARCHAR(20) NOT NULL,
    description TEXT,
    status VARCHAR(20) DEFAULT 'active',
    min_points INTEGER DEFAULT 0,
    max_points INTEGER,
    upgrade_points INTEGER DEFAULT 1000,
    discount_rate DECIMAL(5,2) DEFAULT 0.00,
    bonus_rate DECIMAL(5,2) DEFAULT 0.00,
    withdraw_limit DECIMAL(10,2) DEFAULT 10000.00,
    daily_bet_limit DECIMAL(10,2) DEFAULT 50000.00,
    free_withdraw_count INTEGER DEFAULT 0,
    priority_support BOOLEAN DEFAULT FALSE,
    exclusive_games BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 店铺 테이블
CREATE TABLE stores (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    store_code VARCHAR(50) UNIQUE NOT NULL,
    store_name VARCHAR(200) NOT NULL,
    store_type VARCHAR(50) DEFAULT 'lottery',
    description TEXT,
    contact_person VARCHAR(100),
    phone VARCHAR(20),
    email VARCHAR(254),
    address TEXT,
    province VARCHAR(50),
    city VARCHAR(50),
    district VARCHAR(50),
    business_hours VARCHAR(100) DEFAULT '09:00-21:00',
    status VARCHAR(20) DEFAULT 'pending',
    level VARCHAR(20) DEFAULT 'bronze',
    commission_rate DECIMAL(5,2) DEFAULT 5.00,
    min_withdraw_amount DECIMAL(10,2),
    max_withdraw_amount DECIMAL(10,2) DEFAULT 10000.00,
    total_sales DECIMAL(15,2) DEFAULT 0.00,
    total_commission DECIMAL(15,2) DEFAULT 0.00,
    customer_count INTEGER DEFAULT 0,
    order_count INTEGER DEFAULT 0,
    owner_id UUID REFERENCES users(id),
    created_by_id UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_active_at TIMESTAMP WITH TIME ZONE
);

-- 合买 테이블
CREATE TABLE group_buyings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(200) NOT NULL,
    description TEXT,
    creator_id UUID REFERENCES users(id),
    lottery_type VARCHAR(20) NOT NULL,
    lottery_period VARCHAR(50) NOT NULL,
    lottery_date TIMESTAMP WITH TIME ZONE NOT NULL,
    total_amount DECIMAL(10,2) NOT NULL,
    min_join_amount DECIMAL(10,2) NOT NULL,
    max_join_amount DECIMAL(10,2) NOT NULL,
    max_members INTEGER DEFAULT 10,
    status VARCHAR(20) DEFAULT 'recruiting',
    current_amount DECIMAL(10,2) DEFAULT 0,
    current_members INTEGER DEFAULT 0,
    winning_amount DECIMAL(10,2) DEFAULT 0,
    creator_winning DECIMAL(10,2) DEFAULT 0,
    members_winning DECIMAL(10,2) DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    closed_at TIMESTAMP WITH TIME ZONE,
    is_public BOOLEAN DEFAULT TRUE,
    auto_close BOOLEAN DEFAULT TRUE,
    close_before_minutes INTEGER DEFAULT 5
);

-- 投注 테이블
CREATE TABLE bets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    bet_type_id VARCHAR(50),
    bet_amount DECIMAL(10,2) NOT NULL,
    odds DECIMAL(8,2) NOT NULL,
    potential_win DECIMAL(10,2) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    result VARCHAR(20),
    win_amount DECIMAL(10,2) DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 联赛 테이블
CREATE TABLE leagues (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    league_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    name_en VARCHAR(100),
    country VARCHAR(50),
    sport_type VARCHAR(20) NOT NULL,
    logo TEXT,
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 球队 테이블
CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    name_en VARCHAR(100),
    short_name VARCHAR(20),
    country VARCHAR(50),
    sport_type VARCHAR(20) NOT NULL,
    logo TEXT,
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 比赛 테이블
CREATE TABLE matches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    match_id VARCHAR(50) UNIQUE NOT NULL,
    league_id UUID REFERENCES leagues(id),
    home_team_id UUID REFERENCES teams(id),
    away_team_id UUID REFERENCES teams(id),
    match_time TIMESTAMP WITH TIME ZONE NOT NULL,
    status VARCHAR(20) DEFAULT 'upcoming',
    home_score INTEGER DEFAULT 0,
    away_score INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### Step 3: 데이터 마이그레이션 스크립트

```python
# Django 데이터 추출 스크립트
import os
import django
import json
from decimal import Decimal

# Django 설정
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lottery_django.settings')
django.setup()

from apps.users.models import User, UserGroup
from apps.stores.models import Store
from apps.group_buying.models import GroupBuying
from apps.betting.models import Bet
from apps.sports.models import League, Team, Match

def export_users():
    """사용자 데이터 추출"""
    users = User.objects.all()
    data = []
    for user in users:
        data.append({
            'username': user.username,
            'email': user.email,
            'nickname': user.nickname,
            'avatar': user.avatar,
            'gender': user.gender,
            'birthday': user.birthday.isoformat() if user.birthday else None,
            'mobile': user.mobile,
            'motto': user.motto,
            'member_id': user.member_id,
            'level': user.level,
            'status': user.status,
            'points': user.points,
            'balance': float(user.balance),
            'created_at': user.created_at.isoformat(),
            'updated_at': user.updated_at.isoformat()
        })
    return data

def export_user_groups():
    """사용자 그룹 데이터 추출"""
    groups = UserGroup.objects.all()
    data = []
    for group in groups:
        data.append({
            'name': group.name,
            'level': group.level,
            'description': group.description,
            'status': group.status,
            'min_points': group.min_points,
            'max_points': group.max_points,
            'upgrade_points': group.upgrade_points,
            'discount_rate': float(group.discount_rate),
            'bonus_rate': float(group.bonus_rate),
            'withdraw_limit': float(group.withdraw_limit),
            'daily_bet_limit': float(group.daily_bet_limit),
            'free_withdraw_count': group.free_withdraw_count,
            'priority_support': group.priority_support,
            'exclusive_games': group.exclusive_games,
            'created_at': group.created_at.isoformat(),
            'updated_at': group.updated_at.isoformat()
        })
    return data

# 데이터 추출 실행
if __name__ == '__main__':
    # 모든 데이터 추출
    export_data = {
        'users': export_users(),
        'user_groups': export_user_groups(),
        # 다른 모델들도 추가...
    }
    
    # JSON 파일로 저장
    with open('django_data_export.json', 'w', encoding='utf-8') as f:
        json.dump(export_data, f, ensure_ascii=False, indent=2, default=str)
    
    print("데이터 추출 완료!")
```

### Step 4: Supabase 데이터 삽입

```python
# Supabase 데이터 삽입 스크립트
import json
from supabase import create_client, Client

# Supabase 클라이언트 설정
url = "https://your-project-ref.supabase.co"
key = "your-anon-key"
supabase: Client = create_client(url, key)

def insert_users(data):
    """사용자 데이터 삽입"""
    for user_data in data:
        try:
            result = supabase.table('users').insert(user_data).execute()
            print(f"사용자 {user_data['username']} 삽입 완료")
        except Exception as e:
            print(f"사용자 삽입 오류: {e}")

def insert_user_groups(data):
    """사용자 그룹 데이터 삽입"""
    for group_data in data:
        try:
            result = supabase.table('user_groups').insert(group_data).execute()
            print(f"그룹 {group_data['name']} 삽입 완료")
        except Exception as e:
            print(f"그룹 삽입 오류: {e}")

# 데이터 삽입 실행
if __name__ == '__main__':
    with open('django_data_export.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # 순서대로 삽입 (외래키 관계 고려)
    insert_user_groups(data['user_groups'])
    insert_users(data['users'])
    # 다른 테이블들도 순서대로 삽입...
    
    print("Supabase 데이터 삽입 완료!")
```

## 3. 마이그레이션 체크리스트

- [ ] Supabase 프로젝트 생성 및 설정
- [ ] 데이터베이스 스키마 생성
- [ ] Django 데이터 추출 스크립트 실행
- [ ] Supabase 데이터 삽입 스크립트 실행
- [ ] 데이터 무결성 검증
- [ ] 애플리케이션 연결 테스트

## 4. 주의사항

1. **외래키 관계**: 삽입 순서를 고려해야 합니다
2. **데이터 타입**: Django와 Supabase의 데이터 타입 차이 확인
3. **인덱스**: 성능을 위한 인덱스 설정
4. **RLS 정책**: Row Level Security 정책 설정
5. **백업**: 마이그레이션 전 원본 데이터 백업
