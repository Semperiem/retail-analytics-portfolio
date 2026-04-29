-- ============================================================
-- Retail Analytics Star Schema — SQL Server / PostgreSQL
-- Dimensional model designed for KPI reporting, stock analysis,
-- and customer analytics in a multi-store FMCG retail chain.
-- ============================================================

-- ─── Dimension: Date ─────────────────────────────────────────
CREATE TABLE dim_date (
    date_key        INT          PRIMARY KEY,   -- YYYYMMDD
    full_date       DATE         NOT NULL,
    day_of_week     TINYINT      NOT NULL,       -- 1=Mon … 7=Sun
    day_name        VARCHAR(10)  NOT NULL,
    day_of_month    TINYINT      NOT NULL,
    day_of_year     SMALLINT     NOT NULL,
    week_of_year    TINYINT      NOT NULL,
    month_num       TINYINT      NOT NULL,
    month_name      VARCHAR(10)  NOT NULL,
    quarter_num     TINYINT      NOT NULL,
    year_num        SMALLINT     NOT NULL,
    year_month      CHAR(7)      NOT NULL,       -- YYYY-MM
    is_weekend      BIT          NOT NULL,
    is_public_holiday BIT        NOT NULL DEFAULT 0,
    holiday_name    VARCHAR(50)  NULL
);

-- ─── Dimension: Customer ─────────────────────────────────────
CREATE TABLE dim_customer (
    customer_key    INT          IDENTITY(1,1) PRIMARY KEY,
    customer_id     VARCHAR(10)  NOT NULL UNIQUE,
    full_name       VARCHAR(100) NOT NULL,
    gender          CHAR(1)      NOT NULL,
    birth_date      DATE         NULL,
    age_band        VARCHAR(20)  NULL,           -- derived: 18-25, 26-35, …
    email           VARCHAR(150) NULL,
    phone           VARCHAR(20)  NULL,
    district        VARCHAR(50)  NULL,
    city            VARCHAR(50)  NULL,
    customer_segment VARCHAR(20) NOT NULL,       -- Gold/Silver/Bronze/New
    registration_date DATE       NOT NULL,
    loyalty_points  INT          NOT NULL DEFAULT 0,
    is_active       BIT          NOT NULL DEFAULT 1,
    -- SCD Type 2 fields
    valid_from      DATE         NOT NULL,
    valid_to        DATE         NULL,
    is_current      BIT          NOT NULL DEFAULT 1
);

-- ─── Dimension: Product ──────────────────────────────────────
CREATE TABLE dim_product (
    product_key     INT          IDENTITY(1,1) PRIMARY KEY,
    product_id      VARCHAR(10)  NOT NULL UNIQUE,
    product_name    VARCHAR(200) NOT NULL,
    category        VARCHAR(50)  NOT NULL,
    sub_category    VARCHAR(50)  NULL,
    base_price_vnd  BIGINT       NOT NULL,
    cost_price_vnd  BIGINT       NOT NULL,
    margin_pct      DECIMAL(5,2) NOT NULL,
    unit            VARCHAR(20)  NOT NULL DEFAULT 'unit',
    shelf_life_days INT          NULL,
    is_active       BIT          NOT NULL DEFAULT 1
);

-- ─── Dimension: Store ────────────────────────────────────────
CREATE TABLE dim_store (
    store_key       INT          IDENTITY(1,1) PRIMARY KEY,
    store_id        VARCHAR(5)   NOT NULL UNIQUE,
    store_name      VARCHAR(100) NOT NULL,
    district        VARCHAR(50)  NOT NULL,
    region          VARCHAR(20)  NOT NULL,
    store_type      VARCHAR(20)  NOT NULL,       -- flagship/mall/standard/express
    opened_date     DATE         NOT NULL,
    floor_area_sqm  INT          NULL,
    staff_count     INT          NULL,
    is_active       BIT          NOT NULL DEFAULT 1
);

-- ─── Dimension: Promotion ────────────────────────────────────
CREATE TABLE dim_promotion (
    promo_key       INT          IDENTITY(1,1) PRIMARY KEY,
    promo_id        VARCHAR(10)  NOT NULL UNIQUE,
    promo_name      VARCHAR(100) NOT NULL,
    discount_rate   DECIMAL(5,4) NOT NULL,
    start_date      DATE         NOT NULL,
    end_date        DATE         NOT NULL,
    applicable_category VARCHAR(50) NULL,        -- NULL = all categories
    is_active       BIT          NOT NULL DEFAULT 1
);

-- ─── Fact: Sales (order line items) ─────────────────────────
CREATE TABLE fct_sales (
    sales_key           BIGINT       IDENTITY(1,1) PRIMARY KEY,
    order_id            VARCHAR(10)  NOT NULL,
    item_id             VARCHAR(10)  NOT NULL,
    date_key            INT          NOT NULL REFERENCES dim_date(date_key),
    customer_key        INT          NOT NULL REFERENCES dim_customer(customer_key),
    product_key         INT          NOT NULL REFERENCES dim_product(product_key),
    store_key           INT          NOT NULL REFERENCES dim_store(store_key),
    promo_key           INT          NULL     REFERENCES dim_promotion(promo_key),
    -- measures
    quantity            INT          NOT NULL,
    unit_price_vnd      BIGINT       NOT NULL,
    gross_amount_vnd    BIGINT       NOT NULL,
    discount_amount_vnd BIGINT       NOT NULL DEFAULT 0,
    net_amount_vnd      BIGINT       NOT NULL,
    cost_amount_vnd     BIGINT       NOT NULL,
    gross_margin_vnd    BIGINT       NOT NULL,   -- net_amount - cost_amount
    gross_margin_pct    DECIMAL(5,2) NOT NULL,
    -- status
    order_status        VARCHAR(20)  NOT NULL,
    channel             VARCHAR(20)  NOT NULL,
    payment_method      VARCHAR(30)  NULL,
    -- audit
    loaded_at           DATETIME     NOT NULL DEFAULT GETDATE()
);

-- ─── Fact: Inventory Snapshot ────────────────────────────────
CREATE TABLE fct_inventory_snapshot (
    snapshot_key        BIGINT       IDENTITY(1,1) PRIMARY KEY,
    snapshot_date       DATE         NOT NULL,
    date_key            INT          NOT NULL REFERENCES dim_date(date_key),
    product_key         INT          NOT NULL REFERENCES dim_product(product_key),
    store_key           INT          NOT NULL REFERENCES dim_store(store_key),
    -- measures
    on_hand_units       INT          NOT NULL,
    on_order_units      INT          NOT NULL DEFAULT 0,
    days_cover          DECIMAL(6,1) NULL,
    reorder_point       INT          NOT NULL,
    min_stock_level     INT          NOT NULL,
    stock_value_vnd     BIGINT       NOT NULL,
    -- flags
    is_below_reorder    BIT          NOT NULL DEFAULT 0,
    is_out_of_stock     BIT          NOT NULL DEFAULT 0
);

-- ─── Indexes ─────────────────────────────────────────────────
CREATE INDEX ix_fct_sales_date        ON fct_sales(date_key);
CREATE INDEX ix_fct_sales_customer    ON fct_sales(customer_key);
CREATE INDEX ix_fct_sales_product     ON fct_sales(product_key);
CREATE INDEX ix_fct_sales_store       ON fct_sales(store_key);
CREATE INDEX ix_fct_sales_order       ON fct_sales(order_id);
CREATE INDEX ix_inv_date_store_prod   ON fct_inventory_snapshot(snapshot_date, store_key, product_key);
