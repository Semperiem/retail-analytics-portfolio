-- ============================================================
-- Row-Level Security (RLS) — SQL Server Implementation
-- Restricts store/region data visibility based on the
-- authenticated user's assigned role.
--
-- Roles:
--   retail_analyst_central  → sees only Central region stores
--   retail_analyst_north    → sees only North region stores
--   retail_analyst_south    → sees only South region stores
--   retail_analyst_east     → sees only East region stores
--   retail_analyst_west     → sees only West region stores
--   retail_manager          → sees all regions
--   retail_finance          → sees all regions (read-only cost data)
-- ============================================================

-- ─── 1. User–Region mapping table ────────────────────────────
CREATE TABLE rls.user_store_access (
    db_user    SYSNAME     NOT NULL,
    region     VARCHAR(20) NOT NULL,
    CONSTRAINT pk_user_store_access PRIMARY KEY (db_user, region)
);

-- Seed initial mappings
INSERT INTO rls.user_store_access (db_user, region) VALUES
    ('retail_analyst_central', 'Central'),
    ('retail_analyst_north',   'North'),
    ('retail_analyst_south',   'South'),
    ('retail_analyst_east',    'East'),
    ('retail_analyst_west',    'West'),
    -- Managers and Finance see everything
    ('retail_manager',         'Central'),
    ('retail_manager',         'North'),
    ('retail_manager',         'South'),
    ('retail_manager',         'East'),
    ('retail_manager',         'West'),
    ('retail_finance',         'Central'),
    ('retail_finance',         'North'),
    ('retail_finance',         'South'),
    ('retail_finance',         'East'),
    ('retail_finance',         'West');


-- ─── 2. Security predicate function ──────────────────────────
CREATE OR ALTER FUNCTION rls.fn_store_security_predicate
    (@store_key INT)
RETURNS TABLE
WITH SCHEMABINDING
AS
RETURN
    SELECT 1 AS fn_result
    FROM rls.user_store_access  usa
    JOIN dbo.dim_store           st  ON usa.region = st.region
    WHERE usa.db_user  = USER_NAME()
      AND st.store_key = @store_key;


-- ─── 3. Apply security policy to fact tables ─────────────────
-- fct_sales
CREATE SECURITY POLICY rls.store_sales_policy
    ADD FILTER PREDICATE rls.fn_store_security_predicate(store_key)
    ON dbo.fct_sales
    WITH (STATE = ON, SCHEMABINDING = ON);

-- fct_inventory_snapshot
CREATE SECURITY POLICY rls.store_inventory_policy
    ADD FILTER PREDICATE rls.fn_store_security_predicate(store_key)
    ON dbo.fct_inventory_snapshot
    WITH (STATE = ON, SCHEMABINDING = ON);


-- ─── 4. Power BI RLS roles (DAX syntax — reference only) ─────
-- In Power BI Service, define these roles on dim_store:
--
--   Role: Central Analyst
--     Table: dim_store
--     DAX:   [region] = "Central"
--
--   Role: Regional Manager
--     Table: dim_store
--     DAX:   TRUE()   -- no filter, sees all
--
--   Role: Dynamic (recommended for large teams)
--     Table: dim_store
--     DAX:   [region] IN
--              CALCULATETABLE(
--                  VALUES(user_region_map[region]),
--                  user_region_map[email] = USERPRINCIPALNAME()
--              )
-- ─────────────────────────────────────────────────────────────


-- ─── 5. Test RLS as a specific user ──────────────────────────
EXECUTE AS USER = 'retail_analyst_north';
    SELECT COUNT(*) AS visible_stores FROM dim_store;
    SELECT COUNT(*) AS visible_sales  FROM fct_sales;
REVERT;
