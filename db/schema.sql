CREATE TABLE IF NOT EXISTS tasks_history (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    category TEXT DEFAULT 'discipline',
    calendar_name TEXT DEFAULT 'discipline',
    status TEXT NOT NULL DEFAULT 'open',
    xp_reward INTEGER DEFAULT 0,
    due_date DATE,
    completed_at TIMESTAMPTZ,
    created_date DATE NOT NULL DEFAULT CURRENT_DATE,
    nc_uid TEXT,
    synced_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_th_status ON tasks_history(status);
CREATE INDEX IF NOT EXISTS idx_th_completed ON tasks_history(completed_at);

CREATE TABLE IF NOT EXISTS hero_wallet (
    id INT PRIMARY KEY DEFAULT 1,
    total_gold BIGINT DEFAULT 0,
    total_xp BIGINT DEFAULT 0,
    current_level INT DEFAULT 1,
    current_streak INT DEFAULT 0,
    best_streak INT DEFAULT 0,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
INSERT INTO hero_wallet(id) VALUES (1) ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS finance_transactions (
    id SERIAL PRIMARY KEY,
    tx_date DATE NOT NULL DEFAULT CURRENT_DATE,
    tx_type VARCHAR(10) NOT NULL DEFAULT 'expense',
    category VARCHAR(50) NOT NULL,
    amount NUMERIC(12,2) NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    note TEXT,
    source VARCHAR(20) DEFAULT 'ntfy',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS finance_budgets (
    id SERIAL PRIMARY KEY,
    category VARCHAR(50) UNIQUE NOT NULL,
    monthly_limit NUMERIC(12,2) NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'USD'
);
INSERT INTO finance_budgets (category, monthly_limit) VALUES
    ('food',300),('housing',600),('transport',100),('comms',50),
    ('fun',100),('health',80),('shopping',120),('other',100)
ON CONFLICT (category) DO NOTHING;

CREATE TABLE IF NOT EXISTS finance_settings (
    key VARCHAR(50) PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS system_settings (
    key VARCHAR(50) PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
INSERT INTO system_settings(key,value) VALUES
    ('monthly_burn','30000'),('currency','RUB'),('housing_paid_until','2027-02-28')
ON CONFLICT (key) DO NOTHING;

CREATE TABLE IF NOT EXISTS job_funnel (
    id SERIAL PRIMARY KEY,
    company VARCHAR(100),
    stage VARCHAR(20) NOT NULL,
    tx_date DATE NOT NULL DEFAULT CURRENT_DATE,
    note TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS mood_log (
    id SERIAL PRIMARY KEY,
    day DATE UNIQUE NOT NULL,
    mood INT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS campaign_log (
    id SERIAL PRIMARY KEY,
    campaign_key TEXT NOT NULL,
    task_key TEXT NOT NULL,
    act TEXT, type TEXT, xp INTEGER, due TEXT, recurrence TEXT,
    title TEXT, notes TEXT, nc_uid TEXT,
    status TEXT DEFAULT 'open',
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(campaign_key, task_key)
);

CREATE TABLE IF NOT EXISTS ai_insights (
    id SERIAL PRIMARY KEY,
    insight_type TEXT,
    content TEXT,
    stats_snapshot JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS schedule_tasks (
    id SERIAL PRIMARY KEY,
    discipline TEXT NOT NULL,
    weekday INT,
    title TEXT NOT NULL,
    xp_reward INTEGER DEFAULT 10,
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS workouts (
    id SERIAL PRIMARY KEY,
    run_date DATE NOT NULL,
    distance_km NUMERIC(6,2),
    pace_min_km NUMERIC(6,2),
    duration_min INT,
    avg_hr INT,
    note TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
