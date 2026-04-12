CREATE TABLE pricing.market_rate_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    category TEXT NOT NULL,
    unit TEXT NOT NULL,
    base_price NUMERIC NOT NULL,
    currency TEXT DEFAULT 'EUR',
    source TEXT,
    valid_from DATE,
    valid_to DATE,
    created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE pricing.company_rate_overrides (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id UUID NOT NULL REFERENCES core.companies(id) ON DELETE CASCADE,
    market_rate_id UUID NOT NULL REFERENCES pricing.market_rate_items(id) ON DELETE CASCADE,
    custom_price NUMERIC NOT NULL,
    created_at TIMESTAMP DEFAULT now(),
    UNIQUE(company_id, market_rate_id)
);

CREATE TABLE pricing.user_rate_overrides (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES core.users(id) ON DELETE CASCADE,
    market_rate_id UUID NOT NULL REFERENCES pricing.market_rate_items(id) ON DELETE CASCADE,
    custom_price NUMERIC NOT NULL,
    created_at TIMESTAMP DEFAULT now(),
    UNIQUE(user_id, market_rate_id)
);

CREATE TABLE pricing.quote_projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES core.users(id),
    company_id UUID REFERENCES core.companies(id),
    name TEXT,
    original_filename TEXT,
    created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE pricing.quote_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES pricing.quote_projects(id) ON DELETE CASCADE,
    llm_model TEXT,
    prompt_version TEXT,
    status TEXT DEFAULT 'running',
    total_price NUMERIC,
    currency TEXT DEFAULT 'EUR',
    created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE pricing.quote_line_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    quote_run_id UUID NOT NULL REFERENCES pricing.quote_runs(id) ON DELETE CASCADE,
    position_id TEXT,
    description TEXT,
    quantity NUMERIC,
    unit TEXT,
    detected_category TEXT,
    applied_rate_source TEXT,
    applied_rate NUMERIC,
    line_total NUMERIC,
    created_at TIMESTAMP DEFAULT now()
);
