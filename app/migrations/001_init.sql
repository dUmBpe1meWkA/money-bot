create table if not exists users (
    telegram_id integer primary key,
    created_at text not null,
    current_balance integer,
    goal_date text,
    reminder_time text,
    budget_mode text not null default 'normal',
    savings_balance integer not null default 0
);

create table if not exists expenses (
    id integer primary key autoincrement,
    telegram_id integer not null,
    amount integer not null,
    category text not null,
    comment text,
    created_at text not null
);

create table if not exists balance_events (
    id integer primary key autoincrement,
    telegram_id integer not null,
    amount integer not null,
    source text not null,
    created_at text not null
);

create table if not exists action_log (
    id integer primary key autoincrement,
    telegram_id integer not null,
    action_type text not null,
    entity_id integer,
    amount integer,
    old_balance integer,
    new_balance integer,
    old_savings integer,
    new_savings integer,
    details text,
    created_at text not null
);
