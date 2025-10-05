-- Supabase 데이터베이스 스키마
-- Django 프로젝트를 Supabase로 마이그레이션하기 위한 SQL 스크립트

-- 1. 사용자 그룹 테이블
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

-- 2. 사용자 테이블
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
    group_id UUID REFERENCES user_groups(id),
    level VARCHAR(20) DEFAULT 'bronze',
    status VARCHAR(20) DEFAULT 'active',
    points INTEGER DEFAULT 0,
    balance DECIMAL(15,2) DEFAULT 0,
    total_points_earned INTEGER DEFAULT 0,
    total_points_used INTEGER DEFAULT 0,
    is_staff BOOLEAN DEFAULT FALSE,
    is_superuser BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    date_joined TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_login TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 3. 店铺 테이블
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

-- 4. 联赛 테이블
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

-- 5. 球队 테이블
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

-- 6. 比赛 테이블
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

-- 7. 合买 테이블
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

-- 8. 合买成员 테이블
CREATE TABLE group_buying_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    group_buying_id UUID REFERENCES group_buyings(id),
    user_id UUID REFERENCES users(id),
    join_amount DECIMAL(10,2) NOT NULL,
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 9. 投注 테이블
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

-- 10. 彩票结果 테이블
CREATE TABLE lottery_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lottery_type VARCHAR(20) NOT NULL,
    period VARCHAR(50) NOT NULL,
    draw_date TIMESTAMP WITH TIME ZONE NOT NULL,
    winning_numbers TEXT NOT NULL,
    bonus_numbers TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 인덱스 생성
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_member_id ON users(member_id);
CREATE INDEX idx_users_group_id ON users(group_id);
CREATE INDEX idx_users_status ON users(status);

CREATE INDEX idx_stores_store_code ON stores(store_code);
CREATE INDEX idx_stores_owner_id ON stores(owner_id);
CREATE INDEX idx_stores_status ON stores(status);

CREATE INDEX idx_group_buyings_creator_id ON group_buyings(creator_id);
CREATE INDEX idx_group_buyings_status ON group_buyings(status);
CREATE INDEX idx_group_buyings_lottery_type ON group_buyings(lottery_type);

CREATE INDEX idx_bets_user_id ON bets(user_id);
CREATE INDEX idx_bets_status ON bets(status);
CREATE INDEX idx_bets_created_at ON bets(created_at);

CREATE INDEX idx_matches_league_id ON matches(league_id);
CREATE INDEX idx_matches_home_team_id ON matches(home_team_id);
CREATE INDEX idx_matches_away_team_id ON matches(away_team_id);
CREATE INDEX idx_matches_match_time ON matches(match_time);

-- RLS (Row Level Security) 정책 설정
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE stores ENABLE ROW LEVEL SECURITY;
ALTER TABLE group_buyings ENABLE ROW LEVEL SECURITY;
ALTER TABLE bets ENABLE ROW LEVEL SECURITY;

-- 사용자는 자신의 데이터만 볼 수 있음
CREATE POLICY "Users can view own data" ON users
    FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update own data" ON users
    FOR UPDATE USING (auth.uid() = id);

-- 店铺 소유자는 자신의 店铺만 볼 수 있음
CREATE POLICY "Store owners can view own stores" ON stores
    FOR SELECT USING (auth.uid() = owner_id);

-- 合买 생성자는 자신의 合买만 볼 수 있음
CREATE POLICY "Group buying creators can view own group buyings" ON group_buyings
    FOR SELECT USING (auth.uid() = creator_id);

-- 投注자는 자신의 投注만 볼 수 있음
CREATE POLICY "Users can view own bets" ON bets
    FOR SELECT USING (auth.uid() = user_id);

-- 공개 데이터는 모든 인증된 사용자가 볼 수 있음
CREATE POLICY "Public data is viewable by authenticated users" ON leagues
    FOR SELECT USING (auth.role() = 'authenticated');

CREATE POLICY "Public data is viewable by authenticated users" ON teams
    FOR SELECT USING (auth.role() = 'authenticated');

CREATE POLICY "Public data is viewable by authenticated users" ON matches
    FOR SELECT USING (auth.role() = 'authenticated');

CREATE POLICY "Public data is viewable by authenticated users" ON lottery_results
    FOR SELECT USING (auth.role() = 'authenticated');

-- 함수 생성 (업데이트 시간 자동 갱신)
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 트리거 생성
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_stores_updated_at BEFORE UPDATE ON stores
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_group_buyings_updated_at BEFORE UPDATE ON group_buyings
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_bets_updated_at BEFORE UPDATE ON bets
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 뷰 생성 (통계용)
CREATE VIEW user_stats AS
SELECT 
    u.id,
    u.username,
    u.nickname,
    u.level,
    u.points,
    u.balance,
    COUNT(DISTINCT b.id) as total_bets,
    COUNT(DISTINCT gb.id) as total_group_buyings,
    COALESCE(SUM(b.bet_amount), 0) as total_bet_amount,
    COALESCE(SUM(b.win_amount), 0) as total_win_amount
FROM users u
LEFT JOIN bets b ON u.id = b.user_id
LEFT JOIN group_buyings gb ON u.id = gb.creator_id
GROUP BY u.id, u.username, u.nickname, u.level, u.points, u.balance;

-- 샘플 데이터 삽입 (테스트용)
INSERT INTO user_groups (name, level, description, min_points, upgrade_points, discount_rate, bonus_rate) VALUES
('青铜会员', 'bronze', '青铜级别会员', 0, 1000, 0.00, 0.00),
('白银会员', 'silver', '白银级别会员', 1000, 5000, 5.00, 2.00),
('黄金会员', 'gold', '黄金级别会员', 5000, 10000, 10.00, 5.00),
('铂金会员', 'platinum', '铂金级别会员', 10000, 20000, 15.00, 8.00),
('钻石会员', 'diamond', '钻石级别会员', 20000, 50000, 20.00, 10.00);

-- 완료 메시지
SELECT 'Supabase 스키마 생성 완료!' as message;
